# competitor-intel-agent

> 基于多智能体编排的竞品情报研判系统：主智能体统一调度，五个子代理分域完成联网检索、知识库问答、业务库问数与研判核验，原始返回自动落盘，支持 WebSocket 流式交互、中断续跑与过程评测。

## 核心能力

| 能力 | 说明 |
|------|------|
| **主从编排与证据隔离** | 主智能体负责任务派发与汇总；五个子代理分域执行，避免跨源上下文污染 |
| **原始返回自动落盘** | 工具返回由 `record_raw_result` 自动采集，按「来源 × 类型」双维目录归档，报告引用可回查原文 |
| **NL2SQL 原子封装** | LangGraph 问数整图封装为单个 `nl2sql_query` 工具，内置召回→SQL 生成→校验→修正与三层降级 |
| **主图还原与资料入库** | PDF 经 MinerU 转 Markdown，主图经 OCR 坐标归一化 + 九宫格分区定位，图片存 MinIO 并写入 RAGFlow 会话知识库 |
| **调用预算与空转治理** | 助手提问按会话计数、每轮 8 次封顶并改道知识库检索；`StuckDetector` 基于同参滑窗识别空转 |
| **过程评测与状态回放** | 七维规则判分 + 报告产物核验 + 事件流按会话记录工具起止，支持按维度对比基线差值 |

## 系统架构

```
Main Agent（调度 / 汇总 / Markdown 报告 / PDF 导出）
 ├─ network_search_agent   internet_search(Tavily)           ≤5 次 · ≥3 维度（工具层硬拦截）
 ├─ knowledge_base_agent   get_assistant_list / create_ask_delete（内部库 + 会话资料库，双库隔离）
 ├─ database_query_agent   nl2sql_query（问数图原子封装）
 │                         + list_tables / preview + 只读 SQL 兜底 + fallback_preview 保底
 │                         （三层降级 · 3 次上限代码强制）
 ├─ analysis_agent         结构化研判与交叉比对
 └─ verification_agent     证据充分性核验；不足时由主智能体决定是否回炉

证据落盘：_LAYERS(data / network / document) × _KINDS(findings / raw / sources) → 9 文件 + index.md
入库管线：pdf → MinerU 转 md → 图片视觉转写 + MinIO → RAGFlow 会话 dataset
```

## 技术栈

- **语言与框架**：Python、FastAPI、WebSocket、LangGraph、DeepAgents
- **检索与数据**：RAGFlow、Tavily、Qdrant、Elasticsearch、MySQL、Redis、PostgreSQL
- **文档与多模态**：MinerU、MinIO、VLM（OCR 坐标归一化 / 九宫格分区）

## 快速开始

### 环境要求

- Python 3.11+、uv、Docker / Docker Compose
- 基础设施建议 8 核 32G / 100G 磁盘（RAGFlow 官方要求 ≥4 核 16G）

### 本地启动

```bash
# 1. 启动基础设施（MySQL×2 / Qdrant / ES / MinIO / PostgreSQL / Redis / Embedding(TEI)）
#    RAGFlow 使用官方 compose 另行部署
cd docker && docker compose up -d

# 2. 配置环境变量
cp .env.example .env   # 填写 LLM / Tavily / RAGFlow / 数据库等连接信息

# 3. 安装依赖并启动服务
uv sync                # 最小集（不含 mineru）；需 PDF 上传再执行 uv add 'mineru[all]'
./.venv/Scripts/python.exe main.py
# 或：uvicorn api.server:app --reload
```

> **MinerU 说明**：PDF 上传链路中 `node_pdf_to_md` 调用本地 CLI（`mineru -p ... --source local`），无需在 `.env` 中配置 `MINERU_BASE_URL` / `MINERU_API_TOKEN`。首次解析会自动下载模型，之后走本地缓存；若提示 `mineru` 命令未找到，检查 `uv sync` 是否完整执行。

### 运行测试与评测

```bash
./.venv/Scripts/python.exe -m pytest tests/ -q
./.venv/Scripts/python.exe eval/run_eval.py --self-test
./.venv/Scripts/python.exe eval/verify_report.py --no-images --json
```

## 配置说明

核心配置集中在 `conf/config.yaml` 与 `.env`：

