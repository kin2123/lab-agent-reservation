# FastAPI + LangGraph 从零开发智能实验室预约系统（按课程笔记 01–29 节实现）

根据《FastAPI + LangGraph 从零开发智能实验室预约系统 · 课程笔记全集》逐步还原的项目。
包含：Vue3 + Element Plus 前端、FastAPI + SQLAlchemy 后端、JWT 登录注册、用户/实验室/设备/预约/审核全套业务，以及完整 AI 能力链：对话 → RAG 知识库 → Tool Calling → LangGraph Agent → SSE 流式过程可见，第 27 节收官首页。

> 说明：课程 30 节（选学：AI 对话页面缓存）暂未收录；28 是项目图解、29 是踩坑记录（向量模型下载），不产生代码。本工程已实现到官网目录第 29 节。

## 目录结构

```
.
├── backend/                     # FastAPI 后端（第 05–27 节）
│   ├── app/
│   │   ├── main.py              # FastAPI 入口：CORS、异常处理、路由汇总、静态资源、lifespan（向量库预热 + 定时扫描）
│   │   ├── config.py            # pydantic-settings 读取 .env（DATABASE_URL / JWT / 上传 / LLM）
│   │   ├── database.py          # engine、SessionLocal、get_db、Base（id/create_time/update_time）
│   │   ├── models/              # user / lab / equipment / reservation
│   │   ├── schemas/             # auth / user / lab / equipment / reservation / ai
│   │   ├── api/                 # auth / user / files / lab / equipment / reservation / ai（/chat/stream SSE）
│   │   ├── services/            # auth / user_service / lab_service / equipment_service / reservation_service /
│   │   │                        # ai_service（RAG+Tool Calling）/ kb_service（向量库）/ agent_tools / agent_service（LangGraph+SSE）
│   │   ├── dependencies/auth.py # get_current_user（JWT 鉴权）、get_current_admin
│   │   ├── utils/               # jwt.py、password.py（bcrypt）
│   │   └── common/              # response.py（Response / PageResponse）、exceptions.py（全局异常）
│   ├── data/
│   │   ├── kb/                  # RAG 知识库 4 篇 md（预约规则/开放时间/安全规范/设备使用）
│   │   └── chroma/              # ChromaDB 本地向量库（首次提问自动生成，改 md 后删此目录重建）
│   ├── sql/seed_data.sql        # 第 17 节课程测试数据（MySQL 语法，8 间实验室 + 32 台设备）
│   ├── seed.py                  # 初始数据脚本（建管理员/学生账号 + 导入实验室/设备，可重复执行）
│   ├── uploads/                 # 上传文件目录（头像等，/uploads 静态挂载）
│   ├── requirements.txt
│   ├── .env                     # 本机运行配置（默认 SQLite，见下方说明）
│   └── .env.example             # 课程原始配置样例（MySQL + JWT + LLM）
└── frontend/                    # Vue3 + Vite + Element Plus 前端（第 02–04、09–27 节）
    ├── src/
    │   ├── main.js / App.vue / assets/css/global.css
    │   ├── router/index.js      # 路由 + token 路由守卫
    │   ├── layouts/Layout.vue   # 顶栏（用户下拉：个人信息/修改密码/退出）+ 侧边菜单（按角色显示）
    │   ├── utils/               # request.js（axios 拦截器）、auth.js（token 存取）、user.js（响应式用户信息）
    │   ├── api/                 # auth / user / file / lab / equipment / reservation / ai（chatStreamApi 走 fetch+SSE）
    │   ├── components/ReserveDialog.vue   # 预约弹窗（实验室/设备共用）
    │   └── views/               # Login / Register / Home（第27节收官首页）/ Profile / Password / User / Lab / Equipment /
    │                            # LabList / LabEquipment / MyReservation / AuditReservation / AIChat（打字机+过程可见）
    ├── vite.config.js           # 端口 5173，/api 与 /uploads 代理到 127.0.0.1:8000
    └── package.json
```

## 快速启动

### 1) 后端（端口 8000）

```bash
cd backend

# 初次：创建虚拟环境并安装依赖（课程用阿里云源）
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 初始化数据（管理员/学生账号 + 8 间实验室 + 32 台设备；可重复执行）
.venv\Scripts\python.exe seed.py

# 启动（关键：先设 HF 镜像，否则首次加载中文向量模型 BAAI/bge-small-zh-v1.5 会从 huggingface.co 下载约 180MB，
#        国内直连经常超时、表现为「启动卡死」。模型只需下载一次，之后走本地 ~/.cache/huggingface。）
$env:HF_ENDPOINT="https://hf-mirror.com"          # PowerShell；Git Bash 用 export HF_ENDPOINT=https://hf-mirror.com
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload-dir app
# 接口文档: http://127.0.0.1:8000/docs
# --reload-dir app：热重载只盯 app/，避免 data/chroma 变动触发反复重载、反复加载模型
# 模型下好后建议加 $env:HF_HUB_OFFLINE="1"，跳过每次新进程的联网检查
# （实测：模型即使已在缓存，不设 HF_ENDPOINT 的新进程仍会联网检查，国内网络下可能返回 502 导致检索失败）
```

