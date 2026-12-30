# AI 预约管理平台 · AIBook

> 面向多行业、全渠道的新一代智能预约系统：以大语言模型为核心大脑，用自然语言对话替代传统表单，融合多 Agent 协作、智能调度算法与自动化触达，让预约"像聊天一样简单"。

**AIBook** = **AI** + **Book**（预约）

- 仓库地址：https://gitee.com/nuaacc/aibook
- 项目类型：2026 级工程师实训项目（电类）
- 文档版本：v1.0　　最后更新：2026-10-13
- 许可证：[MIT](LICENSE)

---

## 目录

- [一、项目概述](#一项目概述)
- [二、核心技术指标](#二核心技术指标)
- [三、总体架构](#三总体架构)
- [四、多 Agent 设计](#四多-agent-设计)
- [五、技术选型](#五技术选型)
- [六、数据模型](#六数据模型)
- [七、接口设计](#七接口设计)
- [八、性能指标达成方案](#八性能指标达成方案)
- [九、目录结构](#九目录结构)
- [十、快速开始](#十快速开始)
- [十一、开源参考项目清单](#十一开源参考项目清单)
- [十二、开发计划与里程碑](#十二开发计划与里程碑)
- [十三、风险与对策](#十三风险与对策)
- [十四、附录](#十四附录)
- [十五、许可证](#十五许可证)

---

## 一、项目概述

### 1.1 项目背景

传统预约管理普遍存在四大痛点：

| 痛点 | 具体表现 |
| --- | --- |
| 操作流程繁琐 | 表单字段冗长，用户需逐项填写，移动端转化率低 |
| 沟通成本高 | 大量电话 / 到店咨询，人工应答占用大量人力 |
| 资源冲突频发 | 手动排期易出现时间 / 设备 / 人员的多重占用 |
| 爽约率居高不下 | 缺乏临近提醒，用户遗忘导致资源空转 |

无论是医疗挂号、企业会议室预订，还是家政服务、教育培训排课，管理方都需投入大量人力接听电话、手动排期和通知确认，效率低下且易出错。

### 1.2 项目定位

AI 预约管理平台是一套**面向多行业、全渠道**的智能预约系统，核心能力如下：

- **自然语言智能交互** —— 用户可用文字或语音以日常口语表达需求，如 *"帮我约明天下午 3 点的理疗，找李老师"*，系统自动识别意图、槽位并完成操作。
- **多 Agent 协作架构** —— 任务路由 Agent、预约办理 Agent、知识咨询 Agent、用户行为分析 Agent 分工协同，复杂任务自动分发。
- **智能资源调度** —— 自动检测时间 / 设备 / 人员冲突，基于历史数据与实时可用性推荐最优方案，支持预约、改期、取消、候补排队全流程。
- **全渠道覆盖** —— 统一接入 Web 管理后台、微信小程序 / H5、手机 App 及电话语音（AI 语音接待）。
- **自动化触达** —— 预约即时确认、临近智能提醒（24~48 小时）、变更通知全自动推送，显著降低爽约率。
- **数据驱动运营** —— 预约趋势、资源利用率、爽约分析等可视化报表辅助管理者决策。

### 1.3 适用场景

医疗健康（门诊挂号 / 理疗）、企业内部（会议室 / 车辆 / 工位预订）、生活服务（家政 / 美容 / 维修上门）、教育培训（课程试听 / 排课）、政府办事（窗口 / 公证预约）等。

---

## 二、核心技术指标

以下指标直接来源于项目任务书，并作为系统验收的最低要求：

### 2.1 AI 智能交互

| 指标项 | 目标值 | 说明 |
| --- | --- | --- |
| 意图识别准确率 | **≥ 90%** | 覆盖预约、查询、改期、取消四类核心意图 |
| 关键信息提取准确率 | **≥ 85%** | 时间 / 项目 / 人员三要素；允许多轮对话纠正补全 |
| AI 客服自助解决率 | **≥ 75%** | 常规问答与标准化预约无需人工介入 |
| 多轮对话任务最终完成率 | **≥ 88%** | 3~5 轮对话内成功完成预约或查询 |

### 2.2 系统响应性能

| 指标项 | 目标值 | 说明 |
| --- | --- | --- |
| 页面及 API 平均响应时间 | **< 1 秒** | 基础操作流畅无卡顿 |
| AI 对话首字生成延迟（流式） | **< 1.5 秒** | 用户感知即刻回复 |
| 智能排班 / 冲突检测计算耗时 | **< 500 毫秒** | 复杂资源匹配后台快速完成 |

### 2.3 业务效率提升

| 指标项 | 目标值 | 说明 |
| --- | --- | --- |
| 单次预约用户端平均耗时 | **≤ 1 分钟** | 相较传统表单（2~3 分钟）显著提升 |
| 多渠道自动通知到达率 | **≥ 95%** | 短信 / 微信 / 邮件，关键消息不漏发 |
| 爽约率降低幅度 | **10%~20%** | 对比无自动提醒阶段的历史数据 |

### 2.4 系统可用性与容量

| 指标项 | 目标值 | 说明 |
| --- | --- | --- |
| 系统整体可用性（SLA） | **≥ 99.5%** | 折算年不可用时间约 1.8 天（维护窗口除外） |
| 同时在线对话会话数（起步） | **≥ 500** | 支持 Kubernetes 水平扩容线性提升 |
| Redis 缓存命中率 | **≥ 90%** | 大幅降低数据库读写压力 |
| 数据库主库读写延迟 | **< 5 毫秒** | 基础数据访问稳定高效 |

---

## 三、总体架构

### 3.1 分层架构

```mermaid
flowchart TB
    subgraph CH["① 接入层 Channel"]
        A1["Web 管理后台<br/>Vue3 + Element Plus"]
        A2["微信小程序 / H5<br/>uni-app + TDesign Chat"]
        A3["手机 App"]
        A4["电话语音 SIP<br/>FreeSWITCH"]
    end

    subgraph GW["② 会话网关 Gateway"]
        B1["WebSocket / SSE 流式网关<br/>无状态 · 可水平扩容"]
        B2["鉴权 · 限流 · 会话上下文"]
    end

    subgraph AG["③ AI 编排层 Agent Orchestration"]
        C0{{"Router Agent<br/>意图分类 + 语种/情绪识别"}}
        C1["Booking Agent<br/>预约办理"]
        C2["Knowledge Agent<br/>RAG 知识咨询"]
        C3["Analytics Agent<br/>用户行为分析"]
        C4["Human Handoff<br/>转人工"]
    end

    subgraph TL["④ 工具层 Tool Layer · MCP"]
        D1["search_availability"]
        D2["create / reschedule / cancel"]
        D3["waitlist_join"]
        D4["send_notification"]
    end

    subgraph SC["⑤ 业务内核 Scheduling Core"]
        E1["可用性计算 · 冲突检测"]
        E2["推荐排序 · 配额 · 候补队列"]
        E3["CP-SAT 排班优化 (OR-Tools)"]
    end

    subgraph DL["⑥ 数据层 Data Layer"]
        F1[("PostgreSQL 16<br/>pgvector + GIST")]
        F2[("Redis 7<br/>缓存 / 会话 / 队列")]
        F3[("对象存储<br/>语音 / 图片")]
    end

    subgraph NT["⑦ 触达层 Notification"]
        G1["短信 / 微信模板消息 / 邮件"]
        G2["Celery Beat 定时提醒 24~48h"]
    end

    subgraph OB["⑧ 可观测 Observability"]
        H1["Langfuse 链路追踪 + 评测"]
        H2["Prometheus + Grafana"]
    end

    CH --> GW --> AG --> TL --> SC --> DL
    SC --> NT
    AG -.trace.-> OB
    SC -.metrics.-> OB
```

**设计要点：**

1. **接入与业务解耦** —— 所有渠道统一汇入会话网关，业务逻辑零重复实现。
2. **编排层无状态** —— 会话状态托管于 Redis / PostgreSQL Checkpointer，任意 Pod 可接管任意会话，这是支撑 500 并发的前提。
3. **工具层即能力边界** —— Agent 只能通过 Tool 操作数据，禁止直接写库；便于权限控制、审计与单测。
4. **冲突检测下沉到数据库** —— 见 [6.3 节](#63-冲突检测的双重保障)。

### 3.2 一次预约的完整链路

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户(小程序)
    participant G as 会话网关
    participant R as Router Agent
    participant B as Booking Agent
    participant S as Scheduling Core
    participant DB as PostgreSQL
    participant N as 触达服务

    U->>G: "帮我约明天下午3点的理疗，找李老师"
    G->>R: 会话上下文 + 当前输入
    R-->>G: intent=book_appointment (流式输出首字 <1.5s)
    G->>B: 路由到 Booking Agent
    B->>B: 槽位抽取 {时间, 项目, 人员}
    alt 槽位缺失
        B-->>U: 多轮澄清 "理疗您想约 60 分钟还是 90 分钟？"
        U->>B: 补充回答
    end
    B->>S: search_availability(item, staff, dateRange)
    S->>DB: 计算可用时段 (GIST + 缓存)
    DB-->>S: 可用槽位列表
    S-->>B: Top-N 推荐 (含解释)
    B-->>U: "明天14:00/15:00/16:30可选，推荐15:00"
    U->>B: "就15:00吧"
    B->>S: create_appointment
    S->>DB: 事务写入 + 排他冲突校验
    DB-->>S: OK / 冲突则回滚
    S-->>B: 预约凭证
    B-->>U: "已预约成功 ✅"
    B->>N: 触发确认通知 + 24h 前提醒任务
```

---

## 四、多 Agent 设计

### 4.1 Agent 职责矩阵

| Agent | 职责 | 触发意图 | 可用工具 | 模型档位 |
| --- | --- | --- | --- | --- |
| **Router Agent** | 意图分类、实体粗筛、敏感内容拦截、是否转人工判定 | 全部 | 无（纯分类 + 结构化输出） | 轻量模型（低延迟） |
| **Booking Agent** | 预约 / 改期 / 取消 / 候补，全流程槽位管理 | `book` `reschedule` `cancel` `query_booking` | search_availability, create_appointment, reschedule_appointment, cancel_appointment, join_waitlist | 主模型（强工具调用） |
| **Knowledge Agent** | 项目介绍、价格、注意事项、政策问答（RAG） | `faq` `policy` `price` | knowledge_search(pgvector) | 主模型 |
| **Analytics Agent** | 用户偏好分析、复购/到店预测、爽约风险评分 | 后台离线 + 实时推荐增强 | user_profile_get, no_show_score | 轻量模型 |
| **Human Handoff** | 情绪升级、超范围诉求转人工并生成工单摘要 | `complaint` `escalate` | create_ticket | — |

> 任务书要求的"任务分类 / 预约办理 / 知识咨询 / 用户行为分析"四类 Agent，与上表 **Router / Booking / Knowledge / Analytics** 一一对应。

### 4.2 编排模式选型（重要）

调研发现：**`langgraph-supervisor` 已于 2026 年 9 月归档**（仓库 README 明确声明不再积极维护，官方迁移指南推荐使用 tool-calling 手动实现 supervisor）。因此本项目**不采用** `create_supervisor()`，而是采用 LangChain 官方当前推荐的 **Subagents-as-Tools** 模式：

```python
# apps/agent-service/src/graph.py  （示意，接口以 LangGraph 官方教程为准）
from langchain.agents import create_agent
from langgraph.checkpoint.postgres import PostgresSaver

checkpointer = PostgresSaver.from_conn_string(DATABASE_URL)

# 1) 各专家 Agent 本身就是一个已编译的 graph，不持有 checkpointer
booking_agent   = create_agent(model=main_llm, tools=BOOKING_TOOLS,    name="booking_agent")
knowledge_agent = create_agent(model=main_llm, tools=KNOWLEDGE_TOOLS,  name="knowledge_agent")
analytics_agent = create_agent(model=light_llm, tools=ANALYTICS_TOOLS, name="analytics_agent")

# 2) 把专家 Agent 包装成工具，交给唯一的 Supervisor
#    关键点：只有顶层 supervisor 持有 checkpointer，避免中断(interrupt)在嵌套层丢失
supervisor = create_agent(
    model=router_llm,
    tools=[
        as_tool(booking_agent,   name="route_to_booking",   description="处理预约/改期/取消/查询"),
        as_tool(knowledge_agent, name="route_to_knowledge", description="回答项目、价格、注意事项等咨询"),
        as_tool(analytics_agent, name="route_to_analytics", description="查询用户偏好与爽约风险"),
    ],
    checkpointer=checkpointer,
)
```

**为什么这样选：**

| 候选方案 | 结论 | 理由 |
| --- | --- | --- |
| `langgraph-supervisor` | ❌ 不采用 | 已归档（2026-09），带上层 Jordan 已停止维护 |
| `langgraph-swarm` | ❌ 不采用 | 已进入事实冻结状态，官方文档无 presence |
| **Subagents-as-Tools** | ✅ **采用** | LangChain 官方当前推荐；上下文工程可控、router tracable、支持并行调用 |
| 纯 Router（分类 + 分发 + 汇总） | 🔶 备选 | Token 消耗低（约 9K/次），适合本项目的"单一意图为主"流量形态 |

> **成本提示**：LangChain 官方评测显示，Subagents 模式在多域任务约 5 次调用 / 9K tokens，Handoffs 模式约 7+ 次 / 14K tokens。本项目流量以**单一意图为主**（预约占比超 60%），因此在 Subagents 基础上增加一层**快速通道**：Router 判定为简单 FAQ 且命中向量检索高相似时，直接由 Router 输出答案，不进入子 Agent，可显著降低首字延迟与成本。

### 4.3 路由与降级

```mermaid
stateDiagram-v2
    [*] --> 接收输入
    接收输入 --> 安全审核
    安全审核 --> 转人工: 敏感/违规
    安全审核 --> 意图分类: 通过
    意图分类 --> 快速通道: FAQ 且 向量相似度 > 0.90
    意图分类 --> 预约办理: book/reschedule/cancel
    意图分类 --> 知识咨询: faq/policy
    意图分类 --> 行为分析: recommend/risk
    意图分类 --> 澄清追问: 置信度 < 0.65
    预约办理 --> 槽位校验
    槽位校验 --> 澄清追问: 缺失必填槽位
    槽位校验 --> 可用性查询: 槽位完备
    澄清追问 --> 意图分类: 用户补充
    知识咨询 --> 流式输出
    行为分析 --> 流式输出
    可用性查询 --> 流式输出
    流式输出 --> [*]
    转人工 --> [*]
```

**降级策略（保障 SLA）：**

1. LLM 服务不可达 → 切换备用模型供应商（主：vLLM 本地 Qwen3；备：云端 API）。
2. Agent 执行超过 3 轮仍未完成任务 → 自动转人工并附带会话摘要。
3. 工具调用失败重试 2 次后仍失败 → 返回结构化错误卡，引导用户走表单兜底路径。

> **兜底很重要**：任何时候都必须提供传统表单预约入口，这是"AI 客服自助解决率 ≥75%"之外的必要补偿，避免 AI 出错时用户无路可走。

---

## 五、技术选型

### 5.1 选型总表

| 层次 | 选型 | 版本（截至 2026-10） | 许可证 | 选型理由 |
| --- | --- | --- | --- | --- |
| 后端框架 | **Python + FastAPI** | Python 3.12 / FastAPI 0.115+ | MIT | ASR/TTS/Agent 生态均在 Python；原生 async 支撑 500 并发；自带 OpenAPI |
| Agent 编排 | **LangGraph + LangChain** | langgraph 1.2.x / langchain 1.4.x | MIT | 持久化执行、流式、HITL、Checkpointer 完备 |
| LLM 推理 | **vLLM** | 0.11.x | Apache-2.0 | 高吞吐；支持 tool-call parser；OpenAI 兼容接口便于切换 |
| 主模型 | Qwen3 系列（本地）/ GLM / DeepSeek（云） | — | 各自开源协议 | 中文强、原生支持 Function Calling |
| 数据库 | **PostgreSQL + pgvector + btree_gist** | PG 16 | PostgreSQL License | GIST 排他约束实现冲突检测；pgvector 免去独立向量库 |
| 缓存 / 队列 | **Redis + Celery** | Redis 7 | BSD-3 | 会话状态、时段缓存、异步通知任务 |
| 排班优化 | **Google OR-Tools（CP-SAT）** | 9.15.x | Apache-2.0 | 区间变量 + AddNoOverlap 原语，适合复杂排班 |
| 语音识别 | **FunASR（SenseVoice-Small / Paraformer-zh）** | funasr 1.4.x | MIT | 中文 CER 领先；10s 音频仅 70ms；自带 VAD/标点/时间戳 |
| 语音合成 | **CosyVoice 3.0** | 0.5B 参数 | Apache-2.0 | 首包延迟 ~150ms；零样本音色克隆 |
| 电话接入 | **FreeSWITCH** | 1.10.x | MPL-1.1 | 成熟 SIP 软交换，mod_audio_fork 对接 ASR |
| Web 管理后台 | **Vue 3 + Element Plus + Vite** | Vue 3.5.x / Element Plus 2.14.x / Vite 8 | MIT | 国内中后台主流；组件生态成熟 |
| 小程序 / H5 | **uni-app + TDesign (@tdesign/uniapp-chat)** | 0.10.x / chat 0.2.4 | MIT | 一套代码多端；**官方 Chat 组件原生支持流式 Markdown 与思维链渲染** |
| 链路追踪 / 评测 | **Langfuse** | — | MIT | 全功能 MIT 授权，可自托管；Trace/Eval/Prompt 管理一体 |
| 监控 | Prometheus + Grafana | — | Apache-2.0 / AGPL-3.0 | 标准组合 |
| 部署 | Docker Compose（开发）/ Kubernetes（生产） | — | — | K8s HPA 支撑会话数线性扩容 |

### 5.2 关键决策说明

#### ① 为什么后端用 Python 而不是 Java / Node？

本项目的 AI 含量（ASR + TTS + Agent + 排班优化）决定了技术重心：OR-Tools 的 CP-SAT 仅提供 Python/Java/C++ 接口；FunASR、CosyVoice、LangGraph 全部以 Python 为一等公民。若用 Node 或 Java 做主体，需要额外维护一套 Python 侧车服务，得不偿失。FastAPI 的 async 能力足以支撑 500 并发会话的 IO 密集场景（真正的瓶颈在 GPU 推理而非 HTTP）。

#### ② 为什么不做 Cal.com 二次开发？

Cal.com 是最接近的开源产品，但调研发现两处硬伤：

- **许可与功能分裂**：2026 年 4 月 Cal.com 商业版闭源，开源分支迁移为 [calcom/cal.diy](https://github.com/calcom/cal.diy)（MIT），但**移除了 Teams / Organizations / Routing Forms / Workflows / SSO / Insights / API v1**——而这些恰恰是本项目"多资源 + 智能黑名单 + 自动提醒"所必需的能力。
- **无 AI 原生 conversational booking**：Cal.com 是**表单驱动**的，本项目核心是**对话驱动**，改造成本高于自建。

**结论**：不直接二开，但**深度参考其领域模型**（EventType / Availability / Booking / Reminder 的设计），参见 [第十一节](#十一开源参考项目清单)。

#### ③ 为什么冲突检测放在 PostgreSQL 而非纯应用层？

应用层计算容易在并发下出现"检查—写入"竞态：两个请求同时读到同一空闲时段，双双通过校验后写入，造成双重占用。PostgreSQL 的 `EXCLUDE USING gist` 约束能在**数据库层面**以原子方式阻断重叠区间，配合应用层预检既保证性能又保证正确性。详见 [6.3](#63-冲突检测的双重保障)。

#### ④ vLLM 启动关键参数（避免踩坑）

```bash
python -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen3-8B \
  --served-model-name qwen3-8b \
  --enable-auto-tool-choice \          # 不开启则工具定义被完全忽略，Agent 直接卡死
  --tool-call-parser qwen3_xml \       # 见下方 parser 对照表
  --max-model-len 32768 \              # 必须显式设置！否则按模型最大长度预分配 KV cache 导致启动 OOM
  --gpu-memory-utilization 0.85
```

| 模型族 | `--tool-call-parser` |
| --- | --- |
| Qwen3 / Qwen3-Coder | `qwen3_xml` |
| Qwen2.5 / QwQ-32B | `hermes` |
| DeepSeek-V3 系列 | `deepseek_v3` / `deepseek_v31` |
| GLM-4.5 / 4.7 | `glm45` / `glm47` |
| Llama 3.1 / 3.2 / 4 | `llama3_json` |
| Kimi K2 | `kimi_k2` |

> ⚠️ vLLM 与 Ollama 的失败模式相反：**Ollama** 默认上下文仅 4096，会**静默截断** Agent 长提示词；**vLLM** 默认按模型最大上下文预分配 KV cache，会**硬崩溃**。务必显式设置 `--max-model-len`，推荐起步值 32768（Agent 系统提示词 + 工具 Schema 通常已占 10~20K token）。

---

## 六、数据模型

### 6.1 实体关系图

```mermaid
erDiagram
    TENANT ||--o{ USER : "拥有员工"
    TENANT ||--o{ RESOURCE : "可预约资源"
    TENANT ||--o{ SERVICE_ITEM : "服务项目"
    TENANT ||--o{ CUSTOMER : "客户档案"

    USER ||--o{ AVAILABILITY_RULE : "工作时段规则"
    USER ||--o{ TIME_OFF : "休假/封停"
    USER ||--o{ SERVICE_ITEM : "可提供"

    SERVICE_ITEM ||--o{ RESOURCE_REQUIREMENT : "所需资源"

    CUSTOMER ||--o{ APPOINTMENT : "预约"
    USER      ||--o{ APPOINTMENT : "服务人员"
    SERVICE_ITEM ||--o{ APPOINTMENT : "预约项目"
    RESOURCE  ||--o{ APPOINTMENT : "占用资源"

    APPOINTMENT ||--o{ STATUS_LOG : "状态流转审计"
    APPOINTMENT ||--o{ NOTIFICATION_TASK : "关联通知"
    SERVICE_ITEM ||--o{ WAITLIST : "候补队列"
    CUSTOMER ||--o{ WAITLIST : "候补"

    CONVERSATION ||--o{ MESSAGE : "对话消息"
    CUSTOMER ||--o{ CONVERSATION : "会话归属"
```

### 6.2 核心表说明

| 表名 | 作用 | 关键字段 |
| --- | --- | --- |
| `tenant` | 多租户隔离（不同机构数据隔离） | id, name, timezone, config_json |
| `user` | 员工 / 技师 / 医生 | id, tenant_id, name, role, skills[] |
| `resource` | 会议室 / 设备 / 工位 / 车辆等可占用实体 | id, tenant_id, type, capacity |
| `service_item` | 可预约项目（理疗 / 课程 / 工位时租） | id, duration_min, buffer_min, min_notice_hour, price |
| `availability_rule` | 服务人员可预约时间规则（支持 RRULE 重复） | user_id, rrule, time_ranges |
| `time_off` | 休假 / 临时封停 | user_id \| resource_id, start_at, end_at, reason |
| `customer` | 客户档案 | id, tenant_id, phone, openid, tags[], no_show_score |
| `appointment` | **预约主表** | id, tenant_id, customer_id, staff_id, item_id, resource_id, **time_range**, status, source_channel, created_by('ai'\|'human'\|'web') |
| `status_log` | 状态流转日志（审计追溯） | appointment_id, from_status, to_status, operator, reason |
| `waitlist` | 候补队列 | item_id, customer_id, expect_range, priority |
| `conversation` / `message` | 会话与消息，供 Checkpointer 与复盘分析 | session_id, role, content, intent, tool_calls |
| `notification_task` | 通知任务 + 回执 | appointment_id, channel, template, scheduled_at, status, receipt |

**预约状态机**：

```mermaid
stateDiagram-v2
    [*] --> pending: 用户发起
    pending --> confirmed: 支付/确认完成
    pending --> cancelled: 超时未确认
    confirmed --> completed: 已到店核销
    confirmed --> no_show: 未到且未取消
    confirmed --> rescheduled: 改期
    rescheduled --> confirmed: 新时段确认
    confirmed --> cancelled: 用户/管理取消
    cancelled --> [*]
    completed --> [*]
    no_show --> [*]
```

> 只有 `pending` / `confirmed` 状态的记录参与资源占用计算。

### 6.3 冲突检测的双重保障

这是保证"资源冲突不再发生"的核心，也是对 `< 500ms` 计算耗时的回应。

**第一层：数据库排他约束（正确性兜底）**

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE appointment
ADD CONSTRAINT appointment_no_overlap
EXCLUDE USING gist (
    resource_id WITH =,
    time_range  WITH &&          -- 区间重叠运算符
) WHERE (status IN ('pending', 'confirmed'));
```

写入时若与已有记录重叠，PostgreSQL 直接抛出 `23P01 exclusion_violation`，应用层捕获后转换为用户友好的"该时段已被占用，推荐以下替补时段"提示。**这是并发安全的最终防线。**

**第二层：应用层可用时段计算（性能主要路径）**

```
可用时段 = 服务人员工作时段(availability_rule 展开)
        − 休假/封停(time_off)
        − 已占用预约(appointment)
        − 最小提前时间(min_notice)
        − 前后缓冲(buffer)
        − 所需资源同时可用(resource 校验)   ← 多资源约束
```

优化手段：

| 手段 | 说明 |
| --- | --- |
| Redis 槽位缓存 | 按 `{tenant}:{staff}:{item}:{date}` 缓存可用时段位图，写入时失效；目标命中率 ≥90% |
| 部分索引 | `CREATE INDEX idx_appt_lookup ON appointment (staff_id, time_range) WHERE status IN ('pending','confirmed')` |
| GIST 索引 | 加速 `&&` 重叠查询 |
| 复杂度控制 | 单次查询限定在未来 14 天窗口内，槽位数量有上界，保证 <500ms |

---

## 七、接口设计

### 7.1 通用约定

- 协议：HTTP/1.1 + WebSocket / SSE
- 认证：Bearer JWT（用户端）/ API Key（服务端间）
- 时间格式：RFC 3339，`Asia/Shanghai` 显式带时区
- 幂等：所有写操作支持 `Idempotency-Key` 请求头（防止重复预约）
- 多租户：所有请求携带 `X-Tenant-Id`

### 7.2 对话接口（SSE 流式）

```http
POST /api/v1/chat/completions
Content-Type: application/json
Authorization: Bearer <token>

{
  "session_id": "sess_7f3a9c",
  "message": "帮我约明天下午3点的理疗，找李老师",
  "channel": "wechat_mp",
  "stream": true
}
```

**响应（SSE）**

```
event: intent
data: {"intent":"book_appointment","confidence":0.94}

event: slot
data: {"item":"理疗","staff":"李老师","date":"2026-10-14","time_range":"15:00-16:00"}

event: delta
data: {"content":"明"}

event: delta
data: {"content":"天"}

event: tool_call
data: {"name":"search_availability","arguments":{...}}

event: done
data: {"session_id":"sess_7f3a9c","message_id":"msg_12ab","reply":"明天 15:00 可以吗？"}
```

> **首字延迟优化**：`intent` 事件在路由判定后立即推送，不等后续工具链路，确保用户 <1.5s 内看到首字。

### 7.3 预约业务 API

| Method | Path | 说明 |
| --- | --- | --- |
| `GET` | `/api/v1/services` | 服务项目列表 |
| `GET` | `/api/v1/staff` | 服务人员列表（含技能标签） |
| `GET` | `/api/v1/availability` | 查询可用时段（核心接口，<500ms） |
| `POST` | `/api/v1/appointments` | 创建预约（幂等） |
| `GET` | `/api/v1/appointments/{id}` | 预约详情 |
| `PATCH` | `/api/v1/appointments/{id}/reschedule` | 改期 |
| `POST` | `/api/v1/appointments/{id}/cancel` | 取消 |
| `POST` | `/api/v1/waitlist` | 加入候补 |
| `GET` | `/api/v1/appointments` | 我的预约列表 |

**查询可用时段示例**

```http
GET /api/v1/availability?staff_id=u_102&item_id=s_07&date_from=2026-10-14&date_to=2026-10-20
```

```json
{
  "slots": [
    {
      "start_at": "2026-10-14T15:00:00+08:00",
      "end_at": "2026-10-14T16:00:00+08:00",
      "staff_id": "u_102",
      "staff_name": "李老师",
      "resource_ids": ["r_05"],
      "score": 0.92,
      "reason": "与您的历史偏好时段高度吻合，且当日通勤距离最近"
    }
  ],
  "computed_in_ms": 134
}
```

### 7.4 Agent 工具 Schema（Function Calling）

```json
{
  "name": "search_availability",
  "description": "查询指定服务项目、服务人员在给定日期范围内的可预约时段。"
                 "不适用场景：已知具体预约单号查询详情请用 get_appointment。",
  "parameters": {
    "type": "object",
    "properties": {
      "item_id":   { "type": "string", "description": "服务项目 ID" },
      "staff_id":  { "type": "string", "description": "服务人员 ID，为空表示不限人员" },
      "date_from": { "type": "string", "format": "date" },
      "date_to":   { "type": "string", "format": "date" },
      "prefer_time_of_day": {
        "type": "string",
        "enum": ["morning", "afternoon", "evening"],
        "description": "用户表达的时间偏好，如'下午'"
      }
    },
    "required": ["item_id", "date_from"]
  }
}
```

> **编写 Tool description 的经验法则**：
> 1. 明确写出**不适用场景**（上述示例中的第二句），否则模型"不该调时乱调"；
> 2. 关键参数附 **few-shot 示例**，可显著降低"该调不调"；
> 3. 所有枚举用 `enum` 而非自然语言描述，提升 jsonify 稳定性。

---

## 八、性能指标达成方案

| 指标 | 目标 | 达成方案 | 验证方式 |
| --- | --- | --- | --- |
| 意图识别准确率 | ≥90% | ① 意图分类用轻量模型 + few-shot；② 置信度 <0.65 走澄清而非硬猜；③ 建立 ≥500 条标注评测集，`evals/` 目录持续回归 | Langfuse Dataset + 混淆矩阵周报 |
| 关键信息提取准确率 | ≥85% | ① 时间表达式统一规约（LLM → timex3 解析库二次校验）；② 人员名模糊匹配 + 消歧确认；③ 缺槽位主动多轮澄清 | 槽位级 F1 评测 |
| AI 自助解决率 | ≥75% | 完善 Knowledge Agent 知识库覆盖；低置信度自动转人工并沉淀为新知识条目 | Langfuse 会话打标统计 |
| 多轮完成率 | ≥88% | 槽位补齐优先，限制最大澄清轮次 ≤3，超出即转人工 | 离线回放评测 |
| API 平均响应 | <1s | 读写分离 + Redis 缓存 + 连接池调优 + 分页/投影查询 | Prometheus histogram P50/P95 |
| AI 首字延迟 | <1.5s | ① Router 用轻量模型；② GPU 常驻预热（定时 ping）；③ `intent` 事件先于工具链路返回；④ 流式 SSE | Langfuse trace TTFT 埋点 |
| 冲突检测耗时 | <500ms | Redis 槽位缓存 + 部分索引 + 14 天窗口限制；复杂排班走 OR-Tools 异步任务 | 接口埋点 `computed_in_ms` |
| 单次预约耗时 | ≤1分钟 | 对话轮次控制 + 常用槽位记忆（可选择栏->地址） | 端到端埋点统计 |
| 通知到达率 | ≥95% | 三通道冗余（主：微信模板消息；备：短信；兜底：邮件）；失败重试 3 次 + 死信队列 | 回执表 `notification_task.receipt` 统计 |
| 爽约率降低 | 10%~20% | T-24h / T-2h 双次提醒；高爽约风险客户（Analytics Agent 评分）加打电话确认 | A/B 对照实验 |
| SLA 99.5% | ≥99.5% | K8s 多副本 + 健康检查 + 滚动更新；数据库主从 + PITR 备份 | 外部拨测 |
| 500 并发会话 | ≥500 | 网关层无状态，会话存 Redis/Postgres；HPA 按 CPU/队列长度扩容 | Locust 压测 |
| Redis 命中率 | ≥90% | 热点资源 / 时段 / 服务目录缓存，写入时精准失效 | INFO stats 监控 |
| DB 读写延迟 | <5ms | 主库 SSD-NVMe + 覆盖索引 + 连接池；慢查询阈值设为 50ms 并告警 | pg_stat_statements |

---

## 九、目录结构

采用 pnpm workspace + Poetry 的混合 Monorepo：

```
aibook/
├── apps/
│   ├── server-api/               # FastAPI 业务核心 API
│   │   ├── api/v1/               #   路由层
│   │   ├── domain/               #   领域模型 / 状态机
│   │   ├── services/             #   业务逻辑
│   │   └── repositories/         #   数据访问
│   ├── agent-service/            # LangGraph 多 Agent 编排服务
│   │   ├── agents/               #   router / booking / knowledge / analytics
│   │   ├── tools/                #   Function Calling 工具定义
│   │   ├── prompts/              #   Prompt 模板（版本号管理）
│   │   └── graph.py              #   Subagents-as-Tools 编排图
│   ├── scheduling-core/          # 可用性 / 冲突检测 / 推荐排序 / CP-SAT
│   ├── voice-service/            # FunASR + CosyVoice + FreeSWITCH 对接
│   ├── notification-worker/      # Celery 异步通知 worker
│   ├── web-admin/                # Vue3 + Element Plus 管理后台
│   └── mini-program/             # uni-app 微信小程序 / H5
├── packages/
│   ├── llm-gateway/              # 统一 LLM 调用：重试 / 降级 / 成本控制
│   ├── notification-sdk/         # 短信 / 微信 / 邮件 三通道封装
│   └── shared-schema/            # 共享 DTO 与 OpenAPI TS 类型生成
├── evals/                        # 🧪 评测集（意图分类 / 槽位抽取 / 端到端）
│   ├── intent_dataset.jsonl
│   ├── slot_dataset.jsonl
│   └── run_evals.py
├── deploy/
│   ├── docker-compose.yml        # 一键起全栈（含 PG / Redis / vLLM）
│   ├── k8s/                      # Deployment / Service / HPA / Ingress
│   └── grafana/                  # 预置仪表盘 JSON
├── docs/
│   ├── 需求规格说明书.md
│   ├── 概要设计.md
│   ├── API.md
│   └── 部署手册.md
├── .gitignore
└── README.md
```

---

## 十、快速开始

### 10.1 前置依赖

| 依赖 | 版本要求 | 备注 |
| --- | --- | --- |
| Docker / Docker Compose | ≥ 24.0 | 推荐起步方式 |
| Node.js | ≥ 20 LTS | 前端构建 |
| Python | 3.12 | 后端；建议 Poetry 管理虚拟环境 |
| NVIDIA GPU（可选） | ≥ 16GB 显存 | 本地跑 LLM / ASR / TTS；无 GPU 可改用云端 LLM API |

### 10.2 一键启动（Docker Compose）

```bash
# 1. 克隆仓库
git clone https://gitee.com/nuaacc/aibook.git
cd aibook

# 2. 生成配置
cp .env.example .env
#   编辑 .env，至少修改：POSTGRES_PASSWORD / SECRET_KEY / ENCRYPTION_KEY
#   （替换 Cal.com 踩过的坑：CALENDSO_ENCRYPTION_KEY 若变更，已绑定的日历凭据全部失效）

# 3. 启动基础服务（不含 GPU 服务）
docker compose -f deploy/docker-compose.yml up -d postgres redis nginx

# 4. 初始化数据库（建表 + 排他约束 + 演示数据）
docker compose exec server-api alembic upgrade head
docker compose exec server-api python -m scripts.seed_demo_data

# 5. 启动全栈
docker compose up -d
```

访问：

- 管理后台 http://localhost:8080
- 用户端 H5 http://localhost:8081
- API 文档（Swagger） http://localhost:8000/docs

### 10.3 启用 GPU 服务（可选）

```bash
# LLM 推理
docker compose --profile llm up -d vllm

# 语音识别 + 语音合成
docker compose --profile voice up -d funasr cosyvoice
```

> 无 GPU 环境下，在 `.env` 中设置 `LLM_PROVIDER=cloud_api` 并填入云端 Key，其余功能不受影响。

### 10.4 本地开发（热重载）

```bash
# 后端
cd apps/server-api
poetry install && poetry run uvicorn main:app --reload --port 8000

# Agent 服务
cd apps/agent-service
poetry install && poetry run uvicorn main:app --reload --port 8100

# 管理后台
cd apps/web-admin
pnpm install && pnpm dev

# 微信小程序
cd apps/mini-program
pnpm install && pnpm dev:mp-weixin     # 产物用微信开发者工具打开 dist/build/mp-weixin
```

### 10.5 核心环境变量

| 变量 | 说明 | 示例 |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL 连接串 | `postgresql://aibook:xxx@postgres:5432/aibook` |
| `REDIS_URL` | Redis 连接串 | `redis://redis:6379/0` |
| `SECRET_KEY` | JWT 签名密钥 | `openssl rand -base64 32` 生成 |
| `ENCRYPTION_KEY` | 凭据加密密钥（**生成后不可变更**） | 同上 |
| `LLM_PROVIDER` | `vllm` \| `cloud_api` | `vllm` |
| `LLM_BASE_URL` | OpenAI 兼容推理地址 | `http://vllm:8000/v1` |
| `LLM_MODEL` | 模型名 | `qwen3-8b` |
| `LLM_LIGHT_MODEL` | Router 用轻量模型 | `qwen3-1.7b` |
| `ASR_ENDPOINT` / `TTS_ENDPOINT` | 语音服务地址 | `http://funasr:10095` |
| `NOTIFY_SMS_*` | 短信服务商配置 | 阿里云 / 腾讯云 |
| `NOTIFY_WECHAT_*` | 微信服务号模板消息配置 | AppID / AppSecret / TemplateID |
| `LANGFUSE_*` | 观测 与 Prompt 管理 | Public / Secret Key |

---

## 十一、开源参考项目清单

> 以下项目均为本项目设计过程中重点参考的对象。标注"强参考"的建议实际 clone 代码阅读核心实现。

### 11.1 Agent 编排与 LLM 应用平台

| 项目 | Stars | 许可证 | 用途与参考点 |
| --- | --- | --- | --- |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | — | MIT | **强参考**。 Subagents-as-Tools、Checkpointer、HITL interrupt 机制 |
| [byte-ish/langgraph-agent-orchestration](https://github.com/byte-ish/langgraph-agent-orchestration) | — | — | **强参考**。五种多 Agent 模式的成本实测与迁移指南（含 token 消耗数据） |
| [langchain-ai/langgraph-supervisor-py](https://github.com/langchain-ai/langgraph-supervisor-py) | — | MIT | ⚠️ **2026-09 已归档**。仅供理解旧模式，**勿在新项目使用** |
| [langgenius/dify](https://github.com/langgenius/dify) | ~92K | Apache-2.0 | 参考其 RAG Pipeline、Prompt 编排 UI、应用发布模型；2026 已原生支持 Multi-Agent |
| [coze-dev/coze-studio](https://github.com/coze-dev/coze-studio) | ~21K | Apache-2.0 | 参考插件机制与多 Agent 可视化编排；国内生态集成好 |
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | ~68K | Sustainable Use License | 参考工作流引擎设计；可用于对接外部 SaaS 通知/支付 |
| [langflow-ai/langflow](https://github.com/langflow-ai/langflow) | ~154K | MIT | 可视化编排原型工具，适合给非技术验收方演示流程 |
| [infiniflow/ragflow](https://github.com/infiniflow/ragflow) | — | Apache-2.0 | 若知识库含大量扫描 PDF / 复杂表格，其文档解析强于 Dify |

### 11.2 LLM 推理与函数调用

| 项目 | 许可证 | 参考点 |
| --- | --- | --- |
| [vllm-project/vllm](https://github.com/vllm-project/vllm) | Apache-2.0 | **强参考**。 `--enable-auto-tool-choice` + `--tool-call-parser` 组合；Prometheus 指标（TTFT / 队列深度） |
| [ollama/ollama](https://github.com/ollama/ollama) | MIT | 轻量本地起服务；注意默认上下文仅 4096 会静默截断 Agent 提示词 |
| [BerriAI/litellm](https://github.com/BerriAI/litellm) | MIT | 统一多厂商模型调用与降级，适合做 llm-gateway |
| [dottxt-ai/outlines](https://github.com/dottxt-ai/outlines) | Apache-2.0 | 当模型不支持 Function Calling 时，用结构化生成硬约束输出 JSON |

### 11.3 语音（电话语音渠道）

| 项目 | 许可证 | 参考点 |
| --- | --- | --- |
| [modelscope/FunASR](https://github.com/modelscope/FunASR) | MIT | **强参考**。VAD + ASR + 标点 + 说话人分离一体化 pipeline；SenseVoice-Small 处理 10s 音频仅 70ms，约为 Whisper-Large 的 15 倍速；2026-06 起支持 llama.cpp/GGUF，CPU/边缘可跑。当前稳定版 1.4.x |
| [FunAudioLLM/SenseVoice](https://github.com/FunAudioLLM/SenseVoice) | MIT | 转写 + 语种 + **情绪** + 音频事件一次前向出结果——情绪识别可直接用于"是否转人工"判定 |
| [FunAudioLLM/CosyVoice](https://github.com/FunAudioLLM/CosyVoice) | Apache-2.0 | TTS，首包 ~150ms，零样本音色克隆；支持 vLLM / TRT-LLM / gRPC 多种部署形态。当前 3.0（0.5B） |
| [modelscope/FunClip](https://github.com/modelscope/FunClip) | MIT | 非必需；若做语音留痕剪辑可参考 |
| [signalwire/freeswitch](https://github.com/signalwire/freeswitch) | MPL-1.1 | 电话语音 SIP 接入；`mod_audio_fork` 输出实时音频流给 ASR |

> ASR 备选：`FireRedASR2S`（小红书，Apache-2.0，普通话平均 CER 2.89%，精度第一梯队但 LLM 版需 32GB+ 显存）与 `Qwen3-ASR`（2026-01 开源，1.7B / 0.6B 双尺寸）。实训阶段建议从 SenseVoice-Small 起步，精度不足再升级。

### 11.4 调度引擎与算法

| 项目 | 许可证 | 参考点 |
| --- | --- | --- |
| [google/or-tools](https://github.com/google/or-tools) | Apache-2.0 | **强参考**。CP-SAT 的 `NewIntervalVar` + `AddNoOverlap` + `AddCumulative` 是解决多资源排班的标准武器；`max_time_in_seconds` 限制求解时长以满足 500ms 目标。当前 9.15.x |
| [TimefoldAI/timefold-solver](https://github.com/TimefoldAI/timefold-solver) | Apache-2.0 | Java 技术栈的排班求解器（OptaPlanner 后继），若团队偏 Java 可选 |

### 11.5 同类预约产品（领域模型参考）

| 项目 | Stars | 许可证 | 可参考点 |
| --- | --- | --- | --- |
| [calcom/cal.diy](https://github.com/calcom/cal.diy) | ~45K | MIT | **强参考**。EventType / Availability / Booking 领域建模、时区处理、Calendar 双向同步。⚠️ 不含 Teams / Workflows / SSO（已闭源） |
| [alextselegidis/easyappointments](https://github.com/alextselegidis/easyappointments) | ~4.3K | GPL-3.0 | **强参考**。v1.5.2，PHP/MySQL。Service-Provider-Appointment 三段式模型的经典实现，最贴近"到店服务预约"场景，代码量小易读 |
| [LibreBooking/librebooking](https://github.com/LibreBooking/librebooking) | ~769 | GPL-3.0 | v7.0.0。**多资源预约 + 候补队列 + 配额 credits + RBAC + 用量报表** 的成熟设计，正是本项目资源维度的模板。⚠️ 7.0.0 以下存在未授权提权漏洞，务必用最新版 |
| [lukevella/rallly](https://github.com/lukevella/rallly) | ~5.2K | AGPL-3.0 | Next.js + Prisma + tRPC 的现代 TypeScript 栈参考 |
| MRBS (Meeting Room Booking System) | — | GPL | 会议室场景的冲突预防与周期性预约实现 |

### 11.6 前端 UI

| 项目 | 许可证 | 参考点 |
| --- | --- | --- |
| [element-plus/element-plus](https://github.com/element-plus/element-plus) | MIT | 管理后台组件库（国内主流，~52.8 万周下载）。当前 2.14.x |
| [dcloudio/uni-app](https://github.com/dcloudio/uni-app) | Apache-2.0 | 小程序 / H5 / App 一套代码多端 |
| [Tencent/tdesign-miniprogram](https://github.com/Tencent/tdesign-miniprogram) | MIT | **强参考**。其中 `@tdesign/uniapp-chat`（0.2.4）专用于 AI 对话场景，`ChatMarkdown` 原生支持 `streaming` 属性控制流式光标、`ChatThinking` 支持思维链折叠渲染——**直接复用可省去大量聊天 UI 开发** |
| [Tencent/tdesign-vue-next](https://github.com/Tencent/tdesign-vue-next) | MIT | 若后台希望与小程序视觉体系统一，可选 TDesign 替代 Element Plus（1.20.x） |

### 11.7 可观测与评测

| 项目 | Stars | 许可证 | 参考点 |
| --- | --- | --- | --- |
| [langfuse/langfuse](https://github.com/langfuse/langfuse) | ~35K | MIT | **强参考**。全功能 MIT 授权（含 evaluations），Trace / Prompt 管理 / Dataset / 人工标注一体；支持 OTel 与 LangChain 等多种集成（包括 vLLM、Dify、n8n） |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | — | MIT | CLI 形态的 Prompt 回归测试，适合融入 CI 流水线 |
| [Arize-ai/phoenix](https://github.com/Arize-ai/phoenix) | — | Elastic-2.0 | LLM 可观测备选，OTel 原生 |
| [explodinggradients/ragas](https://github.com/explodinggradients/ragas) | — | Apache-2.0 | RAG 质量评估指标，用于 Knowledge Agent 验收 |

---

## 十二、开发计划与里程碑

以 12 周为周期（实训周期可按此裁剪）：

| 阶段 | 周次 | 交付物 | 验收标准 |
| --- | --- | --- | --- |
| **M1 基础骨架** | W1–W2 | 数据库 Schema、冲突检测约束、可用时段 API、管理后台登录与资源管理 | 单测覆盖一号两用一致性；可用性接口 P95 <500ms |
| **M2 AI 核心** | W3–W5 | Router + Booking Agent、工具集、SSE 流式对话、意图/槽位评测集 | 意图识别 ≥90%（评测集）、首字延迟 <1.5s |
| **M3 渠道扩展** | W6–W8 | 微信小程序（TDesign Chat）、知识咨询 RAG、语音识别与合成 | 小程序端可完成一次完整对话预约 |
| **M4 自动化与运营** | W9–W10 | 三通道通知、定时提醒、候补队列、爽约率分析看板 | 通知到达率 ≥95%、看板可出图 |
| **M5 稳定与验收** | W11–W12 | K8s 部署、HPA、压测、Langfuse 评测报告、文档 | 500 并发通过、SLA 拨测 ≥99.5% |

---

## 十三、风险与对策

| 风险 | 影响 | 对策 |
| --- | --- | --- |
| 本地模型"该调工具时不调" | Agent 无法完成核心链路 | Tool description 补 few-shot 与"不适用场景"；必要时升级模型或改用 Outlines 结构化生成硬约束 |
| 并发下双重预订 | 资源冲突，业务不可接受 | PostgreSQL GIST 排他约束作为最终防线 + 应用层预检 |
| vLLM 启动 OOM（默认按最大上下文预分配 KV cache） | 服务起不来 | 强制 `--max-model-len 32768`；`--gpu-memory-utilization` 下调至 0.85 |
| AI 出错导致用户无法预约 | 体验灾难 | 始终保留传统表单兜底入口；3 轮未完成自动转人工 |
| 通知到达率不达标 | 爽约率无法降低 | 三通道冗余 + 失败重试 + 死信队列 + 回执监控告警 |
| GPU 资源紧张 | 并发会话受限 | 分层模型：Router 用 1.7B 小模型，Booking 用 8B；热点 Prompt 结果缓存 |
| 参考项目闭源/停止维护（如 Cal.com） | 返工 | 本项目**不 fork 单一商业产品**，只参考领域模型；核心自研，依赖均为宽松许可证 |

---

## 十四、附录

### 14.1 参考资料

- LangGraph 多 Agent 官方指南与 Subagents 迁移说明
- vLLM Tool Calling 文档（parser 对照表）
- PostgreSQL Range Types / Exclusion Constraints 官方文档
- Google OR-Tools CP-SAT 建模指南（`ortools.sat.python.cp_model`）
- FunASR / SenseVoice / CosyVoice 官方文档与 ModelScope 模型库
- TDesign UniApp Chat 组件文档

### 14.2 术语表

| 术语 | 含义 |
| --- | --- |
| **槽位（Slot）** | 完成一次预约所需的必填参数，如时间、项目、服务人员 |
| **Subagents-as-Tools** | 将专家 Agent 包装为工具交由顶层 Agent 调用的多 Agent 编排模式 |
| **TTFT** | Time To First Token，首字生成延迟 |
| **HITL** | Human-In-The-Loop，人工介入（含审批 / 接管） |
| **Checkpointer** | LangGraph 的会话状态持久化机制，本项目使用 PostgreSQL 实现 |
| **no_show** | 爽约，用户预约后未到且未取消 |
| **Buffer** | 相邻预约之间的强制间隔，用于转场 / 清洁 / 准备 |

### 14.3 项目信息

- **项目类型**：2026 级工程师实训项目（电类）
- **任务书版本**：2026 年 8 月 30 日

---

## 十五、许可证

本项目采用 [MIT License](LICENSE) 开源。任何人都可以自由使用、复制、修改、合并、发布、分发、再许可和销售本软件副本，但须在副本中保留版权声明和许可声明。

---

<div align="center">

**AI 预约管理平台 · 让预约像聊天一样简单**

[返回顶部](#ai-预约管理平台--aibook)

</div>
