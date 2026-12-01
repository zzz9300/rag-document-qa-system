"""批量导入 pdf文档/doc/ 下所有PDF，走服务器API逐个入库"""
import time
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
DOC_DIR = Path("pdf文档/doc")


def wait_done(filename, timeout=1800):
    start = time.time()
    while time.time() - start < timeout:
        docs = requests.get(f"{BASE}/documents", timeout=10).json()
        for d in docs:
            if d["filename"] == filename:
                if d["status"] == "done":
                    return True, d["chunks"]
                if d["status"] == "failed":
                    return False, d["error"]
        time.sleep(5)
    return False, "超时"


def main():
    pdfs = sorted(DOC_DIR.glob("*.pdf"))
    print(f"共 {len(pdfs)} 个PDF待导入")
    ok = fail = 0
    for i, pdf in enumerate(pdfs, 1):
        with open(pdf, "rb") as f:
            r = requests.post(f"{BASE}/documents", files={"file": (pdf.name, f)}, timeout=60)
        if r.status_code != 200:
            print(f"[{i}/{len(pdfs)}] {pdf.name} 上传失败: {r.text[:100]}")
            fail += 1
            continue
        success, info = wait_done(pdf.name)
        if success:
            ok += 1
            print(f"[{i}/{len(pdfs)}] ✓ {pdf.name} ({info}块)")
        else:
            fail += 1
            print(f"[{i}/{len(pdfs)}] ✗ {pdf.name}: {info}")
    print(f"完成: 成功{ok} 失败{fail}")


if __name__ == "__main__":
    main()