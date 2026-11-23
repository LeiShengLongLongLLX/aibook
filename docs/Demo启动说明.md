# Demo 启动说明

## 一键 Docker Compose（推荐，可直接搬到 Linux）

前置：安装 [Docker Desktop](https://www.docker.com/products/docker-desktop/)（Windows 请打开 WSL2）。

```bash
cd aibook
copy .env.example .env   # Linux/macOS: cp .env.example .env
docker compose -f deploy/docker-compose.yml up -d --build
```

打开：

- 网页：http://localhost:8080
- API 文档：http://localhost:8000/docs

演示账号：`E001` / `E002` / `A001`，密码均为 `123456`。

## 本机无 Docker 时（SQLite 快速验证）

```bash
cd aibook
python -m venv .venv
.venv\Scripts\activate          # Linux: source .venv/bin/activate
pip install -r app/requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

另开终端：

```bash
cd aibook/web
npm install
npm run dev
```

打开 http://localhost:5173

## 跑通闭环怎么测

1. 用 `E001` 登录
2. 在「助手」发送：`帮我约明天下午，8个人，要投影，大概一小时`
3. 点推荐卡片「就这间」→ 确认提交
4. 在「我的预约」看到记录
5. 再用 `E002` 登录，订同一间同一时段，应提示冲突

## 评测脚本

```bash
cd aibook
python evals/run_evals.py
```
