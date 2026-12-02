"""Markdown -> DOCX / PDF conversion for the supported documentation subset."""
import io
import re
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table, TableStyle

_BOLD = re.compile(r"\*\*(.+?)\*\*")
_CODE = re.compile(r"`([^`]+)`")


def parse_blocks(md: str) -> list[tuple[str, object]]:
    blocks: list[tuple[str, object]] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip().startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            blocks.append(("code", "\n".join(buf)))
        elif ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1]):
            rows = [[c.strip() for c in ln.strip().strip("|").split("|")]]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            blocks.append(("table", rows))
            continue
        elif m := re.match(r"^(#{1,4})\s+(.*)", ln):
            blocks.append((f"h{len(m.group(1))}", m.group(2)))
        elif m := re.match(r"^\s*[-*]\s+(.*)", ln):
            blocks.append(("bullet", m.group(1)))
        elif m := re.match(r"^\s*\d+\.\s+(.*)", ln):
            blocks.append(("number", m.group(1)))
        elif ln.startswith(">"):
            blocks.append(("quote", ln.lstrip("> ")))
        elif ln.strip():
            blocks.append(("p", ln.strip()))
        i += 1
    return blocks


def _runs(text: str):
    """Yield (text, bold, code) runs."""
    pos = 0
    pat = re.compile(r"\*\*(.+?)\*\*|`([^`]+)`")
    for m in pat.finditer(text):
        if m.start() > pos:
            yield text[pos:m.start()], False, False
        yield (m.group(1) or m.group(2)), bool(m.group(1)), bool(m.group(2))
        pos = m.end()
    if pos < len(text):
        yield text[pos:], False, False


def to_docx(md: str) -> bytes:
    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)

    def add_runs(par, text):
        for t, b, c in _runs(text):
            r = par.add_run(t)
            r.bold = b
            if c:
                r.font.name = "Courier New"

    for kind, val in parse_blocks(md):
        if kind.startswith("h"):
            doc.add_heading(val, level=min(int(kind[1]), 4) if kind != "h1" else 0)
        elif kind == "bullet":
            add_runs(doc.add_paragraph(style="List Bullet"), val)
        elif kind == "number":
            add_runs(doc.add_paragraph(style="List Number"), val)
        elif kind == "quote":
            add_runs(doc.add_paragraph(style="Intense Quote"), val)
        elif kind == "code":
            p = doc.add_paragraph()
            r = p.add_run(val)
            r.font.name = "Courier New"
            r.font.size = Pt(8.5)
        elif kind == "table":
            rows = val
            cols = max(len(r) for r in rows)
            t = doc.add_table(rows=len(rows), cols=cols)
            t.style = "Table Grid"
            for ri, row in enumerate(rows):
                for ci in range(cols):
                    cell = t.cell(ri, ci)
                    cell.text = ""
                    add_runs(cell.paragraphs[0], row[ci] if ci < len(row) else "")
                    if ri == 0:
                        for r in cell.paragraphs[0].runs:
                            r.bold = True
            doc.add_paragraph()
        else:
            add_runs(doc.add_paragraph(), val)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _rl(text: str) -> str:
    out = escape(text)
    out = _BOLD.sub(r"<b>\1</b>", out)
    return _CODE.sub(r'<font face="Courier">\1</font>', out)


def to_pdf(md: str, title: str = "") -> bytes:
    ss = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=9.5, leading=13)
    small = ParagraphStyle("cell", parent=body, fontSize=8, leading=10)
    bullet = ParagraphStyle("bul", parent=body, leftIndent=14, bulletIndent=4)
    code = ParagraphStyle("code", parent=ss["Code"], fontSize=7.5, leading=9)
    story = []
    for kind, val in parse_blocks(md):
        if kind == "h1":
            story += [Paragraph(_rl(val), ss["Title"]), Spacer(1, 6)]
        elif kind in ("h2", "h3", "h4"):
            story += [Spacer(1, 6), Paragraph(_rl(val), ss["Heading" + str(int(kind[1]) - 1 if kind != "h2" else 1)] if kind != "h4" else ss["Heading3"])]
        elif kind == "bullet":
            story.append(Paragraph(_rl(val), bullet, bulletText="•"))
        elif kind == "number":
            story.append(Paragraph(_rl(val), bullet, bulletText="–"))
        elif kind == "quote":
            story.append(Paragraph("<i>" + _rl(val) + "</i>", body))
        elif kind == "code":
            story.append(Preformatted(val[:6000], code))
        elif kind == "table":
            cols = max(len(r) for r in val)
            data = [[Paragraph(_rl(r[c]) if c < len(r) else "", small) for c in range(cols)] for r in val]
            t = Table(data, repeatRows=1, colWidths=[(A4[0] - 4 * cm) / cols] * cols)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8ecf4")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story += [t, Spacer(1, 6)]
        else:
            story.append(Paragraph(_rl(val), body))
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm, title=title or "REQAI document").build(story)
    return buf.getvalue()
