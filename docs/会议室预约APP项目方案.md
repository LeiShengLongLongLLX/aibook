# AIBook Room · 办公室会议室智能预约 App 项目方案

> 依据《AI 预约管理平台 · AIBook》总体方案（README v1.0，2026-10-13）裁剪的**落地实施方案**。  
> 业务只做一件事：企业内部办公室的会议室预约。员工侧最终交付物是 **Android App**（同一套代码同时产出 H5，便于答辩演示）。  
> 文档版本：v1.0　　日期：2026-10-27　　适用：2026 级工程师实训（电类）小组实施

---

## 1. 我们要做什么

### 1.1 一句话

员工打开 App，用一句话订到合适的会议室；行政在 Web 后台管房间、看占用、处理审批；系统自己挡冲突、发提醒、把没人来的房间释放给候补的人。

示例：

> “帮我约明天下午，8 个人，要投影，大概一小时。”

App 在对话里抽出人数、设备、时段，推出 2～3 间可用会议室（带推荐理由），用户点一张卡片或回一句“就 A301”，预约写入数据库，手机立刻收到确认，会前 24 小时和 30 分钟再各提醒一次。

### 1.2 和总体方案的关系

README 描述的是一套可覆盖医疗、家政、培训、政务的通用平台。本小组**不改技术指标、不改分层架构、不改多 Agent 分工**，只把领域模型落到会议室：

| README 里的通用概念 | 本项目的会议室含义 |
| --- | --- |
| 可预约资源 `resource` | 会议室（容量、楼层、设备） |
| 服务项目 `service_item` | 会议类型：普通会 / 视频会 / 培训，决定默认时长和会后缓冲 |
| 客户 `customer` | 本公司员工 |
| 服务人员 `user` | 不作为预约对象。人员只作为预约人、参会人、审批人 |
| 爽约 `no_show` | 订了房间但无人到场、未签到 |
| 候补 `waitlist` | 热门时段订满后排队，释放后按顺序通知 |
| 全渠道 | **本期主交付 App + 管理后台 Web**；H5 随 App 同一套代码产出；小程序与电话语音留接口，不作为本期验收项 |

验收仍对齐 README 第二章的指标：意图识别 ≥ 90%，槽位提取 ≥ 85%，AI 自助解决率 ≥ 75%，多轮完成率 ≥ 88%，API 平均响应 < 1 秒，流式首字 < 1.5 秒，冲突检测 < 500 毫秒，单次预约 ≤ 1 分钟，通知到达率 ≥ 95%。

### 1.3 本期边界

**本期要做完**

- 员工 App：对话预约、语音输入、会议室浏览、我的预约、改期、取消、签到、候补、消息
- 传统表单预约（AI 失败时的兜底，任务书明确要求保留）
- 管理后台：会议室档案、占用日历、封停、审批、员工部门、通知记录、利用率看板
- 冲突检测（数据库排他约束 + 应用层预检）
- 多 Agent：路由、预约办理、知识咨询、行为分析
- 确认通知 + 会前两次提醒
- 评测集与可观测（Langfuse）

**本期明确不做**

- 电话语音 / FreeSWITCH（README 的渠道之一，实训周期内不作为交付）
- 微信支付、对外营业的定价
- 与 Outlook / 飞书日历双向同步（数据模型预留 `external_event_id`，不实现同步）
- iOS 上架（交付 Android APK；iOS 需开发者账号，代码层不阻断，但不作为验收）
- 跨公司 SaaS 运营后台（表结构保留 `tenant_id`，种子数据只有一家公司）

---

## 2. 角色与场景

### 2.1 角色

| 角色 | 使用端 | 能做的事 |
| --- | --- | --- |
| 员工 | App | 订房间、改期、取消、签到、看自己的预约、候补 |
| 部门助理 | App | 在员工能力之上，可替本部门同事代订 |
| 行政（设施管理员） | Web 后台 | 维护会议室、封停、审批特殊房间、处理投诉转人工、看报表 |
| 系统管理员 | Web 后台 | 部门、账号、角色、通知模板、模型与知识库配置 |

一个账号可同时是员工和行政。App 只暴露员工侧能力；审批和档案配置只在 Web 完成。答辩时手机投屏走 App，笔记本走后台。

### 2.2 六条必须跑通的业务

1. **对话预订**：口语 → 抽槽 → 推荐 → 确认 → 落库 → 推送。
2. **条件匹配**：人数、设备（投影 / 视频会议 / 白板）、楼栋、时长同时生效。容量不够或设备缺失的房间不出现在结果里。
3. **冲突失败可恢复**：两人同时订同一间同一时段，只有一人成功；失败者看到替补时段或替补房间。
4. **改期与取消**：本人可改、可取消；开始前 2 小时内取消记一次“临期取消”，供爽约风险使用。
5. **签到与释放**：开始前 15 分钟到开始后 15 分钟可在 App 签到。开始后 15 分钟仍未签到，预约记为爽约，房间释放，队首候补收到通知。
6. **表单兜底**：对话超过 3 轮仍缺必填槽位，或工具连续失败，推出表单页，字段已填好的部分自动带入。

### 2.3 会议室业务规则（写进代码，不靠模型记）

这些规则放在调度内核里，Agent 只能通过工具读取结果，不能自己“觉得可以订”。

| 规则 | 取值（可在后台改） | 说明 |
| --- | --- | --- |
| 开放时间 | 工作日 08:00–21:00 | 之外的时间直接不可约 |
| 可提前预约 | 最多 14 天 | 查询窗口与此一致，保证冲突计算 < 500ms |
| 最短 / 最长 | 30 分钟 / 4 小时 | 步长 30 分钟 |
| 会后缓冲 | 10 分钟 | 不展示给用户，但占用计算要扣掉，留给收拾 |
| 最小提前量 | 30 分钟 | 不允许订“现在立刻开始” |
| 普通会议室 | 提交即 `confirmed` | 全员可订 |
| 特殊会议室（如董事会议室） | 提交为 `pending`，行政通过后变 `confirmed` | 未通过不占最终名额，但预留 30 分钟，超时自动取消 |
| 部门专属房间 | 仅本部门可见、可订 | 其他部门搜索结果中不出现 |
| 自助取消截止 | 开始前 2 小时 | 之内只能走行政取消 |
| 签到窗口 | 开始前 15 分钟 ～ 开始后 15 分钟 | 超时未签到 → `no_show` 并释放 |
| 候补 | 同一房间、同一期望时段最多排队 20 人 | 释放后通知队首，15 分钟内确认，否则顺延 |

