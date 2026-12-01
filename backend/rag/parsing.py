import json
import os
import subprocess
import sys
from pathlib import Path

import pymupdf


def extract_pages(pdf_path):
    """提取PDF所有页，返回 [(页码, 文字), ...]"""
    doc = pymupdf.open(pdf_path)
    return [(i + 1, page.get_text()) for i, page in enumerate(doc)]


def _mineru_exe():
    exe = Path(sys.executable).parent / "mineru.exe"
    return exe if exe.exists() else None


def parse_pdf(pdf_path):
    """优先MinerU（OCR/公式/表格），不可用时回退PyMuPDF"""
    exe = _mineru_exe()
    if exe:
        try:
            return _parse_with_mineru(pdf_path, exe)
        except Exception:
            pass
    pages = extract_pages(pdf_path)
    if not any(text.strip() for _, text in pages):
        raise ValueError("该PDF疑似扫描件且MinerU不可用，无法提取文字")
    return pages


def _parse_with_mineru(pdf_path, exe):
    out_dir = Path("data/mineru_out") / Path(pdf_path).stem
    env = {**os.environ, "MINERU_MODEL_SOURCE": "modelscope"}
    subprocess.run(
        [str(exe), "-p", str(pdf_path), "-o", str(out_dir), "-b", "pipeline"],
        env=env, capture_output=True, timeout=1800, check=True,
    )
    lists = list(out_dir.glob("**/*content_list.json"))
    if not lists:
        raise RuntimeError("MinerU未产出content_list.json")
    blocks = json.loads(lists[0].read_text(encoding="utf-8"))

    pages = {}
    for b in blocks:
        text = b.get("text") or b.get("table_body") or ""
        if b.get("type") == "image" and b.get("image_caption"):
            text = " ".join(b["image_caption"])
        if text.strip():
            pages.setdefault(b.get("page_idx", 0) + 1, []).append(text)
    if not pages:
        raise RuntimeError("MinerU解析结果为空")
    return [(p, "\n".join(pages[p])) for p in sorted(pages)]


def split_text(text, chunk_size=500, overlap=100):
    """把长文本切成小块，相邻块之间重叠 overlap 个字"""
    chunks = []
    start = 0
    step = chunk_size - overlap
    while start < len(text):
        chunk = text[start : start + chunk_size]
        if chunk.strip():
            chunks.append(chunk)
        start += step
    return chunks