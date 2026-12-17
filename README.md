# 智能实验室预约系统

> 基于 FastAPI + LangGraph 实现的实验室预约管理系统，依据《FastAPI + LangGraph 从零开发智能实验室预约系统》课程笔记（官网目录 01–29 节）逐步实现。
>
> 仓库地址：https://github.com/kin2123/lab-agent-reservation

## 一、项目概述

本项目为课程学习与实践复现用途的完整工程，采用前后端分离架构，覆盖用户认证、实验室与设备管理、预约与审核等基础业务，并实现了从对话到知识库检索、工具调用、智能体编排与流式输出的完整 AI 能力链路。

- **前端**：Vue 3 + Vite + Element Plus，包含登录注册、角色化菜单、信息管理、预约业务与 AI 助手对话页面。
- **后端**：FastAPI + SQLAlchemy，采用 API / Service 分层，提供统一响应结构、全局异常处理、JWT 鉴权与基于角色的访问控制。
- **AI 能力**：RAG 知识库（ChromaDB + 本地中文向量模型）、Tool Calling、LangGraph Agent、SSE 流式输出与过程可见、结构化日历预约交互。
- **收录范围**：课程官网目录 01–29 节。第 28 节为项目图解、第 29 节为向量模型下载的环境问题记录，均不涉及代码实现；第 30 节（选学：AI 对话页面缓存）未收录。

本项目不包含生产环境部署方案与性能压测结果，课程内容及相关资料的版权归原作者所有。

## 二、技术栈

| 层次 | 技术 |
| --- | --- |
| 前端 | Vue 3、Vite、Vue Router、Element Plus、axios、marked、DOMPurify |
| 后端 | FastAPI、SQLAlchemy、pydantic-settings、PyJWT、bcrypt、Uvicorn |
| 数据存储 | SQLite（默认）/ MySQL 8（可选）、ChromaDB（向量库） |
| AI 组件 | OpenAI 兼容协议、sentence-transformers（`BAAI/bge-small-zh-v1.5`）、LangGraph、langchain-openai |
| 大模型 | 智谱 `glm-4-flash`（免费、支持 function call），可替换为其他支持 tools 的 OpenAI 兼容模型 |
| 版本管理 | Git，HTTPS 远程仓库 |

## 三、目录结构

```
.
├── backend/                     # FastAPI 后端（第 05–27 节）
│   ├── app/
│   │   ├── main.py              # 应用入口：CORS、异常处理、路由汇总、静态资源、lifespan（向量库预热 + 定时扫描）
│   │   ├── config.py            # pydantic-settings 读取 .env（DATABASE_URL / JWT / 上传 / LLM）
│   │   ├── database.py          # engine、SessionLocal、get_db、Base（id/create_time/update_time）
│   │   ├── models/              # user / lab / equipment / reservation
│   │   ├── schemas/             # auth / user / lab / equipment / reservation / ai
│   │   ├── api/                 # auth / user / files / lab / equipment / reservation / ai（/chat/stream SSE）
│   │   ├── services/            # auth / user_service / lab_service / equipment_service / reservation_service /
│   │   │                        # ai_service（RAG + Tool Calling）/ kb_service（向量库）/ agent_tools / agent_service（LangGraph + SSE）
│   │   ├── dependencies/auth.py # get_current_user（JWT 鉴权）、get_current_admin
│   │   ├── utils/               # jwt.py、password.py（bcrypt）
│   │   └── common/              # response.py（Response / PageResponse）、exceptions.py（全局异常）
│   ├── data/
│   │   ├── kb/                  # RAG 知识库 4 篇 Markdown（预约规则 / 开放时间 / 安全规范 / 设备使用）
│   │   └── chroma/              # ChromaDB 本地向量库（首次提问自动生成；修改知识库文档后删除此目录重建）
│   ├── sql/seed_data.sql        # 第 17 节课程测试数据（MySQL 语法，8 间实验室 + 32 台设备）
│   ├── seed.py                  # 初始数据脚本（创建管理员/学生账号并导入实验室与设备，可重复执行）
│   ├── uploads/                 # 上传文件目录（头像等，/uploads 静态挂载）
│   ├── requirements.txt
│   ├── .env                     # 本机运行配置（默认 SQLite），不纳入版本管理
│   └── .env.example             # 配置样例
└── frontend/                    # Vue 3 + Vite + Element Plus 前端（第 02–04、09–27 节）
    ├── src/
    │   ├── main.js / App.vue / assets/css/global.css
    │   ├── router/index.js      # 路由定义与 token 路由守卫
    │   ├── layouts/Layout.vue   # 顶栏（用户下拉：个人信息 / 修改密码 / 退出）与按角色显示的侧边菜单
    │   ├── utils/               # request.js（axios 拦截器）、auth.js（token 存取）、user.js（响应式用户信息）
    │   ├── api/                 # auth / user / file / lab / equipment / reservation / ai（chatStreamApi 使用 fetch + SSE）
    │   ├── components/ReserveDialog.vue   # 预约弹窗（实验室与设备共用）
    │   └── views/               # Login / Register / Home（第 27 节系统首页）/ Profile / Password / User / Lab /
    │                            # Equipment / LabList / LabEquipment / MyReservation / AuditReservation / AIChat
    ├── vite.config.js           # 端口 5173，/api 与 /uploads 代理至 127.0.0.1:8000
    └── package.json
```

