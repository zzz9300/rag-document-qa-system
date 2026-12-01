import chromadb

db = chromadb.PersistentClient(path="data/chroma")
col = db.get_or_create_collection("manuals")


def add_chunks(ids, vectors, texts, metadatas):
    """入库一批文本块，id相同则覆盖旧数据"""
    col.add(ids=ids, embeddings=vectors, documents=texts, metadatas=metadatas)


def search(q_vector, n=3):
    """向量检索，返回 (ids, 原文列表, 元数据列表)"""
    result = col.query(query_embeddings=[q_vector], n_results=n)
    return result["ids"][0], result["documents"][0], result["metadatas"][0]


def delete_by_source(source):
    col.delete(where={"source": source})


def get_all():
    return col.get(include=["documents", "metadatas"])


def count():
    return col.count()