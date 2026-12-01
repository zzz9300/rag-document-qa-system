import os

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

question = "这设备支持蓝牙吗？？"

# 1. 问题向量化
resp = client.embeddings.create(model="text-embedding-v4", input=[question])
q_vector = resp.data[0].embedding

# 2. 检索最相关的3块（注意返回结构外面套了一层列表，取[0]）
db = chromadb.PersistentClient(path="data/chroma")
col = db.get_or_create_collection("manuals")
result = col.query(query_embeddings=[q_vector], n_results=3)
docs = result["documents"][0]
metas = result["metadatas"][0]

# 3. 拼装Prompt：编号引用块，方便模型标注来源
context = "\n\n".join(
    f"[资料{i + 1}] (第{m['page']}页)\n{d}" for i, (d, m) in enumerate(zip(docs, metas))
)

prompt = f"""你是产品说明书问答助手。请只根据下面的资料回答问题，回答末尾用[资料N]标注依据。
资料中没有的内容就明确说"资料中未提及"，不要编造。

资料：
{context}

问题：{question}"""

# 4. 调LLM生成回答
resp = client.chat.completions.create(
    model="qwen-plus",
    messages=[{"role": "user", "content": prompt}],
)
print("问题:", question)
print("\n回答:", resp.choices[0].message.content)
print("\n命中来源:", [f"第{m['page']}页" for m in metas])