## 四、环境要求与快速启动

### 4.1 后端（端口 8000）

```bash
cd backend

# 首次运行：创建虚拟环境并安装依赖（使用阿里云 PyPI 镜像）
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 初始化数据：管理员/学生账号、8 间实验室、32 台设备（可重复执行）
.venv\Scripts\python.exe seed.py

# 设置向量模型镜像源后启动
$env:HF_ENDPOINT="https://hf-mirror.com"          # PowerShell；Git Bash 使用 export HF_ENDPOINT=https://hf-mirror.com
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload-dir app
```

- 接口文档：http://127.0.0.1:8000/docs
- `--reload-dir app`：将热重载范围限定在 `app/`，避免 `data/chroma` 变动触发表重复重载与模型重复加载。
- 模型缓存完成后建议追加 `HF_HUB_OFFLINE=1`（PowerShell 为 `$env:HF_HUB_OFFLINE="1"`），跳过新进程的联网检查。

> **向量模型环境变量说明**：`HF_ENDPOINT` 必须在启动进程之前设置。写入 `backend/.env` 不生效，因为 pydantic-settings 仅将 `.env` 载入 `Settings`，不会注入系统环境变量，而 `huggingface_hub` 在导入时即读取该变量。若首次加载中文向量模型 `BAAI/bge-small-zh-v1.5` 时未配置镜像源，需从 huggingface.co 下载约 180 MB，在国内网络环境下可能超时，表现为启动阶段长时间无响应；模型仅需下载一次，之后使用本地缓存。经实测，模型已缓存但新进程未设置 `HF_ENDPOINT` 时仍会发起联网检查，网络异常时可能返回 502 并导致检索失败。使用 VS Code 调试时，请在 `.vscode/launch.json` 的 configurations 中配置 `"env": { "HF_ENDPOINT": "https://hf-mirror.com" }`。

### 4.2 前端（端口 5173）

```bash
cd frontend
npm install
npm run dev
```

访问 http://127.0.0.1:5173 。

### 4.3 测试账号

| 账号 | 密码 | 角色 | 可访问功能 |
| --- | --- | --- | --- |
| admin | 123456 | 管理员 | 系统首页 / 实验室管理 / 设备列表管理 / 用户管理 / 预约审核 / AI 智能助手 |
| student | 123456 | 学生 | 系统首页 / 实验室列表（查看设备、发起预约）/ 我的预约 / AI 智能助手 |

## 五、配置说明

### 5.1 数据库

课程笔记使用 MySQL：`DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/lab_agent`。当前工程默认采用 `sqlite:///./lab_agent.db`，无需额外数据库服务，SQLAlchemy 自动建表（`users` / `labs` / `equipments` / `reservations`），代码结构与课程一致。

切换至 MySQL 的步骤：

1. 创建数据库 `lab_agent`（字符集 utf8mb4）；
2. 将 `backend/.env` 中的 `DATABASE_URL` 改为上述 MySQL 连接串；
3. 将 `app/models/user.py` 中 `password` 列由 `String(50)` 调整为 `String(100)`（bcrypt 哈希长度为 60 字符，MySQL 严格模式下 50 会报错）；
4. 重启后端。`sql/seed_data.sql` 为原生 MySQL 语法，可直接导入。

### 5.2 大模型（AI 助手，第 21–26 节）

在 `backend/.env` 中配置：

```
LLM_API_KEY=你的智谱 API Key
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4-flash
```

