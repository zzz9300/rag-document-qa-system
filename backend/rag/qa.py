import json

from backend import db
from backend.rag import llm, retriever


def _build_prompt(question, docs, metas, session_id):
    context = "\n\n".join(
        f"[资料{i + 1}] (《{m['source']}》第{m['page']}页)\n{d}"
        for i, (d, m) in enumerate(zip(docs, metas))
    )
    history_text = ""
    if session_id:
        history = db.get_history(session_id, limit=6)
        if history:
            history_text = "对话历史：\n" + "\n".join(
                f"{'用户' if h['role'] == 'user' else '助手'}: {h['content'][:300]}"
                for h in history
            ) + "\n\n"

    return f"""你是产品说明书问答助手。请只根据下面的资料回答问题，回答末尾用[资料N]标注依据。
资料中没有的内容就明确说"资料中未提及"，不要编造。可参考对话历史理解指代，但事实依据只能来自资料。

{history_text}资料：
{context}

问题：{question}"""


def _retrieve(question):
    q_vector = llm.embed_texts([question])[0]
    return retriever.hybrid_search(question, q_vector)


def answer_question(question, session_id=None):
    docs, metas = _retrieve(question)
    sources = [{"source": m["source"], "page": m["page"]} for m in metas]
    prompt = _build_prompt(question, docs, metas, session_id)
    answer = llm.chat(prompt)
    if session_id:
        db.add_message(session_id, "user", question)
        db.add_message(session_id, "assistant", answer, sources)
    return {"answer": answer, "sources": sources}


def answer_stream(question, session_id=None):
    """SSE生成器：先发sources，再逐段发delta，最后done"""
    docs, metas = _retrieve(question)
    sources = [{"source": m["source"], "page": m["page"]} for m in metas]
    yield f"data: {json.dumps({'type': 'sources', 'sources': sources}, ensure_ascii=False)}\n\n"

    prompt = _build_prompt(question, docs, metas, session_id)
    parts = []
    for delta in llm.chat_stream(prompt):
        parts.append(delta)
        yield f"data: {json.dumps({'type': 'delta', 'content': delta}, ensure_ascii=False)}\n\n"

    answer = "".join(parts)
    if session_id:
        db.add_message(session_id, "user", question)
        db.add_message(session_id, "assistant", answer, sources)
    yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"