| 配置项 | 说明 |
|--------|------|
| `CHECKPOINT_BACKEND` | 会话状态后端：`postgres` 启用 `AsyncPostgresSaver` 持久化，`memory` 使用 `InMemorySaver`；PG 不可用时自动降级内存态并输出 warning |
| `CHECKPOINT_PG_DSN` | PostgreSQL 连接串，默认 `postgresql://deep_pro:deep_pro@localhost:5433/deep_pro` |
| `REDIS_URL` | 检索结果缓存（Tavily / RAGFlow 各 10 分钟），Redis 不可用自动降级为不缓存 |
| `vector_similarity_weight` | RAGFlow 混合检索的向量/关键词配比，当前 `0.3` |
| `rerank_id` | RAGFlow 精排模型 ID；空字符串表示不做精排 |

### Embedding 服务（问数链路必需）

问数图 `recall_column` / `recall_metric` 节点会将关键词向量化后查询 Qdrant，Qdrant 的 `embedding_size` 必须与模型输出维度一致（本项目 1024，模型 `BAAI/bge-large-zh-v1.5`）。

模型文件放到 `docker/embedding/bge-large-zh-v1.5/`：

```bash
# 方式 A：从已有问数项目复制模型目录
cp -r /path/to/embedding/bge-large-zh-v1.5 docker/embedding/

# 方式 B：通过 HF 镜像下载
pip install -U huggingface_hub
HF_ENDPOINT=https://hf-mirror.com hf download BAAI/bge-large-zh-v1.5 \
  --local-dir docker/embedding/bge-large-zh-v1.5
```

验证：`curl http://127.0.0.1:8081/v1/embeddings -H 'Content-Type: application/json' \
  -d '{"input":"销售额","model":"BAAI/bge-large-zh-v1.5"}'` 应返回 1024 维向量。

> RAGFlow 可复用此 TEI：模型提供商选 OpenAI-API-Compatible，BaseURL 填 `http://<宿主机IP>:8081/v1`。若 RAGFlow 在独立 compose 网络内，用 `host.docker.internal`（Linux 需加 `extra_hosts: host-gateway`）。

## 云服务器部署

### 镜像清单（共 9 个）

| 来源 | 镜像 | 用途 |
|------|------|------|
| 本仓库 compose | `mysql:8.0` ×2 | 业务数仓 / 问数元数据 |
| | `qdrant/qdrant` | 问数列/指标向量召回 |
| | `ghcr.io/huggingface/text-embeddings-inference:cpu-1.8` | 向量化服务（TEI） |
| | `elasticsearch:8.14.0` | 问数关键词召回 |
| | `minio/minio` | 上传资料图片存储 |
| | `postgres:16` | 会话状态（checkpoint） |
| | `redis:7-alpine` | 检索结果缓存 |
| RAGFlow 官方 compose | `infiniflow/ragflow` + 自带 es/mysql/minio/redis | 企业知识库 + 用户资料库 |

### 部署要点

1. **端口暴露**：compose 中基础设施端口均绑定 `127.0.0.1`，仅供容器内网与本机调试；云上安全组只放行 `22 / 80 / 443`，应用 8000 端口由 Nginx 反向代理，不直接对外开放。
2. **容器内互访使用服务名**：docker 部署时 `.env` 中相应改为
   ```ini
   QDRANT_HOST=qdrant
   ES_HOST=elasticsearch
   EMBEDDING_HOST=embedding
   META_MYSQL_HOST=mysql-meta
   DW_MYSQL_HOST=mysql-dw
   MINIO_ENDPOINT=minio:9000
   CHECKPOINT_PG_DSN=postgresql://deep_pro:deep_pro@postgres-checkpoint:5432/deep_pro
   REDIS_URL=redis://redis:6379/0
   RAGFLOW_BASE_URL=http://<宿主机内网IP>:9380
   ```
3. **ES 内核参数**：启动前执行 `echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf && sudo sysctl -p`，否则 ES 会启动即退出。
4. **WebSocket 反代**：Nginx 代理 `/ws/` 必须设置 `Upgrade` / `Connection` 头，否则握手失败。

## API