Agent 与 Tool Calling 要求模型支持 `tools` 参数。课程笔记使用 Agnes `agnes-3.0-flash`（`agnes-2.5-flash` 不支持工具调用）；本工程使用智谱 `glm-4-flash`，该模型免费且支持 function call，经实测工具调用与流式输出均正常。更换模型时，仅需修改 `LLM_MODEL` 并重启后端，前提是目标模型支持 OpenAI 兼容的 tools 协议。智谱 API Key 申请入口：https://open.bigmodel.cn/ 。

未配置 Key 时，SSE 接口 `/api/ai/chat/stream` 返回 `data: {"type":"error","message":"未获取到大模型的API Key"}`，不会抛出 HTTP 500，页面可正常打开并显示错误提示。

## 六、按课程节次的实现对照

| 节 | 内容 | 落地文件 |
| --- | --- | --- |
| 02–04 | 创建 Vue 工程、Element Plus、全局样式、Layout、登录注册、路由、退出登录 | `frontend/` 基础文件 |
| 05–06 | 后端工程、依赖清单、config/database、User 模型、schemas、登录 API | `backend/app/*` |
| 07–08 | JWT 工具、bcrypt、鉴权依赖、统一响应 Response、全局异常处理 | `utils/`、`common/`、`dependencies/auth.py` |
| 09–10 | axios 封装与拦截器、token 存储、路由守卫、注册接口（API + Service 分层） | `utils/request.js`、`api/auth.js`、`services/auth.py` |
| 11–12 | 文件上传 API、静态资源挂载、个人信息页（头像上传与校验） | `api/files.py`、`views/Profile.vue` |
| 13–14 | 修改密码、管理员鉴权、用户分页模糊查询与用户管理页 | `api/user.py`、`views/User.vue` |
| 15 | 用户增删改（弹窗表单，新增与编辑共用） | `User.vue`、`user_service` |
| 16 | 实验室管理（模型、分页、CRUD、Lab 页面） | `views/Lab.vue`、`services/lab_service.py` |
| 17 | 设备管理（外键关联实验室、lab_name、筛选、设备页、seed SQL） | `views/Equipment.vue`、`sql/seed_data.sql` |
| 18 | 学生端：实验室列表卡片与设备列表（只读，查询接口改为登录可访问） | `views/LabList.vue`、`views/LabEquipment.vue` |
| 19 | 预约提交（实验室与设备共用接口，含时段冲突校验） | `ReserveDialog.vue`、`services/reservation_service.py` |
| 20 | 我的预约、取消预约、管理员审核 | `views/MyReservation.vue`、`views/AuditReservation.vue` |
| 21 | 过期待审核预约自动取消（后台 60 秒扫描）、AI 对话后端（OpenAI SDK + Prompt） | `services/ai_service.py`、`main.py` lifespan |
| 22 | AI 助手对话页（Markdown 渲染 marked + DOMPurify、Enter 发送） | `views/AIChat.vue`、`api/ai.js` |
| 23 | RAG：ChromaDB + `BAAI/bge-small-zh-v1.5` 本地向量模型、4 篇知识库文档、检索结果注入 system prompt | `services/kb_service.py`、`data/kb/*.md`、`ai_service.py` |
| 24 | Tool Calling：两个只读工具 `list_open_labs` / `list_lab_equipments`，最多 3 轮调用后收尾 | `ai_service.py`（TOOLS / run_tool / chat(db, data)）、`api/ai.py` |
| 25 | LangGraph Agent：5 个工具（含 `create_lab_reservation` 与 `get_today`）、StateGraph + ToolNode | `services/agent_tools.py`、`services/agent_service.py`、`api/ai.py` |
| 26 | SSE 流式：`/api/ai/chat/stream`，事件类型 `status` / `tool_start` / `tool_end` / `token` / `done` / `error` | `agent_service.py`（stream_agent）、`api/ai.py`、`api/ai.js`、`AIChat.vue`、`vite.config.js` |
| 27 | 系统首页：欢迎区、统计卡、能力说明、按角色快捷入口 | `views/Home.vue` |

> 第 25 节的预约日期交互在本工程中改为「方案 B」，详见第八节。

## 七、对课程笔记的修订说明

以下修订均已通过运行验证，主要用于消除笔记中的笔误、补齐片段缺失，以及适配本地运行环境。