> 注：`HF_ENDPOINT` 必须写在**启动进程之前**——写进 `backend/.env` 无效（pydantic 只把 .env 喂给 Settings，不会进系统环境变量；huggingface_hub 在 import 时就读取它）。VSCode F5 调试请在 `.vscode/launch.json` 的 configurations 里加 `"env": { "HF_ENDPOINT": "https://hf-mirror.com" }`。

### 2) 前端（端口 5173）

```bash
cd frontend
npm install
npm run dev
# 打开 http://127.0.0.1:5173
```

### 3) 测试账号

| 账号 | 密码 | 角色 | 能看到 |
| --- | --- | --- | --- |
| admin | 123456 | 管理员 | 系统首页 / 实验室管理 / 设备列表管理 / 用户管理 / 预约审核 / AI智能助手 |
| student | 123456 | 学生 | 系统首页 / 实验室列表（→ 查看设备 → 预约）/ 我的预约 / AI智能助手 |

## 配置说明

### 数据库：默认 SQLite，可一键切 MySQL

- 课程原文使用 MySQL：`DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/lab_agent`。
- 本机 MySQL 8 服务在运行但 root 密码未知，为了不阻塞开发，`.env` 里先用了 `sqlite:///./lab_agent.db`（代码与课程完全一致，SQLAlchemy 自动建表 `users/labs/equipments/reservations`）。
- 切回 MySQL：在 MySQL 里建库 `lab_agent`（utf8mb4），把 `backend/.env` 的 `DATABASE_URL` 改为上面那行（同时把 `app/models/user.py` 里 `password` 列由 `String(50)` 放宽到 `String(100)`，bcrypt 哈希为 60 字符，MySQL 严格模式下 50 会报错），重启后端即可；`sql/seed_data.sql` 是原生 MySQL 语法，可直接导入。

### 大模型（AI 助手，第 21–26 节）

`backend/.env` 中（本机实测用智谱 GLM 免费模型，走 OpenAI 兼容协议）：

```
LLM_API_KEY=你的智谱 API Key
LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
LLM_MODEL=glm-4-flash
```

> 模型要求：**Agent / Tool Calling 必须用支持 tools 的模型**。课程原文用 Agnes `agnes-3.0-flash`（`agnes-2.5-flash` 不支持工具调用）；本机改用智谱 **`glm-4-flash`**（免费且支持 function call，已实测工具调用 + 流式正常）。换其他模型时只要支持 OpenAI 兼容的 tools 即可，改 `LLM_MODEL` 重启后端生效。智谱 Key 申请：https://open.bigmodel.cn/

未配置 Key 时，SSE 接口 `/api/ai/chat/stream` 会以 `data: {"type":"error","message":"未获取到大模型的API Key"}` 返回（不报 500），页面可正常打开并提示错误。

## 按课程逐节实现记录

