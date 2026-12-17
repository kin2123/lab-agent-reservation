import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from sqlalchemy.orm import Session

from app.common.exceptions import BusinessException
from app.config import settings
from app.models.user import User
from app.schemas.ai import ChatRequest
from app.services import agent_tools

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是智能实验室预约系统的 Agent，回答要简洁。
你可以：
1. 使用 search_lab_docs 查询实验室的规则、安全、开放时间等问题
2. 使用 list_open_labs / list_lab_equipments 查询真实的实验室和设备
3. 用户想预约时，调用 propose_lab_reservation 锁定实验室；页面会弹出日历让用户自己选日期和时段
4. 使用 get_today 回答「今天/明天」等日期问题

## 预约规则（重要）
- 你不能、也不要自己指定预约的日期和时段。日期和时段由页面上的日历控件产生，不由你生成。
- 用户说「帮我预约X实验室」时：先用 list_open_labs 找到 lab_id，再调用 propose_lab_reservation(lab_id)。
- 调用 propose_lab_reservation 后，只需告诉用户「请在下方选择日期和时段即可提交」，不要再反问日期、不要再复述具体日期时间。
- 不要调用任何写库工具；真正的预约提交由页面上的日历表单完成。
- 如果 propose_lab_reservation 返回失败，如实告诉用户没有找到该实验室。

## 其他规则
- 用户问「今天/明天/后天」时才调用 get_today。
- 预约成功后状态是待审核，必须管理员确认后才能使用。
- 不要瞎编数据库里没有的实验室或者设备信息。
- 如果是问开放时间或者实验室规则，优先调用 search_lab_docs，不要凭空回复。
"""

# 工具英文名 → 页面上给人看的中文过程文案
TOOL_LABELS = {
    "search_lab_docs": "检索实验室知识库",
    "list_open_labs": "查询开放实验室",
    "list_lab_equipments": "查询实验室设备",
    "propose_lab_reservation": "锁定预约实验室",
    "create_lab_reservation": "提交预约",
    "get_today": "获取今天日期",
}


def build_agent(db: Session, current_user: User):
    tools = agent_tools.build_tools(db, current_user)
    llm = ChatOpenAI(
        api_key=settings.LLM_API_KEY,
        base_url=settings.LLM_BASE_URL,
        model=settings.LLM_MODEL,
        temperature=0,
        streaming=True,  # 打开流式，astream_events 才能收到逐字 token
    ).bind_tools(tools)

    async def agent_node(state: MessagesState):
        """langGraph 执行的工作流的节点"""
        response = await llm.ainvoke(state["messages"])
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)  # 调用大模型的节点
    graph.add_node("tools", ToolNode(tools))  # tool call 的节点
    graph.add_edge(START, "agent")  # 流程的起点，call LLM
    graph.add_conditional_edges("agent", tools_condition)  # 有 tool_call 就继续，否则 END
    graph.add_edge("tools", "agent")  # 让 agent 看 tool 调用的结果
    return graph.compile()


def _chunk_text(chunk: Any) -> str:
    """从模型流式 chunk 里抠出纯文本（content 有时是 str，有时是块列表）。"""
    if chunk is None:
        return ""
    content = getattr(chunk, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                parts.append(part.get("text") or "")
            elif isinstance(part, str):
                parts.append(part)
        return "".join(parts)
    return str(content) if content is not None else ""


def _tool_output_preview(output: Any, limit: int = 200) -> str:
    """把工具结果收成短预览，避免整段 JSON 刷到前端过程区。"""
    if isinstance(output, ToolMessage):
        output = output.content
    text = output if isinstance(output, str) else str(output)
    return text if len(text) <= limit else text[:limit] + "…"


def _build_history(data: ChatRequest) -> list:
    """前端只传 user/assistant 文本，转成 LangChain 消息对象。"""
    history = []
    for message in data.messages or []:
        if message.role == "user" and message.content.strip():
            history.append(HumanMessage(content=message.content.strip()))
        elif message.role == "assistant" and message.content.strip():
            history.append(AIMessage(content=message.content.strip()))
    if not history:
        raise BusinessException(message="请输入您要对话的内容")
    return history


async def stream_agent(
    db: Session, current_user: User, data: ChatRequest
) -> AsyncIterator[dict]:
    """生成器：边跑 Agent 边 yield 事件，供 SSE 推给前端。

    事件类型：status / tool_start / tool_end / token / done / error
    """
    try:
        if not settings.LLM_API_KEY:
            raise BusinessException(message="未获取到大模型的API Key")
        history = _build_history(data)
        agent = build_agent(db, current_user)
        # *history：把列表拆开，和 SystemMessage 拼成完整 messages
        inputs = {"messages": [SystemMessage(content=SYSTEM_PROMPT), *history]}

        # yield 先交出这一条，生成器暂停，调用方再次取值时继续执行
        yield {"type": "status", "message": "正在思考…"}

        # astream_events：图每走一步（调工具、吐字）都会冒出一个内部事件
        async for event in agent.astream_events(
            inputs,
            version="v2",
            config={"recursion_limit": 10},  # 图执行步数上限，防 agent⇄tools 空转
        ):
            kind = event.get("event")
            if kind == "on_tool_start":
                name = event.get("name") or ""
                yield {
                    "type": "tool_start",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),  # 没有中文映射就退回英文名
                }
            elif kind == "on_tool_end":
                name = event.get("name") or ""
                raw_output = (event.get("data") or {}).get("output")
                yield {
                    "type": "tool_end",
                    "name": name,
                    "label": TOOL_LABELS.get(name, name),
                    # 只给预览；完整结果仍在图内部 messages 里给模型用
                    "preview": _tool_output_preview(raw_output),
                }
                # 方案 B：Agent 锁定实验室后，推一条 ask_date 让前端弹日历。
                # 日期/时段不经过模型，由日历控件产生后走 REST 接口落库。
                if name == "propose_lab_reservation":
                    try:
                        text = raw_output.content if isinstance(raw_output, ToolMessage) else str(raw_output)
                        payload = json.loads(text)
                        if payload.get("ok"):
                            yield {
                                "type": "ask_date",
                                "lab_id": payload.get("lab_id"),
                                "lab_name": payload.get("lab_name"),
                                "open_time": payload.get("open_time"),
                                "close_time": payload.get("close_time"),
                            }
                    except Exception:
                        logger.exception("解析 propose_lab_reservation 结果失败")
            elif kind == "on_chat_model_stream":
                # 只收 agent 节点的字；其它内部节点的噪声丢掉
                meta = event.get("metadata") or {}
                if meta.get("langgraph_node") not in (None, "agent"):
                    continue
                text = _chunk_text((event.get("data") or {}).get("chunk"))
                if text:
                    yield {"type": "token", "content": text}

        # 正常跑完：不要在 done 里再带一份全文，前端已经用 token 拼好了
        yield {"type": "done"}
    except BusinessException as exc:
        # 流已经是 SSE，错误也要用 yield，别 raise 成普通 JSON
        yield {"type": "error", "message": exc.message}
    except Exception as exc:
        logger.exception("Agent 流式执行失败")
        yield {"type": "error", "message": "大模型调用失败，请稍后重试"}