1. `services/ai_service.py`：系统提示词按正文说明以 `role="system"` 发送（原文代码块写作 `role="assistant"`）。
2. 路由补充：第 18 节页面跳转 `/manager/lab-equipment?lab_id=x`，笔记未给出对应路由定义，已在 `router/index.js` 中补充 `lab-equipment → LabEquipment.vue`。
3. `frontend/src/api/user.js`：个人信息接口地址按第 13 节修正为 `/api/user/me`（与第 15 节测试说明一致），后端 `GET /user/me` 同步调整。
4. 移除笔记要求删除的临时变量 `VITE_API_BASE_URL`，`request.js` 使用空 baseURL 并经由 Vite 代理（默认 `timeout 30000`，AI 接口单独设为 60000）。
5. 布局菜单 `default-active` 改为动态当前路径；笔记片段中重复声明的静态属性会导致 Vue 模板编译报错，已去重。
6. 本机运行数据库为 SQLite，仅 `.env` 配置差异，其余代码与笔记一致。
7. 第 23 节知识库文档采用笔记正文「修正」后的版本：预约规则第 3 条改为「本人只能取消待审核预约」，设备使用最后一条改为「设备预约与仅预约实验室分别判断冲突、互不占用」，与第 19 节预约服务逻辑保持一致。
8. `kb_service.py` 采用第 25 节的懒加载 `get_embedding_fn()` 与 `warmup()` 版本，而非第 23 节在模块顶层直接构建模型，避免每次热重载重复加载模型；`main.py` lifespan 中使用 `asyncio.to_thread` 预热，失败仅记录日志，不阻塞启动。
9. 第 24 节工具循环按笔记「修正」补充三轮结束后的 `tool_choice="none"` 收尾请求，避免三轮均调用工具时返回 `None`。
10. 第 26 节 SSE 的错误统一以 `yield {"type":"error"}` 返回（本项目的 `BusinessException` 会被全局异常处理为 HTTP 200 + JSON，若直接抛出，前端将按 SSE 解析失败处理）；流式生成器内部使用 `with SessionLocal()` 自建会话（FastAPI 0.115.13 会在发送流之前清理 `get_db` 依赖），并复核 `user.status`。
11. 无 LLM Key 的兜底：`stream_agent` 在入口显式检查 `settings.LLM_API_KEY` 并返回 `error` 事件，不依赖 OpenAI 客户端初始化时的异常。

## 八、预约日期交互设计（方案 B）

课程第 25 节采用由模型生成日期并通过对话确认的方式。实际验证中发现两类问题：其一，模型可能将「23日」解析为 `2023-12-23`；其二，对话中复述的日期与实际提交的工具参数可能不一致，导致预约反复失败。方案 B 将日期与时段的产生交由结构化控件完成，模型不参与日期生成。

- **后端**：`agent_tools.build_tools` 不再注册直接写库的 `create_lab_reservation`，改为注册 `propose_lab_reservation(lab_id)`，仅查询并锁定目标实验室、返回结构化信息；原写库工具代码保留作对照但不启用。`SYSTEM_PROMPT` 明确要求不自行指定日期与时段，仅引导用户在日历中选择。`stream_agent` 在 `on_tool_end` 检测到 `propose_lab_reservation` 成功时，追加推送 `ask_date {lab_id, lab_name, open_time, close_time}` 事件。
- **前端**：`AIChat.vue` 收到 `ask_date` 后，在助手消息中渲染「选择日期与时间」按钮，点击后复用 `ReserveDialog` 组件并预填实验室信息；`ReserveDialog` 提交成功后 `emit('submitted', payload)`，`AIChat` 追加确认消息形成对话闭环。日期由 `el-date-picker` 产出，经 `POST /api/reservation` 落库，不进入模型上下文。
- **验证结果**：以「帮我预约23日的软件工程实验室」复现该场景，SSE 依次返回 `list_open_labs → propose_lab_reservation → ask_date(lab_id=8) → done`，模型未输出任何日期；浏览器端选择 `2026-12-25` 提交后，预约记录为 `2026-12-25 09:00–18:00`，与日历所选一致。前端 `npm run build` 通过。
- **交互原型**：另提供静态 HTML 原型用于展示预期交互，不属于本仓库运行依赖。

## 九、验证记录

### 9.1 基础功能

- 注册、登录、JWT 鉴权、401 处理、403 无权限提示；
- 用户分页搜索、增删改、修改密码、个人信息与头像上传（`/uploads` 静态访问）；
- 实验室 8 间、设备 32 台，支持按实验室筛选、名称搜索与增删改；
- 学生端实验室与设备列表仅显示开放实验室；
- 预约提交、时段冲突提示「该时段已预约」、我的预约列表、取消预约、管理员审核（学生调用审核接口返回 403）；
- AI 助手接口鉴权、未配置 Key 的兜底提示、对话页 Markdown 渲染；
- 前端 `npm run build` 通过，Vite 代理 `/api` 与 `/uploads` 至后端正常。

