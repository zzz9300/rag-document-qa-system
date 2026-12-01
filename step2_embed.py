import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()                                # 把 .env 里的变量加载进环境
client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)
resp = client.embeddings.create(
    model="text-embedding-v4",
    input=["怎么恢复出厂设置", "如何把设备重置到初始状态", "今天天气真不错"],
)
vectors = [item.embedding for item in resp.data]   # 每个元素是1024个浮点数的列表
print(len(vectors), len(vectors[0]))               # 期望 3 1024

import numpy as np


def cosine_sim(a, b):
    a, b = np.array(a), np.array(b)
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


print("重置 vs 重置:", cosine_sim(vectors[0], vectors[1]))
print("重置 vs 天气:", cosine_sim(vectors[0], vectors[2]))