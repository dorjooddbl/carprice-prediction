"""Тайланг PDF болгож, агуулга / зураг / хүснэгтийн жагсаалтын хуудасны дугаарыг бөглөнө (macOS).

Алхамууд: make_report.py → Pages-ээр PDF → PDFKit-ээр хуудас бүрийн текст уншиж гарчиг, зураг, хүснэгт
аль хуудсанд байгааг олох → make_report.py --pages → дахин PDF.

    python reports/export_pdf.py                       # reports/Тайлан_Машины_үнэ_таамаглал.pdf
    python reports/export_pdf.py --out ~/Desktop/x.pdf
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCX = ROOT / "reports" / "Тайлан_Машины_үнэ_таамаглал.docx"
JXA = """ObjC.import('PDFKit');
function run(argv) {
  const d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(argv[0])); const out = [];
  for (let i = 0; i < d.pageCount; i++) { const s = d.pageAtIndex(i).string; out.push(s.isNil() ? "" : s.js); }
  return JSON.stringify(out);
}"""


def make_report(*args):
    subprocess.run([sys.executable, str(ROOT / "reports" / "make_report.py"), *args], check=True)


def to_pdf(docx, pdf):
    pdf.unlink(missing_ok=True)
    script = f'''tell application "Pages"
  set d to open (POSIX file "{docx}")
  delay 5
  export d to (POSIX file "{pdf}") as PDF
  close d saving no
end tell'''
    for attempt in range(3):  # Pages заримдаа нээх үедээ унадаг — дахин оролдоно
        subprocess.run(["open", "-a", "Pages"]); time.sleep(8)  # урьдчилан эхлүүлэхгүй бол унадаг
        if subprocess.run(["osascript", "-e", script]).returncode == 0 and pdf.exists():
            return
        subprocess.run(["pkill", "-x", "Pages"]); time.sleep(3)
    raise RuntimeError("Pages PDF гаргаж чадсангүй")


def page_texts(pdf, tmp):
    js = Path(tmp) / "pdftext.js"
    js.write_text(JXA, encoding="utf-8")
    out = subprocess.run(["osascript", "-l", "JavaScript", str(js), str(pdf)], capture_output=True, text=True,
                         check=True).stdout
    return [re.sub(r"\s+", " ", t) for t in json.loads(out)]


def find_pages(texts, entries):
    norm = lambda s: re.sub(r"\s+", "", s)  # noqa: E731  (PDFKit цэгийн өмнө зай оруулдаг)
    last_tbl = entries["tbl"][-1][2]
    start = next(i for i, t in enumerate(texts) if norm(last_tbl) in norm(t))  # жагсаалтын сүүлийн хуудаснаас
    pages, missing = {}, []
    for kind in ("main", "fig", "tbl"):
        cur = start
        for _, text, key in entries[kind]:
            needle = norm(text if kind == "main" else key)
            hit = next((i for i in range(cur, len(texts)) if needle in norm(texts[i])), None)
            if hit is None:
                missing.append(key)
                continue
            pages[key], cur = hit + 1, hit
    return pages, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DOCX.with_suffix(".pdf"))
    a = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        ent, pg = Path(tmp) / "entries.json", Path(tmp) / "pages.json"
        make_report("--entries", str(ent))
        to_pdf(DOCX, a.out)
        entries = json.loads(ent.read_text(encoding="utf-8"))
        pages, missing = find_pages(page_texts(a.out, tmp), entries)
        if missing:
            print("Хуудас олдоогүй:", missing)
        pg.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
        make_report("--pages", str(pg))
        to_pdf(DOCX, a.out)
        n = len(page_texts(a.out, tmp))
    print(f"PDF: {a.out} ({n} хуудас)")


if __name__ == "__main__":
    main()