### 9.2 AI 能力链路（2026-12-17）

- 依赖安装完成：chromadb 1.5.9、langgraph 1.2.11、langchain-openai 1.6.2、langchain-core 1.6.3、sentence-transformers 6.0.1、torch 2.15.0（阿里云镜像源）。
- 向量模型 `BAAI/bge-small-zh-v1.5` 经 `HF_ENDPOINT=https://hf-mirror.com` 下载成功；`data/kb/` 4 篇文档自动入库（`collection count=4`）。「计算机实验室几点开门」命中开放时间文档（score 0.80），「设备损坏怎么办」命中安全规范文档。
- 后端 `import app.main` 通过，SSE 路由 `/api/ai/chat/stream` 已注册；`build_tools` 构建的 5 个工具均可用，其中 `list_open_labs` / `list_lab_equipments` / `get_today` / `search_lab_docs` 已完成真实查库与检索验证。
- LangGraph 图构建通过，节点为 `__start__ → agent → tools → __end__`；`streaming=True`、异步 `agent_node` 与 `astream_events` 事件流均已就绪。
- 接口验证：登录 student/123456 正常；`GET /api/lab/list?status=1` 返回 8 间；未登录调用 `/api/ai/chat/stream` 返回 401；登录后未配置 Key 返回 `data: {"type":"error","message":"未获取到大模型的API Key"}` 且 `content-type: text/event-stream`，前端可正确解析。
- 服务启动预热约 21 秒（模型加载置于 lifespan 阶段，使用 `asyncio.to_thread` 避免阻塞事件循环），与笔记「将首次开销放在启动阶段」的设计一致。
- 前端 `npm run build` 通过（AIChat 分块 95 KB，含 SSE 流式逻辑；系统首页已打包）。

### 9.3 端到端对话与预约

- 使用智谱 `glm-4-flash`（`LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4`）完成端到端验证。「现在有哪些开放的实验室？」的 SSE 依次返回 `status → tool_start(list_open_labs) → tool_end(查到 8 间) → token 逐字输出`，工具调用与流式输出均符合预期；启动需设置 `HF_ENDPOINT` 与 `HF_HUB_OFFLINE`。
- RAG 问答「计算机实验室几点开门？」正确返回开放时间；工具查库「现在有哪些开放的实验室？」正确调用 `list_open_labs` 并列出 8 间；自然语言预约「帮我预约23日的软件工程实验室」正确返回 `ask_date`，模型正文不含年份数字。
- 浏览器端全流程：发送消息 → 显示过程行与正文及「选择日期与时间」按钮 → 弹出日历（预填实验室）→ 选择 `2026-12-28` 提交 → 落库记录为 `2026-12-28 09:00–18:00`，与所选一致 → 对话闭环显示「已为你预约…等待审核」。
- 测试过程中曾发现并修复 SSE `token` 事件丢失问题：方案 B 的改动误将 `elif kind == "on_chat_model_stream":` 分支并入 `on_tool_end`，导致所有场景正文为空；恢复独立分支后三场景均复测通过。

## 十、版本管理

- 采用 Git 管理，远程仓库为 `https://github.com/kin2123/lab-agent-reservation.git`，主分支 `main`。
- 主要提交：改造前基线 `d6d94ce`、方案 B 实现 `222b498`、README 补充 `4f1f4a2`、SSE 正文修复 `327258e`。
- `.gitignore` 排除 `backend/.env`（含真实 API Key）、`backend/.venv/`、`frontend/node_modules/`、`frontend/dist/`、`backend/data/chroma/`、`backend/uploads/` 等本地生成内容与敏感配置，均已确认未被推送至远端。

## 十一、已知限制与说明

- 本项目为课程学习与实践复现用途，未包含生产环境部署方案、容器化编排与性能压测结果。
- AI 助手功能依赖自备的大模型 API Key；默认配置使用智谱免费模型，其能力边界会影响复杂日期推理与多轮工具编排的表现，故预约日期采用结构化控件产生（见第八节）。
- 课程第 30 节（选学：AI 对话页面缓存）未实现。
- 默认使用 SQLite；切换 MySQL 时需同步调整 `User.password` 列宽，详见第 5.1 节。