预约状态：

```text
pending ──通过──▶ confirmed ──签到──▶ checked_in ──结束──▶ completed
   │                  │
   │超时/驳回          ├─未签到──▶ no_show
   ▼                  ├─改期──▶ rescheduled ──▶ confirmed（新时段）
cancelled             └─取消──▶ cancelled
```

只有 `pending` 和 `confirmed` 参与房间占用。`checked_in` 之后房间仍算占用直到结束，但不再允许别人候补抢占。

---

## 3. 总体架构

员工 App、H5、管理后台都只访问同一套 API。业务规则只写在服务端一次。

```mermaid
flowchart TB
    subgraph APP["员工侧 · 主交付"]
        P1["Android App<br/>uni-app Vue3"]
        P2["H5 演示版<br/>同一套代码"]
    end

    subgraph ADM["行政侧"]
        P3["Web 管理后台<br/>Vue3 + Element Plus"]
    end

    subgraph GW["接入"]
        G1["Nginx"]
        G2["FastAPI 网关<br/>JWT · 限流 · 租户"]
        G3["对话通道<br/>App/后台走 WebSocket<br/>H5 走 SSE"]
    end

    subgraph AG["AI 编排 · 无状态"]
        R["Router Agent"]
        B["Booking Agent"]
        K["Knowledge Agent"]
        AN["Analytics Agent"]
    end

    subgraph CORE["业务内核"]
        S["scheduling-core<br/>可用时段 · 打分推荐"]
        API["server-api<br/>预约 / 房间 / 审批 / 签到"]
        N["notification-worker<br/>Celery"]
    end

    subgraph DATA["数据"]
        PG[("PostgreSQL 16<br/>pgvector + 排他约束")]
        RD[("Redis 7<br/>会话 · 时段缓存 · 队列")]
    end

    subgraph LLM["模型"]
        L1["云端兼容接口<br/>DeepSeek / 通义千问"]
        L2["可选 vLLM 本地 Qwen3"]
    end

    P1 --> G1
    P2 --> G1
    P3 --> G1
    G1 --> G2
    G2 --> G3 --> R
    R --> B
    R --> K
    R --> AN
    B --> S
    B --> API
    S --> PG
    API --> PG
    API --> RD
    S --> RD
    API --> N
    R --> L1
    B --> L1
    L2 -.有 GPU 时切换.-> R
```

四条架构约束，直接沿用 README，实现时不许破：

1. **渠道里不写业务。** App 不计算“这间房能不能订”，只展示服务端给出的时段和卡片。
2. **Agent 不直接写数据库。** 创建、改期、取消只能走工具，工具内部调 `server-api`。
3. **会话状态不放在进程内存。** LangGraph Checkpointer 用 PostgreSQL，进行中的对话上下文热数据放 Redis。任一进程挂了，用户下一句仍能接上。
4. **冲突以数据库为准。** 应用层先算出可订时段；真正插入时由 PostgreSQL 排他约束挡住并发双订。

一次成功预约的链路：

```mermaid
sequenceDiagram
    participant U as 员工 App
    participant G as 对话网关
    participant B as Booking Agent
    participant S as 调度内核
    participant DB as PostgreSQL
    participant N as 通知

    U->>G: 帮我约明天下午，8人，要投影，一小时
    G-->>U: 先推送 intent 事件（首字目标 < 1.5s）
    G->>B: book_room + 已抽出的槽位
    B->>S: search_rooms(人数, 设备, 日期, 时长)
    S->>DB: 开放时段 − 封停 − 已占用 − 缓冲
    S-->>B: Top3 会议室 + 理由
    B-->>U: 推荐卡片 A301 / B205 / C102
    U->>B: 就 A301
    B->>DB: create_booking（幂等键 + 排他约束）
    DB-->>B: confirmed
    B-->>U: 预约成功卡
    B->>N: 立即确认 + 会前 24h + 会前 30min
```

---

## 4. 技术选型

| 层次 | 选型 | 版本目标 | 本项目里它负责什么 |
| --- | --- | --- | --- |
| 员工 App / H5 | **uni-app（Vue 3）+ Vite** | uni-app 稳定版，Node 20 | 唯一用户端。编译 Android APK，同时出 H5 |
| 对话 UI | **@tdesign/uniapp-chat** | chat 0.2.x | 流式 Markdown、思考过程折叠，避免自研聊天气泡 |
| App 状态 | Pinia | 2.x | 登录态、当前会话、未读消息 |
| 管理后台 | **Vue 3 + Element Plus + Vite + ECharts** | Vue 3.5 / Element Plus 2.14 | 房间档案、日历总览、审批、看板 |
| 后端语言 | **Python 3.12** | — | Agent、排班、语音都在 Python 生态 |
| Web 框架 | **FastAPI** | 0.115+ | REST + WebSocket，自带 OpenAPI |
| Agent | **LangGraph + LangChain** | langgraph 1.2 / langchain 1.4 | Subagents-as-Tools。不用已归档的 langgraph-supervisor |
| 主模型 | 云端 OpenAI 兼容接口（DeepSeek 或通义千问） | — | 实训默认，无 GPU 也能跑 |
| 路由小模型 | 同厂商的轻量型号，或本地 Qwen3-1.7B | — | 意图分类，压低首字延迟 |
| 本地推理（可选） | vLLM | 0.11 | 有 ≥16GB 显存再启用，接口与云端一致 |
| 数据库 | **PostgreSQL 16** | btree_gist、pgvector | 预约主数据、排他约束、知识库向量 |
| 缓存 / 队列 | **Redis 7 + Celery** | — | 时段缓存、限流、提醒任务 |
| 迁移 | Alembic | — | 表结构版本 |
| 语音识别 | FunASR SenseVoice-Small | funasr 1.4 | App 按住说话。无 GPU 时该按钮隐藏，文字对话不受影响 |
| 对象存储 | 本地 MinIO 或磁盘目录 | — | 语音临时文件，7 天后清理 |
| 观测 | Langfuse + Prometheus + Grafana | — | 对话 Trace、意图准确率、接口耗时 |
| 部署 | Docker Compose | — | 开发与答辩演示。K8s 清单按 README 预留，不作为本期必跑 |

