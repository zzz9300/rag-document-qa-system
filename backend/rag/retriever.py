import jieba
from rank_bm25 import BM25Okapi

from backend.rag import llm, store

_ids, _docs, _metas, _bm25 = [], [], [], None


def rebuild():
    """从向量库全量重建BM25索引（入库/删除后调用）"""
    global _ids, _docs, _metas, _bm25
    r = store.get_all()
    _ids, _docs, _metas = r["ids"], r["documents"], r["metadatas"]
    _bm25 = BM25Okapi([list(jieba.cut(d)) for d in _docs]) if _docs else None


def hybrid_search(question, q_vector, final_k=5):
    """向量+BM25双路检索 → RRF融合 → rerank重排，返回 (原文, 元数据)"""
    if not _docs:
        return [], []

    vec_ids, _, _ = store.search(q_vector, n=10)

    scores = _bm25.get_scores(list(jieba.cut(question)))
    bm25_top = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:10]
    bm25_ids = [_ids[i] for i in bm25_top]

    # RRF: 每路按名次给分 1/(60+rank)，两路相加
    fused = {}
    for rank_list in (vec_ids, bm25_ids):
        for rank, cid in enumerate(rank_list):
            fused[cid] = fused.get(cid, 0) + 1 / (60 + rank)

    candidates = sorted(fused, key=fused.get, reverse=True)[:15]
    idx_map = {cid: i for i, cid in enumerate(_ids)}
    cand_docs = [_docs[idx_map[cid]] for cid in candidates]
    cand_metas = [_metas[idx_map[cid]] for cid in candidates]

    order = llm.rerank(question, cand_docs, top_n=final_k)
    if order is None:
        order = list(range(min(final_k, len(candidates))))

    return [cand_docs[i] for i in order], [cand_metas[i] for i in order]