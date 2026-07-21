# Agent Memory API

这是一个用于学习 AI Agent 后端记忆系统的 FastAPI 项目。

项目目标是实现一个可以保存、查询、更新、删除记忆的 API，并使用 SQLModel + SQLite 作为本地数据库。

## 当前能力

- 使用 FastAPI 创建 API 服务
- 使用 SQLModel 定义数据库模型
- 使用 SQLite 保存 Agent 记忆
- FastAPI 启动时自动创建数据库表
- 使用 pytest 编写自动化测试
- 每个测试使用独立临时数据库，避免测试互相污染
- 支持按 user_id 查询某个用户的记忆
- 支持按 category 查询某类记忆
- 支持同时按 user_id 和 category 组合筛选记忆

## 文件说明

```text
main.py        FastAPI 主程序，定义 API 路由
models.py      定义 Memory 数据模型
database.py    创建数据库连接、建表、提供 Session
test_main.py   自动化测试
requirements.txt  项目依赖
```

## API 列表

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | / | 健康检查 |
| POST | /memories | 创建一条记忆 |
| GET | /memories | 查询记忆列表，支持 user_id 和 category 筛选 |
| GET | /memories/{memory_id} | 查询单条记忆 |
| PUT | /memories/{memory_id} | 更新单条记忆 |
| DELETE | /memories/{memory_id} | 删除单条记忆 |

## 查询筛选示例

```text
GET /memories?user_id=frank
GET /memories?category=learning
GET /memories?user_id=frank&category=learning
```

当 Agent 准备回答用户问题时，可以先按用户和记忆分类查询相关长期记忆，再把查询结果作为上下文使用。

## 记忆数据格式

创建或更新记忆时，请求 JSON 示例：

```json
{
  "user_id": "frank",
  "content": "正在学习 Agent 记忆 API",
  "category": "learning"
}
```

返回数据示例：

```json
{
  "id": 1,
  "user_id": "frank",
  "content": "正在学习 Agent 记忆 API",
  "category": "learning",
  "created_at": "2026-07-10T10:00:00Z"
}
```

## 安装与运行

Windows 命令行：

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
fastapi dev main.py
```

启动后可以打开：

```text
http://127.0.0.1:8000/docs
```

## 运行测试

```bat
python -m pytest -q
```

当前测试结果：

```text
15 passed, 1 warning
```

其中 warning 来自 FastAPI/TestClient 依赖提示，当前阶段可以忽略。

## 本阶段学习重点

- API 路由如何对应不同 HTTP 方法
- POST / GET / PUT / DELETE 分别对应 CRUD
- SQLModel 如何同时定义 Python 对象和数据库表
- Session 如何执行数据库增删改查
- commit() 为什么用于保存数据库修改
- refresh() 为什么用于拿到数据库生成的 id
- HTTPException 如何返回 404 错误
- pytest fixture 如何隔离测试数据库

## 对 Agent 开发的意义

Agent 需要长期记忆时，必须有可靠的数据保存能力。本项目实现的是 Agent 记忆系统的后端基础：

```text
用户输入
  ↓
API 接收
  ↓
保存到 SQLite
  ↓
后续按 user_id 或 id 查询
  ↓
Agent 根据记忆做更个性化的回答
```

后续可以继续扩展：

- 按 user_id 查询某个用户的记忆
- 按 category 分类查询记忆
- 增加关键词搜索
- 接入大模型，让 Agent 自动决定何时保存记忆
- 接入向量数据库，实现语义记忆检索