### 4.1 为什么用户端用 uni-app 做 App

任务书要求最终以 App 呈现，同时 README 已指定 uni-app。用这一套而不是另起 Flutter / 原生的原因很具体：

- 一套 Vue 代码编译 **Android App** 和 **H5**。答辩现场没装包时，可以打开 H5，功能同一套接口。
- `@tdesign/uniapp-chat` 已支持流式输出，对话页不用从零写。
- 后续若学校要求补一版微信小程序，仍是这一套工程，加一个编译目标即可。

打包约定：HBuilderX 云打包，`minSdkVersion 24`（Android 7.0），产出可安装的 APK。调试阶段用自定义调试基座连本地或局域网 API。

### 4.2 App 上的流式对话用 WebSocket

H5 使用 README 中的 SSE。**App 运行时对 SSE 支持不稳定**，员工端对话统一走 WebSocket，事件名与 SSE 保持一致：`intent`、`slot`、`delta`、`tool_call`、`card`、`done`、`error`。管理后台如果嵌一个“代客预约”对话，也走 WebSocket。这样首字延迟指标在 App 上同样可测。

### 4.3 模型怎么接

业务代码只依赖一个 OpenAI 兼容的 `base_url + api_key + model`。`.env` 用 `LLM_PROVIDER=cloud_api` 起步。有 GPU 的机器再把 `LLM_PROVIDER` 改成 `vllm`，Agent 代码不动。Router 用轻量模型，Booking / Knowledge 用主模型。vLLM 若启用，必须带上 README 5.2 节的参数：`--enable-auto-tool-choice`、`--tool-call-parser` 与模型匹配、`--max-model-len 32768`。

---

## 5. 前端方案

### 5.1 员工 App 信息架构

底部四个 Tab：

| Tab | 页面 | 作用 |
| --- | --- | --- |
| 助手 | 对话首页 | 默认落点。文本 + 按住说话 + 推荐卡片 |
| 会议室 | 列表 / 筛选 / 房间详情 | 按容量、设备、楼层找房间，看本周占用 |
| 预约 | 我的预约 | 待参加、待审批、历史、候补 |
| 我的 | 个人中心 | 资料、偏好、消息、关于 |

从任意推荐卡片都能进入「确认页」。确认页是对话和表单共用的最后一步，避免两套提交逻辑。

页面清单：

| 路由 | 页面 | 关键交互 |
| --- | --- | --- |
| `/pages/login/index` | 登录 | 工号 + 密码，或手机号验证码。存 access / refresh token |
| `/pages/chat/index` | AI 助手 | 流式气泡；下方快捷语：“订明天下午”“我的预约”“取消上一场” |
| `/pages/rooms/index` | 会议室列表 | 筛选：人数、投影、视频会议、白板、楼栋 |
| `/pages/rooms/detail` | 房间详情 | 周视图占用条，点空档进入确认页 |
| `/pages/booking/confirm` | 确认预约 | 房间、时间、主题、参会人；提交按钮 |
| `/pages/booking/form` | 表单兜底 | 对话失败时进入，已识别槽位预填 |
| `/pages/booking/list` | 我的预约 | 分段：即将开始 / 待审批 / 已结束 |
| `/pages/booking/detail` | 预约详情 | 改期、取消、签到、查看参会人 |
| `/pages/waitlist/index` | 我的候补 | 排队位置，15 分钟确认倒计时 |
| `/pages/message/index` | 消息 | 确认、提醒、审批结果、候补转正 |
| `/pages/me/index` | 我的 | 常用房间、常用时段，给推荐打分用 |

视觉：浅色办公风，主色用一种蓝色即可。会议室卡片固定展示四项：名称、容量、楼层、设备图标，外加一行推荐理由。成功、冲突、待审批用三种明确状态色，不靠用户读长段落。

### 5.2 对话里的三种卡片

模型只负责理解和生成说明文字。**真正改数据的动作由卡片按钮触发**，按钮调用 REST，不让模型直接说“已经帮你订好了”却没写库。

| 卡片 | 何时出现 | 按钮 |
| --- | --- | --- |
| 推荐卡 | `search_rooms` 返回后 | 「就这间」进入确认页并带上 room_id 与时段 |
| 成功卡 | 创建成功 | 「查看详情」「添加到手机日历（本地）」 |
| 冲突卡 | 排他约束失败或预检已满 | 「看替补」「加入候补」「改时间」 |

槽位还缺时不发卡片，只发一句澄清，例如：“时长按 1 小时可以吗？”澄清最多 3 轮，第 4 轮改为跳转表单兜底。

### 5.3 App 工程结构

```text
apps/mobile-app/
├── pages/                  # 上表路由
├── components/
│   ├── RoomCard.vue
│   ├── BookingCard.vue
│   ├── SlotChips.vue       # 已识别：明天 / 8人 / 投影 / 60分钟
│   └── VoiceHoldButton.vue
├── stores/                 # user, chat, booking
├── api/
│   ├── http.ts             # REST，自动带 Authorization 与 X-Tenant-Id
│   └── chat-socket.ts      # WebSocket 事件解析
├── utils/time.ts           # 一律按 Asia/Shanghai 展示
├── manifest.json           # App 包名、图标、权限（录音、网络）
└── pages.json
```

客户端约定：

