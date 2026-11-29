# AI 自动化测试平台

依据《AI自动化测试平台开发交付规格说明书》V1.0 实现的 Python 后端工程，统一管理 **Web UI 功能测试** 与 **HTTP 接口测试**，覆盖需求解析、AI 用例生成、评审、异步执行、证据留存、缺陷跟踪、质量看板与汇总报告。

技术栈：Python 3.11+ / FastAPI / SQLAlchemy 2.x / Celery + Redis / httpx / agent-browser / LangChain / MySQL 8（开发期可 SQLite）。

---

## 一、PyCharm 打开与运行

1. PyCharm → `File` → `Open`，选择本目录 `测试平台`，作为**现有解释器环境**打开即可（无需新建项目）。
2. 配置解释器：`Settings` → `Project: 测试平台` → `Python Interpreter` → 选择 Python 3.11+ 的虚拟环境。
3. 安装依赖（终端执行）：
   ```bash
   python -m pip install -r requirements.txt
   ```
4. 复制配置：`cp .env.example .env`，按需修改 `DATABASE_URL`、`LLM_API_KEY` 等。
   - **零依赖快速启动**：把 `DATABASE_URL` 改为 `sqlite+pysqlite:///./test_platform.db`，可先不启动 MySQL/Redis。
5. 初始化数据库（二选一）：
   ```bash
   python -c "from app.core.db import init_db; init_db()"     # 开发环境直接建表
   alembic upgrade head                                      # 生产迁移
   ```
6. 启动服务：右键 `run.py` → `Run 'run'`，或终端 `python run.py`。
7. 打开接口文档：<http://127.0.0.1:8000/docs>

> 如需完整异步能力，另起终端启动 Redis 与 Celery：
> ```bash
> docker compose up -d redis mysql
> celery -A app.core.celery_app.celery_app worker -l info -c 4
> ```

---

## 二、目录结构

```
测试平台/
├── app/
│   ├── main.py                 # FastAPI 入口与路由注册
│   ├── core/                   # 配置、数据库、安全、Celery、统一响应
│   ├── models/                 # SQLAlchemy 模型（第4章表结构）
│   ├── schemas/                # Pydantic 请求/响应模型
│   ├── routers/                # 路由层：校验、鉴权、响应组装
│   ├── services/               # 业务服务与事务边界
│   ├── ai/
│   │   ├── prompts/            # 第7章内置提示词模板
│   │   ├── chains/             # LangChain 链
│   │   └── parsers/            # 结构化输出解析
│   ├── executors/              # 变量池、断言引擎、UI/接口执行器
│   ├── tasks/                  # Celery 异步任务
│   └── utils/                  # 文件解析与通用工具
├── static/{screenshots,uploads,reports}
├── migrations/                 # Alembic 迁移
├── tests/                      # 平台自身单元与接口测试
├── requirements.txt / .env.example / docker-compose.yml
└── run.py
```

## 三、关键设计约定

- 所有业务数据按 `project_id` 隔离，跨项目访问返回 403。
- 统一响应：`{"code": 0, "message": "ok", "data": {...}}`；分页含 `total/items/page/page_size`。
- 用例须评审通过（`review_status=approved`）才可执行。
- 单条用例异常不中断批次；结果为 `failed/blocked/error` 时依赖用例置 `blocked`。
- UI 断言置信度低于 `UI_ASSERT_CONFIDENCE_MIN` 时置 `pending_review`，不得默认判通过。
- 成功用例删除截图文件但保留 `step_screenshots` 记录并置 `is_deleted=1`；失败截图默认保留。
- 密钥、Token、密码加密存储并脱敏回显；日志与报告中打码。

## 四、验收对照

说明书第 10 章 A1–A22 验收项对应实现见 `tests/` 与 `docs/` 接口清单（`/docs` 自动生成）。

## 五、边界

本期不含性能压测、安全渗透与移动端测试；前端工程不在本期交付范围。
