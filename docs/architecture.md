# 工业机床日志翻译系统 — 架构分析报告

## 1. 系统概述

本系统是一个基于 RAG（检索增强生成）的工业机床日志翻译工具。用户输入英文机床日志，系统通过向量语义检索匹配知识库中的已知故障，并调用 DeepSeek LLM 将日志翻译为中文，同时附上针对性的维修建议。

## 2. 架构图

```mermaid
graph TB
    subgraph User["用户层"]
        Browser["浏览器"]
    end

    subgraph Streamlit["Streamlit 前端"]
        MainPage["streamlit_app.py<br/>日志翻译主页面"]
        AdminPage["pages/admin.py<br/>知识库管理后台"]
    end

    subgraph Core["核心模块 core/"]
        VectorStore["vector_store.py<br/>ChromaDB 向量存储"]
        APIClient["api_client.py<br/>DeepSeek API 调用"]
        PromptBuilder["prompt_builder.py<br/>Prompt 构建"]
    end

    subgraph Data["数据层 data/"]
        ChromaDB["chroma_db/<br/>向量持久化存储"]
        KBJson["knowledge_base.json<br/>种子数据"]
        RawLogs["raw_logs.txt<br/>示例日志"]
    end

    subgraph External["外部服务"]
        DeepSeek["DeepSeek API<br/>LLM 翻译"]
    end

    Browser --> MainPage
    Browser --> AdminPage
    MainPage --> VectorStore
    MainPage --> PromptBuilder
    MainPage --> APIClient
    AdminPage --> VectorStore
    VectorStore --> ChromaDB
    VectorStore --> KBJson
    APIClient --> DeepSeek
```

## 3. 模块设计说明

### 3.1 前端层（Streamlit）

| 页面 | 文件 | 职责 |
|------|------|------|
| 日志翻译 | `streamlit_app.py` | 日志输入、翻译结果展示、知识库匹配展示 |
| 知识库管理 | `pages/admin.py` | 浏览/新增/批量导入知识条目 |

Streamlit 多页面通过 `pages/` 目录自动注册，无需手动路由。ChromaDB 客户端通过 `@st.cache_resource` 缓存，避免重复初始化。

### 3.2 核心模块（core/）

#### `vector_store.py` — 向量存储

- 使用 ChromaDB `PersistentClient`，数据持久化到 `data/chroma_db/`
- 嵌入模型：ChromaDB 默认的 `all-MiniLM-L6-v2`（Sentence Transformers）
- 首次运行自动从 `knowledge_base.json` 导入种子数据
- 每条文档格式：`"{error_code} {phenomenon} {keywords拼接}"`
- metadata 存储完整字段：error_code, phenomenon, solution, severity, line

核心接口：
- `init_collection(client)` — 初始化/获取集合
- `search(query, n, client)` — 语义检索 top-n
- `add_entry(entry, client)` — 新增/更新条目
- `get_all(client)` — 获取全部条目

#### `api_client.py` — API 调用

- 通过 subprocess 调用 curl 访问 DeepSeek API
- 保持与原 Flask 版本一致的调用方式，确保兼容性

#### `prompt_builder.py` — Prompt 构建

- 根据知识库匹配结果动态构建 system prompt
- 有匹配时注入解决方案，要求模型附上「建议操作」

### 3.3 数据层（data/）

| 文件/目录 | 说明 |
|-----------|------|
| `knowledge_base.json` | 种子知识库（10 条故障记录） |
| `raw_logs.txt` | 示例日志（10 行） |
| `chroma_db/` | ChromaDB 向量持久化存储（自动生成） |

## 4. 数据流

```
用户输入日志
    ↓
向量检索 (ChromaDB) → 返回 top-3 匹配
    ↓
Prompt 构建 → 注入匹配的解决方案
    ↓
DeepSeek API → 返回中文翻译 + 建议操作
    ↓
Streamlit 展示翻译结果 + 匹配详情
```

## 5. 相比旧版的改进

| 维度 | 旧版 (Flask) | 新版 (Streamlit + ChromaDB) |
|------|-------------|---------------------------|
| 前端 | 手写 HTML/JS | Streamlit 组件化 |
| 检索 | 正则 + 关键词匹配 | 向量语义检索 |
| 知识库管理 | 手动编辑 JSON | Web 后台（浏览/新增/批量导入） |
| 扩展性 | 新增条目需改 JSON 并重启 | 实时新增，无需重启 |
| 匹配能力 | 仅精确匹配错误码和关键词 | 语义相似度匹配，支持模糊查询 |

## 6. 部署与运行

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

系统启动后自动初始化 ChromaDB 并导入种子数据，访问浏览器即可使用。