- 所有写请求带 `Idempotency-Key`（UUID）。用户连点“确认”只会生成一条预约。
- Token 过期用 refresh 换新；refresh 也失败则回登录页，并把当前草稿槽位留在本地，登录后可继续。
- 列表页进入时先读缓存再请求，接口失败保留上次数据并提示，避免白屏。
- 录音权限被拒绝时，语音按钮变为不可用，并提示去系统设置开启；文字预约不受影响。

### 5.4 管理后台

工程目录 `apps/web-admin`，Vue 3 + Element Plus + Pinia + Vue Router。只给行政和系统管理员使用，员工不打开这个站点。

| 菜单 | 功能 |
| --- | --- |
| 工作台 | 今日场次、进行中、待审批、今日爽约 |
| 预约日历 | 纵轴会议室、横轴 08:00–21:00，按天切换。颜色区分已确认、待审批、封停 |
| 预约管理 | 搜索、代取消、标记异常 |
| 审批 | 特殊会议室通过 / 驳回，驳回必填原因 |
| 会议室 | 增删改、容量、楼栋楼层、设备、是否专属部门、是否需审批、照片 |
| 封停 | 维修、保洁、内部占用，填时间段和原因 |
| 组织 | 部门树、员工、角色 |
| 知识库 | FAQ 条目（怎么订、取消规则、房间位置），供 Knowledge Agent 检索 |
| 通知记录 | 每条预约的发送渠道、状态、失败原因 |
| 报表 | 房间利用率、热门时段、爽约率、AI 完成率 |
| 对话抽检 | 跳到 Langfuse 中对应 trace，供调 prompt |

日历页是后台的核心页面。它读 `GET /api/v1/admin/calendar?date=2026-10-28`，一次返回当天全部房间的占用块，前端用 CSS 网格渲染，不引入重型日历库。

---

## 6. 后端方案

### 6.1 服务划分

四个进程，开发时由 Docker Compose 拉起。彼此通过 HTTP 调用，不共享代码里的全局变量。

| 服务 | 端口（开发） | 职责 |
| --- | --- | --- |
| `server-api` | 8000 | 账号、房间、预约、审批、签到、候补、报表。唯一写预约表的入口 |
| `agent-service` | 8100 | 多 Agent、提示词、工具。工具通过 HTTP 调 server-api |
| `scheduling-core` | 作为 server-api 内的模块发布 | 可用时段与推荐打分。先做成库，不单独起进程，避免实训期过度拆分 |
| `notification-worker` | Celery | 发 App 推送 / 邮件 / 企业微信，执行定时释放与提醒 |

`scheduling-core` 以 Python 包形式被 `server-api` 和 Agent 工具共同调用，算法只有一份。

### 6.2 server-api 内部分层

```text
apps/server-api/
├── main.py
├── api/v1/              # 路由，只做参数校验与鉴权
├── domain/              # 状态机、业务规则常量
├── services/            # 用例：创建预约、改期、签到、审批
├── repositories/        # SQLAlchemy 查询
├── models/              # 表
└── schemas/             # Pydantic 入出参
```

路由层禁止出现“查完再改状态”这类逻辑。状态变更全部进 `services`，并写 `status_log`。

### 6.3 认证与权限

- 员工登录签发 JWT。Access 2 小时，Refresh 7 天。
- 请求头：`Authorization: Bearer <token>`，`X-Tenant-Id`（种子环境固定为 1）。
- 角色：`employee`、`dept_assistant`、`facility_admin`、`super_admin`。
- 员工只能查看、取消、改期**自己发起**的预约。部门助理额外可以操作本部门预约。行政可以操作全部。
- 管理接口前缀 `/api/v1/admin/*`，非行政角色返回 403。

### 6.4 员工侧接口

时间一律 RFC 3339，带 `+08:00`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/auth/login` | 工号密码登录 |
| POST | `/api/v1/auth/refresh` | 刷新令牌 |
| GET | `/api/v1/me` | 当前用户、部门、角色 |
| POST | `/api/v1/chat/ws` | WebSocket 对话（App） |
| POST | `/api/v1/chat/completions` | SSE 对话（H5） |
| POST | `/api/v1/speech/transcribe` | 上传录音，返回文本 |
| GET | `/api/v1/rooms` | 房间列表，支持容量、设备、楼栋筛选 |
| GET | `/api/v1/rooms/{id}` | 房间详情 |
| GET | `/api/v1/availability` | 可订时段，目标 < 500ms |
| POST | `/api/v1/bookings` | 创建预约，要求 `Idempotency-Key` |
| GET | `/api/v1/bookings` | 我的预约 |
| GET | `/api/v1/bookings/{id}` | 详情 |
| POST | `/api/v1/bookings/{id}/cancel` | 取消 |
| PATCH | `/api/v1/bookings/{id}/reschedule` | 改期 |
| POST | `/api/v1/bookings/{id}/check-in` | 签到 |
| POST | `/api/v1/waitlist` | 加入候补 |
| GET | `/api/v1/notifications` | 消息列表 |
| POST | `/api/v1/notifications/{id}/read` | 标已读 |

创建预约请求体：

```json
{
  "room_id": "room_a301",
  "start_at": "2026-10-28T15:00:00+08:00",
  "end_at": "2026-10-28T16:00:00+08:00",
  "title": "需求评审",
  "attendee_ids": ["emp_02", "emp_03"],
  "source": "ai",
  "session_id": "sess_7f3a9c"
}
```

`source` 取 `ai`、`form`、`admin`，用于统计 AI 自助解决率。

可用时段响应与 README 保持同一形状，并换成房间字段：

```json
{
  "slots": [
    {
      "room_id": "room_a301",
      "room_name": "A301",
      "building": "A栋",
      "floor": 3,
      "capacity": 10,
      "equipments": ["projector", "whiteboard"],
      "start_at": "2026-10-28T15:00:00+08:00",
      "end_at": "2026-10-28T16:00:00+08:00",
      "score": 0.91,
      "reason": "容量最接近 8 人，有投影，且你上个月订过这间"
    }
  ],
  "computed_in_ms": 86
}
```

冲突时 HTTP 409，体为：

```json
{
  "code": "ROOM_OVERLAP",
  "message": "A301 在该时段已被占用",
  "alternatives": []
}
```

`alternatives` 直接复用可用时段结构，App 用它渲染冲突卡。

### 6.5 管理接口（节选）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/admin/calendar` | 某日全部房间占用块 |
| CRUD | `/api/v1/admin/rooms` | 会议室档案 |
| POST | `/api/v1/admin/rooms/{id}/blocks` | 封停 |
| POST | `/api/v1/admin/bookings/{id}/approve` | 审批通过 |
| POST | `/api/v1/admin/bookings/{id}/reject` | 驳回 |
| GET | `/api/v1/admin/reports/utilization` | 利用率 |
| GET | `/api/v1/admin/reports/no-show` | 爽约 |
| GET | `/api/v1/admin/reports/ai` | 对话完成率、平均轮次 |
| CRUD | `/api/v1/admin/knowledge` | FAQ |

