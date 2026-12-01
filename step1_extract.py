import pymupdf


def split_text(text, chunk_size=500, overlap=100):
    """把长文本切成小块，相邻块之间重叠 overlap 个字"""
    chunks = []
    start = 0
    step = chunk_size - overlap        # 每轮起点只前移400，而不是500
    while start < len(text):
        chunk = text[start : start + chunk_size]
        if chunk.strip():              # 跳过纯空白的块
            chunks.append(chunk)
        start += step
    return chunks


def extract_pages(pdf_path):
    """提取PDF所有页，返回 [(页码, 文字), ...]"""
    doc = pymupdf.open(pdf_path)
    return [(i + 1, page.get_text()) for i, page in enumerate(doc)]


if __name__ == "__main__":
    pages = extract_pages("pdf文档/doc/hak180使用说明书.pdf")
    print(f"总页数: {len(pages)}")

    page_num, page_text = pages[1]
    chunks = split_text(page_text)
    print(f"第{page_num}页共 {len(page_text)} 字，切成 {len(chunks)} 块\n")

    for idx, c in enumerate(chunks):
        print(f"--- 块{idx} ({len(c)}字) ---")
        print(c[:50])