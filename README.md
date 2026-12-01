# 基于 RAG 的文档智能问答系统

针对设备用户手册场景的检索增强生成（RAG）问答系统：上传 PDF 自动解析入库，用自然语言提问，系统检索手册原文并生成**带页码引用**的答案，支持多轮对话与流式输出。已导入 27 份设备手册（1000+ 文本块）实测验证。

## 功能特性

- **PDF 自动入库**：MinerU 解析（支持扫描件 OCR / 表格 / 公式），PyMuPDF 兜底；后台异步处理，前端实时显示状态
- **混合检索**：向量语义检索 + BM25 关键词检索双路召回，RRF 融合排序，gte-rerank-v2 精排
- **防幻觉**：Prompt 约束"只根据资料回答、未提及不编造"，答案强制标注 `[资料N]` 引用，可溯源到具体页码
- **多轮对话**：基于 session 的上下文记忆，支持指代追问（如"那测量电压呢？"）
- **流式输出**：SSE 逐字返回，先展示引用来源再输出生成内容
- **文档管理**：上传 / 状态查看 / 删除（同步清理向量库与索引）

## 系统架构

```mermaid
flowchart LR
    subgraph 入库流程
        A[PDF 上传] --> B[MinerU 解析<br/>PyMuPDF 兜底]
        B --> C[切块<br/>500字/重叠100]
        C --> D[text-embedding-v4<br/>向量化]
        D --> E[(ChromaDB)]
    end
    subgraph 问答流程
        Q[用户提问] --> V[向量检索 Top10]
        Q --> K[BM25 检索 Top10]
        E --> V
        V --> R[RRF 融合]
        K --> R
        R --> RR[gte-rerank-v2 精排]
        RR --> P[Prompt 组装<br/>资料+历史+防幻觉规则]
        P --> L[qwen-plus]
        L --> S[SSE 流式输出<br/>答案+引用页码]
    end
```

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12 · FastAPI · SQLite（文档状态/会话历史） |
| 前端 | Vue 3 · Vite（构建后由 FastAPI 托管） |
| 文档解析 | MinerU（首选，含 OCR）· PyMuPDF（兜底） |
| 向量库 | ChromaDB（嵌入式持久化） |
| 检索 | jieba 分词 + BM25 · 向量检索 · RRF 融合 · gte-rerank-v2 |
| 大模型 | 通义千问 qwen-plus · text-embedding-v4（阿里云百炼，OpenAI 兼容接口） |

## 快速开始

### 1. 后端依赖

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install fastapi uvicorn openai chromadb pymupdf jieba rank-bm25 python-dotenv requests python-multipart numpy
pip install mineru              # 可选：扫描件/表格解析需要，模型较大
```

### 2. 配置 API Key

复制根目录的 `.env.example` 为 `.env`，填入你自己的 Key（`.env` 已被 gitignore，不会提交）：

```
DASHSCOPE_API_KEY=你的百炼APIKey
```

Key 在[阿里云百炼控制台](https://bailian.console.aliyun.com/)获取。

### 3. 构建前端

```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. 启动

```bash
python run.py
```

浏览器打开 http://127.0.0.1:8000 ，上传 PDF 后即可提问。

> 批量入库：把手册放入 `pdf文档/doc/`，运行 `python batch_import.py` 通过 API 依次上传。

## 项目结构

```
backend/
  main.py            # FastAPI 路由 + 静态托管
  db.py              # SQLite：文档状态、会话历史
  rag/
    parsing.py       # PDF 解析（MinerU / PyMuPDF）+ 切块
    llm.py           # 百炼接口：embedding / chat / 流式 / rerank
    store.py         # Chroma 向量库读写
    retriever.py     # BM25 + 向量混合检索，RRF 融合
    pipeline.py      # 入库流水线
    qa.py            # Prompt 组装、防幻觉规则、SSE 问答
frontend/            # Vue3 前端（问答面板 + 文档管理）
run.py               # 启动入口
batch_import.py      # 批量入库脚本
step1~4_*.py         # 学习过程脚本：提取→向量化→入库→问答
```

## 已知约束

- Chroma 为嵌入式单进程模式，向量库写入只能由服务进程完成
- MinerU 纯 CPU 解析较慢（分钟级/份），失败时自动降级 PyMuPDF（扫描件降级后无法提取文字）
- Windows 下若环境变量 `NO_PROXY` 含 `[::1]` 会导致 httpx 崩溃，`run.py` 已在启动时覆盖处理