### 6.6 幂等与并发

- `bookings` 表对 `idempotency_key` 做唯一约束。同一把钥匙的第二次请求直接返回第一次的结果。
- 插入预约使用数据库事务。排他约束失败捕获 SQLSTATE `23P01`，转成 409，并同步再查一次替补时段。
- 签到接口同样幂等：重复签到返回已签到，不报错。

---

## 7. 多 Agent 设计（会议室领域）

编排方式采用 README 4.2 节的 **Subagents-as-Tools**：只有顶层 Supervisor 持有 Checkpointer，Booking / Knowledge / Analytics 作为工具被调用。不使用已归档的 `langgraph-supervisor`。

### 7.1 四个 Agent

| Agent | 会议室场景下做什么 | 触发 | 工具 |
| --- | --- | --- | --- |
| Router | 意图分类、是否缺信息、是否该转人工 | 每一句用户输入 | 无。只输出结构化 JSON |
| Booking | 订、改、取消、查询、候补的槽位补齐与工具调用 | `book_room` `reschedule` `cancel` `query_booking` `waitlist` | 见 7.3 |
| Knowledge | 回答位置、规则、设备说明 | `faq` `policy` | `knowledge_search` |
| Analytics | 给推荐加“你常订下午 / 常订 A 栋”的理由；给行政看爽约风险 | 推荐时同步调用；报表可离线 | `user_profile_get` |

意图集合固定为：

`book_room`、`reschedule`、`cancel`、`query_booking`、`query_room`、`faq`、`waitlist`、`complaint`、`other`

`other` 和置信度 < 0.65 时不调用工具，先澄清。出现投诉、辱骂、要求越过权限订别人的专属房间时，Router 走转人工：给行政后台生成一条待处理摘要，App 提示“已转给行政”。

### 7.2 槽位

完成一次预订，下面四项缺一不可：

| 槽位 | 必填 | 例子 | 抽取后的规范化 |
| --- | --- | --- | --- |
| 日期 + 开始时间 | 是 | “明天下午”“下周一 10 点” | `start_at`（时区 +08:00）。只说“下午”则先按 14:00 询问确认 |
| 时长 | 是 | “一小时”“开到 4 点” | `duration_min`，取 30 的倍数 |
| 人数 | 是 | “我们 8 个人” | `headcount`。不说则问，禁止默认成 1 |
| 会议室或设备约束 | 二选一 | “A301”或“要投影” | `room_id` 或 `equipments[]` |

选填：主题、参会人、楼栋、周期（“每周三”）。周期会议放在第 9～10 周；前期用户说到“每周”时，回复“本期先帮你订最近一次，周期会下周开放”，并只创建一场，避免半成品规则进库。

人员姓名若匹配到多名员工，必须追问，不取第一个。房间名称模糊匹配（“三楼小会议室”）命中多间时同样追问。

时间解析两步走：模型先给出结构化时间，服务端再用时间解析库校验“明天、下周五、下午”是否落在开放时间内。模型算错的时间以校验结果为准，并回问用户。

### 7.3 工具

工具描述里写明**什么时候不许调用**，沿用 README 的写法。

| 工具 | 作用 | 不许用于 |
| --- | --- | --- |
| `search_rooms` | 按人数、设备、楼栋、时间范围返回 Top 3 | 用户已经给出预约单号时 |
| `create_booking` | 创建预约 | 槽位未齐、用户未明确确认时 |
| `reschedule_booking` | 改期 | 没有 `booking_id` 时 |
| `cancel_booking` | 取消 | 没有 `booking_id` 时 |
| `get_booking` / `list_my_bookings` | 查询 | 创建新预约 |
| `join_waitlist` | 候补 | 该时段仍有空房时（应先推荐空房） |
| `knowledge_search` | FAQ 与房间位置 | 创建、取消类写操作 |

`create_booking` 增加服务端闸门：工具参数里必须有 `user_confirmed=true`。这个值只在用户点击「就这间」或明确回复确认后由对话状态机写入，模型自己填 true 会被忽略。这是防止模型幻觉订房的具体措施。

快速通道：问题被分成 `faq`，且向量相似度 > 0.90 时，Router 直接返回知识库答案，不再进入 Knowledge Agent，用来压首字延迟和 token。

### 7.4 评测集（验收用）

放在 `evals/`，每条包含用户原话、标准意图、标准槽位。起步各 200 条，合计不少于 README 要求的 500 条规模时可分批补齐。覆盖说法要像真实办公室口语，而不是书面语：

| 原话 | 意图 | 槽位要点 |
| --- | --- | --- |
| 明天下午 8 个人要投影，订一小时 | book_room | 明天 14:00 待确认、8、投影、60 |
| A301 后天上午 10 点到 11 点例会 | book_room | room=A301、后天 10:00、60 |
| 把我下午那场改到 4 点 | reschedule | 需先 list 今天的预约再确认是哪一场 |
| 取消周五的会 | cancel | 多场时必须追问 |
| 三楼有没有能开视频的房间 | query_room | 楼层=3、设备=video |
| 董事会议室怎么申请 | faq | 走知识库 |
| 这个点满了就帮我排队 | waitlist | 沿用上一轮的房间和时间 |

