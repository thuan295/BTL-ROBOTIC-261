"""Xuất docs/HUONG_DAN_SU_DUNG.md thành docs/HUONG_DAN_SU_DUNG.docx (python-docx).

Hỗ trợ tập con Markdown dùng trong tài liệu: tiêu đề, đoạn văn, **đậm**, `code`, danh sách (- / 1.),
bảng (| ... |), khối code (```), hình ảnh ![...](...), trích dẫn (>), đường kẻ (---).
Chạy:  .venv\\Scripts\\python tools\\build_docx.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "HUONG_DAN_SU_DUNG.md"
DST = ROOT / "docs" / "HUONG_DAN_SU_DUNG.docx"

BODY_FONT = "Times New Roman"
CODE_FONT = "Consolas"


def set_font(run, name=BODY_FONT, size=None, bold=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_inline(par, text, size=12):
    """Thêm văn bản có **đậm** và `code` vào đoạn."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            set_font(par.add_run(part[2:-2]), size=size, bold=True)
        elif part.startswith("`") and part.endswith("`"):
            set_font(par.add_run(part[1:-1]), CODE_FONT, size - 1.5, color=(0x1F, 0x4E, 0x9C))
        else:
            set_font(par.add_run(part), size=size)


def shade(cell, hex_color):
    tcpr = cell._element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def add_table(doc, rows):
    header = rows[0]
    body = [r for r in rows[1:] if not all(re.fullmatch(r":?-{3,}:?", c.strip()) for c in r)]
    ncol = len(header)
    t = doc.add_table(rows=1 + len(body), cols=ncol)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(header):
        c = t.rows[0].cells[j]
        c.text = ""
        add_inline(c.paragraphs[0], h.strip(), 10.5)
        for r in c.paragraphs[0].runs:
            r.bold = True
        shade(c, "DCE6F1")
    for i, row in enumerate(body, start=1):
        for j in range(ncol):
            c = t.rows[i].cells[j]
            c.text = ""
            add_inline(c.paragraphs[0], row[j].strip() if j < len(row) else "", 10.5)
    doc.add_paragraph()


def add_code(doc, lines):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    c = t.rows[0].cells[0]
    shade(c, "F3F5F7")
    p = c.paragraphs[0]
    for i, l in enumerate(lines):
        run = p.add_run(l)
        set_font(run, CODE_FONT, 9)
        if i < len(lines) - 1:
            run.add_break()
    doc.add_paragraph()


def build():
    md = SRC.read_text(encoding="utf-8").splitlines()
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = Cm(2.5)
    sec.right_margin = Cm(2.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)

    i = 0
    first_title = True
    while i < len(md):
        line = md[i]
        s = line.strip()
        if s.startswith("```"):
            block = []
            i += 1
            while i < len(md) and not md[i].strip().startswith("```"):
                block.append(md[i])
                i += 1
            add_code(doc, block)
        elif s.startswith("|"):
            rows = []
            while i < len(md) and md[i].strip().startswith("|"):
                rows.append([c for c in md[i].strip().strip("|").split("|")])
                i += 1
            add_table(doc, rows)
            continue
        elif s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            text = s[level:].strip()
            if first_title and level == 1:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(p.add_run(text), size=18, bold=True, color=(0x1F, 0x4E, 0x9C))
                first_title = False
            else:
                h = doc.add_heading(level=min(level, 3))
                set_font(h.add_run(text), size={1: 16, 2: 14, 3: 13}.get(level, 12), bold=True, color=(0x1F, 0x4E, 0x9C))
        elif m := re.match(r"!\[(.*?)\]\((.*?)\)", s):
            img = (SRC.parent / m.group(2)).resolve()
            if img.exists():
                doc.add_picture(str(img), width=Cm(16))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_font(cap.add_run(m.group(1)), size=10.5, color=(0x55, 0x55, 0x55))
                cap.runs[0].italic = True
        elif s.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            add_inline(p, s.lstrip("> ").strip(), 11.5)
        elif s == "---":
            pass
        elif m := re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line):
            indent = len(m.group(1)) // 2
            numbered = m.group(2)[0].isdigit()
            style = "List Number" if numbered and indent == 0 else ("List Bullet 2" if indent else "List Bullet")
            if numbered and indent:
                style = "List Number 2"
            p = doc.add_paragraph(style=style)
            add_inline(p, m.group(3))
        elif s:
            # gộp các dòng liên tiếp của cùng đoạn văn
            para = [s]
            while i + 1 < len(md) and md[i + 1].strip() and not re.match(r"^\s*([-*>|#!]|\d+\.|```)", md[i + 1]) \
                    and md[i + 1].strip() != "---":
                i += 1
                para.append(md[i].strip())
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            add_inline(p, " ".join(para))
        i += 1
    doc.save(DST)
    print(f"Đã tạo {DST.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(build())