| 节 | 内容 | 落地文件 |
| --- | --- | --- |
| 02–04 | 创建 Vue 工程、Element Plus、全局样式、Layout、Login/Register、路由、退出登录 | `frontend/` 基础文件 |
| 05–06 | 后端工程、requirements、config/database、User 模型、schemas、登录 API | `backend/app/*` |
| 07–08 | JWT 工具、bcrypt、鉴权依赖、统一响应 Response、全局异常处理 | `utils/`、`common/`、`dependencies/auth.py` |
| 09–10 | axios 封装与拦截器、token 存储、路由守卫、注册接口（API+Service 分层） | `utils/request.js`、`api/auth.js`、`services/auth.py` |
| 11–12 | 文件上传 API、静态资源挂载、个人信息页（头像上传、校验） | `api/files.py`、`views/Profile.vue` |
| 13–14 | 修改密码、管理员鉴权、用户分页模糊查询与用户管理页 | `api/user.py`、`views/User.vue` |
| 15 | 用户增删改（弹窗表单、新增/编辑共用） | User.vue / user_service |
| 16 | 实验室管理（模型、分页、CRUD、Lab.vue） | `views/Lab.vue`、`services/lab_service.py` |
| 17 | 设备管理（外键关联实验室、lab_name、筛选、Equ 页、seed SQL） | `views/Equipment.vue`、`sql/seed_data.sql` |
| 18 | 学生端：实验室列表卡片 + 设备列表（只读，查询接口改为登录可访问） | `views/LabList.vue`、`views/LabEquipment.vue` |
| 19 | 预约提交（实验室/设备共用接口；时段冲突校验） | `ReserveDialog.vue`、`services/reservation_service.py` |
| 20 | 我的预约、取消、管理员审核 | `views/MyReservation.vue`、`views/AuditReservation.vue` |
| 21 | 过期待审核自动取消（后台 60s 扫描）、AI 对话后端（OpenAI SDK + Prompt） | `services/ai_service.py`、`main.py` lifespan |
| 22 | AI 助手对话页（Markdown 渲染 marked + DOMPurify、Enter 发送） | `views/AIChat.vue`、`api/ai.js` |
| 23 | RAG：ChromaDB + `BAAI/bge-small-zh-v1.5` 本地向量模型，4 篇知识库 md，检索资料注入 system | `services/kb_service.py`、`data/kb/*.md`、改 `ai_service.py` |
| 24 | Tool Calling：两个只读工具 `list_open_labs` / `list_lab_equipments`，模型自主调用（最多 3 轮 + 收尾） | `ai_service.py`（TOOLS / run_tool / chat(db, data)）、`api/ai.py` |
| 25 | LangGraph Agent：5 个工具（含 `create_lab_reservation` 写库 + `get_today`）、StateGraph + ToolNode，确认后落库 | `services/agent_tools.py`、`services/agent_service.py`、改 `api/ai.py` |
| 26 | SSE 流式：登录后可访问 `/api/ai/chat/stream`，`status`/`tool_start`/`tool_end`/`token`/`done`/`error` 事件 | `agent_service.py`（stream_agent）、`api/ai.py`、`api/ai.js`（chatStreamApi）、`AIChat.vue`、`vite.config.js` |
| 27 | 收官首页：欢迎区 + 统计卡 + 能力说明 + 按角色快捷入口 | `views/Home.vue` |

## 与笔记原文的少量差异（均已验证）

1. `services/ai_service.py`：系统提示词按正文说明以 `role="system"` 发送（原文代码块写成了 `role="assistant"`）。
2. 路由补充：第 18 节页面跳转 `/manager/lab-equipment?lab_id=x`，笔记未给对应路由定义，已在 `router/index.js` 补上 `lab-equipment → LabEquipment.vue`。
3. `frontend/src/api/user.js`：个人信息接口地址按第 13 节修正为 `/api/user/me`（与第 15 节测试说明一致）；后端 `GET /user/me` 同步。
4. 笔记要求删除的临时 `VITE_API_BASE_URL` 已移除，`request.js` 使用空 baseURL 走 Vite 代理（`timeout 30000`，AI 接口单独 60000）。
5. 布局菜单 `default-active` 采用动态当前路径（笔记片段里重复写了静态属性，会导致 Vue 模板编译报重复属性，已去重）。
6. 本机运行数据库为 SQLite（仅 `.env` 差异），其余代码与笔记一致。
7. 第 23 节知识库文档采用笔记正文「修正」后的版本：预约规则第 3 条改为「本人只能取消待审核预约」，设备使用最后一条改为「设备预约与仅预约实验室分别判断冲突、互不占用」——与第 19 节预约服务的实际逻辑一致。
8. `kb_service.py` 采用第 25 节的懒加载 `get_embedding_fn()` + `warmup()` 版本（而非第 23 节模块顶层直接建模型），避免每次 reload 反复加载模型；`main.py` lifespan 里用 `asyncio.to_thread` 预热，失败只记日志不阻塞启动。
9. 第 24 节工具循环按笔记「修正」补了三轮结束后的 `tool_choice="none"` 收尾请求，避免三轮都在调工具时返回 `None`。
10. 第 26 节 SSE 的错误统一走 `yield {"type":"error"}`（本项目 `BusinessException` 会被全局处理成 HTTP 200 + JSON，若直接 raise，前端会当 SSE 解析失败）；流式工具在生成器内部用 `with SessionLocal()` 自建会话（FastAPI 0.115.13 会在发流前清理 `get_db` 依赖），并复核 `user.status`。
11. 无 LLM Key 的兜底：`stream_agent` 在开头显式检查 `settings.LLM_API_KEY`，以 `error` 事件返回，不依赖 OpenAI 客户端初始化时报错。

## 已验证的功能（冒烟测试）