每周用 Langfuse Dataset 跑一次，输出意图混淆矩阵和槽位 F1。低于指标就改提示词或补样本，不靠演示时挑句子。

---

## 8. 数据模型

在 README 6.1 的租户、会话、通知、候补之上，把资源明确成会议室。

```mermaid
erDiagram
    TENANT ||--o{ DEPARTMENT : 拥有
    DEPARTMENT ||--o{ EMPLOYEE : 包含
    TENANT ||--o{ MEETING_ROOM : 拥有
    MEETING_ROOM ||--o{ ROOM_EQUIPMENT : 设备
    MEETING_ROOM ||--o{ ROOM_BLOCK : 封停
    EMPLOYEE ||--o{ BOOKING : 发起
    MEETING_ROOM ||--o{ BOOKING : 被占用
    BOOKING ||--o{ BOOKING_ATTENDEE : 参会人
    BOOKING ||--o{ STATUS_LOG : 审计
    BOOKING ||--o{ NOTIFICATION_TASK : 通知
    MEETING_ROOM ||--o{ WAITLIST : 候补
    EMPLOYEE ||--o{ CONVERSATION : 会话
    CONVERSATION ||--o{ MESSAGE : 消息
```

核心表：

| 表 | 关键字段 | 说明 |
| --- | --- | --- |
| `tenant` | id, name, timezone | 固定 Asia/Shanghai |
| `department` | id, name, parent_id | 部门树 |
| `employee` | id, dept_id, name, staff_no, phone, email, role, prefer_json | 偏好：常用时段、常用房间，给推荐用 |
| `meeting_room` | id, name, building, floor, capacity, dept_id 可空, need_approval, open_rule, photo_url, active | `dept_id` 非空表示部门专属 |
| `room_equipment` | room_id, code | `projector` `whiteboard` `video` `tv` `phone` |
| `room_block` | room_id, time_range, reason | 维修封停 |
| `booking` | id, room_id, organizer_id, title, time_range, status, source, idempotency_key, session_id | **time_range 用 tstzrange** |
| `booking_attendee` | booking_id, employee_id | 参会人 |
| `status_log` | booking_id, from_status, to_status, operator_id, reason | 每次状态变化一行 |
| `waitlist` | room_id, employee_id, expect_range, priority, status | waiting / notified / expired / promoted |
| `notification_task` | booking_id, channel, template, scheduled_at, status, receipt | 到达率统计来源 |
| `knowledge_doc` | title, content, embedding vector | pgvector |
| `conversation` / `message` | session_id, role, content, intent, tool_calls | 复盘与评测 |

排他约束（正确性的最后一道）：

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE booking
ADD CONSTRAINT booking_no_overlap
EXCLUDE USING gist (
    room_id    WITH =,
    time_range WITH &&
) WHERE (status IN ('pending', 'confirmed'));
```

封停写入 `room_block` 后，应用层查询把这段扣掉；如果已有 `confirmed` 预约与新封停重叠，后台保存封停时直接拒绝，并列出受影响的预约让行政先改期。不在数据库里对封停和预约做跨表排他（PostgreSQL 排他约束不跨表），这条放在 `services` 的一个事务里检查。

可用时段计算：

```text
可订时段 =
    房间开放时间（工作日 08:00–21:00，按 30 分钟切片）
  − 封停 room_block
  − 已有 pending / confirmed 预约
  − 每场预约结束后的 10 分钟缓冲
  − 不满足最小提前 30 分钟的切片
  − 容量 < 人数的房间
  − 设备不包含用户要求的房间
  − 非本部门的专属房间
