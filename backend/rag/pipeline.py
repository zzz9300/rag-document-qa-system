from backend import db
from backend.rag import llm, parsing, retriever, store


def ingest_pdf(pdf_path, source):
    """解析PDF→切块→向量化→入库，全程更新文档状态"""
    db.set_document_status(source, "processing")
    try:
        chunks, metadatas, ids = [], [], []
        for page_num, page_text in parsing.parse_pdf(pdf_path):
            for ci, chunk in enumerate(parsing.split_text(page_text)):
                chunks.append(chunk)
                metadatas.append({"page": page_num, "source": source})
                ids.append(f"{source}_p{page_num}_c{ci}")

        if not chunks:
            raise ValueError("未能从PDF提取到任何文字")

        store.delete_by_source(source)
        vectors = llm.embed_texts(chunks)
        store.add_chunks(ids, vectors, chunks, metadatas)
        retriever.rebuild()
        db.set_document_status(source, "done", chunks=len(chunks))
        return len(chunks)
    except Exception as e:
        db.set_document_status(source, "failed", error=str(e)[:500])
        raise