- 注册 / 登录 / JWT 鉴权 / 401 处理 / 403 无权限提示
- 用户分页搜索、增删改、修改密码、个人信息与头像上传（/uploads 静态访问）
- 实验室 8 间、设备 32 台（按实验室筛选、名称搜索、增删改）
- 学生端实验室/设备列表（只显示开放实验室）
- 预约提交、时段冲突提示「该时段已预约」、我的预约列表、取消、管理员审核（学生调审核接口返回 403）
- AI 助手接口鉴权与未配置 Key 的兜底提示、对话页 Markdown 渲染
- 前端 `npm run build` 通过；Vite 代理 `/api`、`/uploads` 到后端正常

### 第 23–27 节新增验证（2026-12-17）

- 依赖安装成功：chromadb 1.5.9 / langgraph 1.2.11 / langchain-openai 1.6.2 / langchain-core 1.6.3 / sentence-transformers 6.0.1 / torch 2.15.0（阿里云源）。
- 向量模型 `BAAI/bge-small-zh-v1.5` 经 `HF_ENDPOINT=https://hf-mirror.com` 下载成功；`data/kb/` 4 篇 md 自动入库（`collection count=4`）。检索「计算机实验室几点开门」正确命中开放时间文档（score 0.80），「设备损坏怎么办」命中安全规范。
- 后端 `import app.main` 通过，SSE 路由 `/api/ai/chat/stream` 已注册；5 个 Agent 工具 `build_tools` 通过，`list_open_labs` / `list_lab_equipments` / `get_today` / `search_lab_docs` 均真实查库/检索成功。
- LangGraph 图构建通过，节点为 `__start__ → agent → tools → __end__`；`streaming=True`、异步 `agent_node`、`astream_events` 事件流代码就绪。
- 接口冒烟：登录 student/123456 正常；`GET /api/lab/list?status=1` 返回 8 间；未登录调 `/api/ai/chat/stream` 返回 401；登录后无 Key 返回 `data: {"type":"error","message":"未获取到大模型的API Key"}` 且 `content-type: text/event-stream`（前端可正确解析）。
- 服务启动预热约 21 秒（模型加载在 lifespan 阶段，用 `asyncio.to_thread` 不阻塞事件循环），符合笔记「把首次开销付在启动阶段」的设计。
- 前端 `npm run build` 通过（AIChat 分块 95KB 含 SSE 流式逻辑，Home 收官首页已打包）。
- **端到端真实对话已跑通**（2026-12-17）：本机用智谱免费模型 `glm-4-flash`（`LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4`）。实测「现在有哪些开放的实验室？」：SSE 依次返回 `status → tool_start(list_open_labs) → tool_end(查到 8 间) → token 逐字输出`，工具查库与打字机效果均正常。启动需带 `HF_ENDPOINT`/`HF_HUB_OFFLINE`。

### 方案 B：预约日期改由日历控件产生（2026-12-17，替代课程第 25 节的「模型定日期 + 对话确认」）

课程原做法让 Agent 自己生成日期并靠提示词确认，实测暴露两个问题：用户说「23日」被 `glm-4-flash` 脑补成 `2023-12-23`；复述的日期与实际传给工具的参数不一致，反复预约失败。方案 B 把日期从模型手里彻底拿走：

- **后端**：`agent_tools.build_tools` 不再注册 `create_lab_reservation`（直接写库）工具，改注册 `propose_lab_reservation(lab_id)`——只查库锁定实验室并返回结构化信息；原写库工具代码保留作对照但已停用。`SYSTEM_PROMPT` 明确要求「不自己指定日期时段、只引导用户在日历选」。`stream_agent` 在 `on_tool_end` 检测到 `propose_lab_reservation` 成功时，额外推一条 `ask_date {lab_id, lab_name, open_time, close_time}` SSE 事件。
- **前端**：`AIChat.vue` 收到 `ask_date` 后，在助手气泡里渲染「选择日期与时间」按钮，点击复用现有 `ReserveDialog`（预填实验室名）；`ReserveDialog` 提交成功 `emit('submitted', payload)`，`AIChat` 追加「已选时间」+「已提交待审核」两条消息形成闭环。日期由 `el-date-picker` 控件产出，走 `POST /api/reservation` 落库，**全程不进模型上下文**。
- **验证**：复现原翻车场景「帮我预约23日的软件工程实验室」，SSE 依次返回 `list_open_labs → propose_lab_reservation → ask_date(lab_id=8) → done`，模型未输出任何日期；浏览器实测点按钮弹出日历、输入 `2026-12-25` 提交，预约记录落库为 `2026-12-25 09:00–18:00`，与日历所选完全一致。前端 `npm run build` 通过。
- **git 备份**：改造前基线 `d6d94ce`，方案 B `222b498`。`.env`（含真实 Key）、`.venv`、`node_modules`、`data/chroma` 均在 `.gitignore` 中，不入库。
- 交互原型：`D:/WorkBuddyUse/日常提问/output/预约日历方案B_交互原型.html`（静态可点）。