```

查询限制在未来 14 天。结果按 `tenant + 日期 + 人数档 + 设备集合` 缓存到 Redis，TTL 60 秒；预约创建、取消、改期、封停时删除相关日期的键。目标缓存命中率 ≥ 90%，单次计算 < 500ms。

### 推荐打分（返回 Top 3）

对每个已经可行的（房间, 时段）打分，权重写在配置里：

| 因子 | 权重 | 计算 |
| --- | --- | --- |
| 容量贴合 | 0.35 | 容量刚好 ≥ 人数得分高；大房间订给 2 个人得分低 |
| 设备贴合 | 0.25 | 满足要求得满分；多余设备不扣分 |
| 个人偏好 | 0.20 | 历史订过该房间或该时段 |
| 同楼优先 | 0.10 | 与员工所属楼栋一致 |
| 利用率均衡 | 0.10 | 近 7 天较空闲的房间略加分，避免只挤一间 |

理由字段用模板生成，不交给模型自由发挥，例如“容量最接近 8 人，有投影，且你上个月订过这间”。模型只负责把卡片串成一句口语。

当行政要把多场培训一次性排进有限的大房间时，再用 OR-Tools CP-SAT（`NewIntervalVar` + `AddNoOverlap`），并设置 `max_time_in_seconds=0.4`。这场求解走异步任务，不挡在员工对话的 500ms 路径上。员工单次订房只用上面的打分。

---

## 9. 通知与爽约

办公室场景把 README 的“短信 / 微信 / 邮件”落成员工真正看得到的三个通道：

| 优先级 | 通道 | 实现 |
| --- | --- | --- |
| 主 | App 推送 | uni-push（个推）。进程在后台时也能收到会前提醒 |
| 备 | 邮件 | SMTP。推送失败改走邮件 |
| 兜底 | 企业微信应用消息 | 企业微信机器人或应用消息 API。前两路都失败再用 |

短信做成 `notification-sdk` 里的一个适配器，默认关闭。学校若要求与任务书字面一致，打开适配器即可，业务侧不用改。

每条预约固定三条任务：

| 时机 | 模板 |
| --- | --- |
| 创建成功当时 | “已订到 A301，10 月 28 日 15:00–16:00” |
| 开始前 24 小时 | “明天 15:00 A301，记得准时” |
| 开始前 30 分钟 | “30 分钟后开始，打开 App 可签到” |

发送失败重试 3 次，间隔 1 分钟、5 分钟、15 分钟，仍失败进入死信并在后台标红。到达率 = 回执成功数 / 应发数，目标 ≥ 95%。

爽约治理：

- 开始后 15 分钟未签到，Celery 每分钟扫描一次，把状态改为 `no_show`，释放房间，通知候补队首。
- 员工近 30 天爽约 ≥ 2 次，或临期取消 ≥ 3 次，Analytics 给出风险分。风险高的人订特殊会议室时，后台提示行政“建议电话确认”。本期不自动禁订，避免误伤。
- 看板对比“开启提醒之前的种子历史数据”和“上线后的爽约率”，用来回应任务书 10%～20% 的降幅要求。演示环境用脚本生成一批无提醒的历史爽约记录，作为对照基线。

---

## 10. 指标怎么落地

| 指标 | 目标 | 本方案中的具体做法 |
| --- | --- | --- |
| 意图识别 | ≥ 90% | 意图封闭集合 + 轻量模型 + 置信度 < 0.65 澄清 + 每周评测集 |
| 槽位提取 | ≥ 85% | 时间二次校验、房间/人名歧义必问、缺槽不调用创建 |
| AI 自助解决率 | ≥ 75% | FAQ 覆盖订房规则；失败进表单仍算业务完成，但**不计入** AI 自助。自助只统计 `source=ai` 且未转人工的成功预约 |
| 多轮完成率 | ≥ 88% | 必填槽位最多追问 3 轮 |
| API 平均响应 | < 1s | 房间列表、预约列表走 Redis；分页；避免在列表接口里算推荐 |
| 首字延迟 | < 1.5s | Router 用小模型；WebSocket 先推 `intent` 再跑工具；模型进程保持常驻 |
| 冲突检测 | < 500ms | 14 天窗口、Redis 时段缓存、GIST 索引 |
| 单次预约 | ≤ 1 分钟 | 对话默认路径 2～4 轮；快捷语减少打字 |
| 通知到达率 | ≥ 95% | 三通道 + 重试 + 回执表 |
| 爽约下降 | 10%～20% | 24h 与 30min 提醒 + 未签到释放 |
| 可用性 | ≥ 99.5% | Compose 内 API 与 worker 各两副本、健康检查、PostgreSQL 每日备份。生产级 K8s 作为文档中的扩容方案 |
| 并发会话 | ≥ 500 | 网关无状态；会话在 Redis / PostgreSQL。用 Locust 对对话连接和 `GET /availability` 压测 |
| Redis 命中率 | ≥ 90% | 房间目录、时段位图、FAQ 热点 |
| 数据库延迟 | < 5ms | 本机或服务器使用 SSD；预约查询走部分索引 `(room_id, time_range) WHERE status IN ('pending','confirmed')` |

压测和评测报告放进答辩材料，不只展示界面。

---

## 11. 目录结构

在 README 第九章的 Monorepo 上，把用户端目录从 `mini-program` 改为 `mobile-app`，并增加会议室领域命名。其余服务名保持不变，方便和总体方案对照。

```text
aibook/
├── apps/
│   ├── server-api/            # FastAPI：账号、房间、预约、审批、报表
│   ├── agent-service/         # LangGraph：router / booking / knowledge / analytics
│   ├── notification-worker/   # Celery：提醒、释放、候补通知
│   ├── mobile-app/            # uni-app：Android App + H5
│   └── web-admin/             # Vue3 管理后台
├── packages/
│   ├── scheduling-core/       # 可用时段、打分、CP-SAT
│   ├── llm-gateway/           # 云端 / vLLM 切换、超时、重试
│   ├── notification-sdk/      # App 推送、邮件、企业微信、短信适配器
│   └── shared-schema/         # OpenAPI 生成的 TS 类型，App 与后台共用
├── evals/
│   ├── intent_dataset.jsonl
│   ├── slot_dataset.jsonl
│   └── run_evals.py
├── deploy/
│   ├── docker-compose.yml
│   └── grafana/
├── docs/
│   └── 会议室预约APP项目方案.md
└── README.md
```

前端类型从 `server-api` 的 OpenAPI 生成到 `shared-schema`，App 和后台不要各写一套预约字段。

---

## 12. 十二周计划

按 README 第十二章的五个里程碑，内容换成会议室。每周五用演示脚本回归一次，不把联调堆到最后一周。

| 阶段 | 周次 | 交付 | 完成的标志 |
| --- | --- | --- | --- |
| M1 能订上 | W1–W2 | 表结构与排他约束、种子数据（3 栋楼、12 间房、4 个部门、30 名员工）、登录、可用时段 API、后台房间管理和日历、App 列表与表单预约 | 两人同时订同一时段只有一人成功；`/availability` P95 < 500ms |
| M2 能对话 | W3–W5 | Router + Booking、6 个工具、WebSocket 流式、推荐卡 / 成功卡 / 冲突卡、意图与槽位评测集 | App 上说完“明天下午 8 人要投影”能订成功；意图准确率在评测集 ≥ 90%；首字 < 1.5s |
| M3 App 完整 | W6–W8 | 改期取消、签到、我的预约、语音转写、Knowledge FAQ、H5 同步可用、APK 可安装 | 新手机安装 APK 后独立完成一次订房；断网提示清楚；杀进程重进对话还在 |
| M4 提醒与运营 | W9–W10 | 三通道通知、24h/30min 任务、未签到释放、候补、审批流、利用率与爽约看板 | 创建后能收到确认；改系统时间或把任务间隔调短后能演示提醒；候补在释放后收到通知 |
| M5 验收 | W11–W12 | 评测报告、Locust 压测、缺陷修复、部署文档、答辩脚本 | 指标表有实测数字；Compose 一键拉起；APK + 后台可现场演示 |

### 建议分工（4～6 人）

| 工作包 | 内容 | 人数 |
| --- | --- | --- |
| App | 页面、WebSocket、卡片、打包 APK | 1～2 |
| 管理后台 | 日历、档案、审批、看板 | 1 |
| 业务后端 | 表、状态机、预约 API、冲突 | 1 |
| Agent | 提示词、工具、评测集、Langfuse | 1 |
| 通知与部署 | Celery、推送邮件、Compose、压测 | 1 人兼，或由后端在 M4 接手 |

两人一组时：一人负责 App + 后台界面，一人负责 API + Agent，通知从 M4 再分。接口在 W1 用 OpenAPI 冻结一版，避免界面和 Agent 各写各的字段。

---

## 13. 种子数据与答辩脚本

种子公司：「星航科技」，时区上海。

| 楼 | 房间 | 容量 | 特点 |
| --- | --- | --- | --- |
| A 栋 3F | A301、A302、A305 | 8、10、20 | A305 有视频会议，需审批 |
| B 栋 2F | B201–B204 | 4～6 | 小会，有白板 |
| C 栋 5F | C501、C502 | 30、12 | C501 培训室，会后缓冲 15 分钟 |
| 各部门 | 各 1 间专属 | 6 | 仅本部门可见 |

预置当天已有 6 场预约，用来演示冲突和日历。预置 15 条 FAQ：开放时间、取消规则、签到、董事会议室申请、投影怎么开。

现场按这个顺序点，控制在 8 分钟：

1. App 登录员工“李想”。
2. 对助手说：“帮我约明天下午，8 个人，要投影，一小时。”
3. 展示抽出的槽位芯片和三张推荐卡，点 A301。
4. 确认页补上主题“需求评审”，提交，弹出成功卡，消息页出现确认。
5. 换一个账号立刻订同一时段的 A301，展示冲突卡和替补。
6. 后台日历上能看到刚才那条，来源标记为 AI。
7. 打开 A305 的预订，展示待审批；行政点通过，员工消息里出现结果。
8. 把一条已开始的预约不做签到，手动触发释放任务，候补账号收到通知。
9. 最后一页放指标：评测集准确率、一次 `computed_in_ms`、通知回执。

第 5 步和第 8 步是评审最容易追问的地方，必须在真机上走过，不能只放截图。

---

## 14. 风险与对策

| 风险 | 对策 |
| --- | --- |
| 模型不调用工具，或口头说订好了但库里没有 | 工具描述写明禁用场景；创建必须 `user_confirmed=true` 且由按钮写入；成功与否只看接口返回的成功卡 |
| 并发双订 | 排他约束 + 409 替补卡。M1 就用两个客户端对打这条用例 |
| App 收不到流式输出 | 员工端只用 WebSocket；H5 才用 SSE。事件名共用一套解析器 |
| 无 GPU，本地大模型起不来 | 默认云端兼容接口。语音识别作为增强项，没有它不影响文字订房 |
| 推送在模拟器上收不到 | 演示机用真机 APK；同时消息中心永远有一份站内记录，推送失败仍能在 App 里看到 |
| 对话超过 3 轮还订不成 | 自动进表单，槽位预填。表单提交与对话提交是同一个 `POST /bookings` |
| 范围膨胀去做电话和日历同步 | 本期清单以外的需求记在 issues，不进当前迭代 |
| 评测集太书面，现场口语翻车 | 样本用口语写；每周把失败对话追加进评测集 |

---

## 15. 环境与本地启动

开发机安装 Docker Desktop、Node.js 20、Python 3.12、HBuilderX。

```bash
cp .env.example .env
# 至少填写 POSTGRES_PASSWORD、SECRET_KEY、LLM_BASE_URL、LLM_API_KEY、LLM_MODEL

