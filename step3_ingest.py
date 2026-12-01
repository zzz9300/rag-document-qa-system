import os

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

from step1_extract import extract_pages, split_text

load_dotenv()
client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

PDF_PATH = "pdf文档/doc/hak180使用说明书.pdf"
SOURCE = "hak180使用说明书"

# 1. 提取 → 切分，三个平行列表：原文 / 元数据 / 唯一ID
chunks, metadatas, ids = [], [], []
for page_num, page_text in extract_pages(PDF_PATH):
    for ci, chunk in enumerate(split_text(page_text)):
        chunks.append(chunk)
        metadatas.append({"page": page_num, "source": SOURCE})
        ids.append(f"{SOURCE}_p{page_num}_c{ci}")

print(f"共切出 {len(chunks)} 块")

# 2. 分批向量化（通义接口单次上限10条，步长=10，无重叠）
all_vectors = []
for start in range(0, len(chunks), 10):
    batch = chunks[start : start + 10]
    resp = client.embeddings.create(model="text-embedding-v4", input=batch)
    all_vectors.extend(item.embedding for item in resp.data)
    print(f"已向量化 {min(start + 10, len(chunks))}/{len(chunks)}")

# 3. 入库（ids相同会覆盖旧数据，重复运行不会产生重复块）
db = chromadb.PersistentClient(path="data/chroma")
col = db.get_or_create_collection("manuals")
col.add(ids=ids, embeddings=all_vectors, documents=chunks, metadatas=metadatas)

print(f"入库完成，库中共 {col.count()} 块")