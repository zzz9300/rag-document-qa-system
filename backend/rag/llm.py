import os

import requests
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

EMBED_MODEL = "text-embedding-v4"
CHAT_MODEL = "qwen-plus"


def embed_texts(texts):
    """批量向量化，内部处理每批10条的接口限制"""
    all_vectors = []
    for start in range(0, len(texts), 10):
        batch = texts[start : start + 10]
        resp = client.embeddings.create(model=EMBED_MODEL, input=batch)
        all_vectors.extend(item.embedding for item in resp.data)
    return all_vectors


def chat(prompt):
    """单轮对话，返回回答文本"""
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content


def chat_stream(prompt):
    """流式对话，逐段yield回答文本"""
    stream = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
    )
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def rerank(query, documents, top_n=5):
    """gte-rerank-v2 重排序，返回按相关性排序的下标列表；失败返回None"""
    try:
        resp = requests.post(
            "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank",
            headers={"Authorization": f"Bearer {os.getenv('DASHSCOPE_API_KEY')}"},
            json={
                "model": "gte-rerank-v2",
                "input": {"query": query, "documents": documents},
                "parameters": {"return_documents": False, "top_n": top_n},
            },
            timeout=30,
        )
        resp.raise_for_status()
        return [r["index"] for r in resp.json()["output"]["results"]]
    except Exception:
        return None