| 协议 | 路径 | 说明 |
|------|------|------|
| **WS** | `/ws/{session_id}` | 会话主通道。客户端发送 `{"type":"chat","query":...}` / `{"type":"interrupt"}` / `{"type":"resume"}`；服务端推送统一信封 `{type:"monitor_event", event, message, session_id, data, timestamp}`，包含 `session_created` / `assistant_call` / `tool_start` / `tool_end` / `task_result` / `pipeline_progress` / `error` / `done` / `interrupted` |
| POST | `/api/upload_material?session_id=xxx` | 上传 pdf/md，后台入库，进度通过 WS `pipeline_progress` 事件推送 |
| GET | `/api/upload_status/{task_id}` | 查询入库任务状态 |
| POST | `/api/report/pdf` | 按需导出报告 PDF（失败降级返回 md） |

> 断线重连使用同一 `session_id` 即可。中断后发送 `{"type":"resume"}` 可从最后一次 checkpoint 续跑；检索结果经 Redis 缓存 10 分钟，Redis 不可用时降级为不缓存。

## 目录结构

```
agent/            主智能体 + 五个子智能体（名称/描述/工具绑定；正文从 prompts/ 读取）
api/              FastAPI 入口 + monitor（WebSocket 事件推送、StuckDetector）
tools/            tavily（计数拦截）/ db（只读）/ nl2sql（问数适配）/ db_fallback（保底预览）
                  / ragflow（双库检索）/ evidence（双维证据落盘）/ vlm（主图还原）/ md / pdf
import_pipeline/  裁剪版资料入库管线
prompts/          提示词正文（*.md，由 core/load_prompt.py 加载，${var} 渲染）
conf/             OmegaConf 配置
core/             配置 / 上下文(ContextVar) / 提示词加载 / Redis 缓存
eval/             七维过程评测、基线、报告核验器
tests/            单元测试与故障回归用例
docker/           基础设施 compose 与 Embedding 模型目录
vendor/           外部依赖代码
scripts/          辅助脚本
utils/            word_converter.py（Word COM 转 PDF）
```

### 修改提示词无需改代码

```python
from core.load_prompt import load_prompt, list_prompts

list_prompts()                       # ['database_query_agent', 'main_agent', ...]
load_prompt("db", max_attempts=3)    # 短名 db → prompts/database_query_agent.md
load_prompt("main")                  # 无占位符，直接返回原文
```

`${var}` 使用 `string.Template`（非 `str.format`）渲染，提示词中的 SQL 模板 `{table_name}` 与 JSON 示例花括号均原样保留；缺失变量会直接报错并列出缺少的键。

## 关键设计决策

1. **NL2SQL 三层降级**：db 子智能体内按 schema 改写重试 → 简单手写只读 SQL → `fallback_preview` 保底并澄清的顺序降级；3 次预算由 `nl2sql_query` 内部计数强制，第 4 次直接返回 `attempts_exhausted`；保底 SQL 由模板渲染 + 表名白名单生成，不由模型自行拼接。
2. **会话级用户资料库**：`user_upload_{session_id}` + TTL 24h 惰性清理；账号级资料库为预留能力。
3. **检索统一走 RAGFlow**：Milvus 全链路已裁剪。
4. **图表输出精简**：Markdown 表格 + MinIO 图片链接。
5. **输出物形态**：聊天为流式 Markdown；报告落盘为会话目录 `.md`；PDF 按需导出。
6. **可观测与预算治理**：事件流 append-only、按 `session_id` 隔离；助手提问每轮 8 次封顶并改道知识库检索；`StuckDetector` 以 12 步滑窗识别同参重复调用并按冷却间隔注入收尾指令。

## 路线图

- [x] 持久化 checkpointer（PostgreSQL + 中断续跑 resume）
- [x] 检索结果 Redis 缓存（Tavily / RAGFlow 各 10 分钟）
- [ ] 会话文件 7 天过期清理
- [ ] 「保存到我的资料库」账号级 dataset 迁移接口（未登录隐藏入口）+ JWT 鉴权
- [ ] 上传配额（≤200MB/用户）与文件大小/类型校验补全
- [ ] Prometheus 指标（子代理调用数、工具耗时、token 消耗）
- [ ] 外部工具接入统一走 MCP 协议（规划项，暂不实施）