docker compose -f deploy/docker-compose.yml up -d postgres redis
docker compose exec server-api alembic upgrade head
docker compose exec server-api python -m scripts.seed_demo_data
docker compose up -d server-api agent-service notification-worker web-admin
```

然后：

- 管理后台：http://localhost:8080
- API 文档：http://localhost:8000/docs
- H5：`apps/mobile-app` 下 `pnpm dev:h5`，浏览器走 SSE
- Android：HBuilderX 打开 `apps/mobile-app`，运行到手机。手机和电脑在同一局域网时，把 API 基地址配成电脑的局域网 IP，不要写 localhost

`.env` 中与本方案相关的最少变量：

| 变量 | 示例 |
| --- | --- |
| `DATABASE_URL` | `postgresql://aibook:xxx@postgres:5432/aibook` |
| `REDIS_URL` | `redis://redis:6379/0` |
| `SECRET_KEY` | 随机 32 字节 |
| `LLM_PROVIDER` | `cloud_api` |
| `LLM_BASE_URL` | 厂商提供的 OpenAI 兼容地址 |
| `LLM_MODEL` | 主模型名 |
| `LLM_LIGHT_MODEL` | 路由模型名 |
| `TZ` | `Asia/Shanghai` |
| `NOTIFY_EMAIL_*` | SMTP |
| `NOTIFY_UNIPUSH_*` | 个推 AppId / Key |
| `NOTIFY_WECOM_*` | 企业微信 |

---

## 16. 验收清单

答辩前逐条打勾：

- [ ] 真机 APK 可安装，登录后四个 Tab 可用
- [ ] 口语完成订房，全程不超过 1 分钟
- [ ] 同一时段并发只有一条成功，失败者看到替补
- [ ] 特殊会议室审批前不显示为已确认
- [ ] 部门专属房间对其他部门不可见
- [ ] 取消、改期、签到状态在 App 和后台日历一致
- [ ] 未签到 15 分钟后释放，候补收到通知
- [ ] 对话失败能进入预填好的表单并订成功
- [ ] 杀进程后重新进入，未完成的对话还在
- [ ] 评测集意图 ≥ 90%，槽位 F1 ≥ 85%
- [ ] 可用时段接口有 `computed_in_ms`，P95 < 500ms
- [ ] 流式首事件 < 1.5s（Langfuse TTFT）
- [ ] 通知回执可统计，演示环境到达率 ≥ 95%
- [ ] `docker compose up` 后后台、API、工人进程全部健康

---

<div align="center">

办公室会议室 · 说一句话就订到房间

</div>
