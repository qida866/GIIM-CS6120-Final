"""Build the editable submission report's PDF; requires optional reportlab.

Usage: python scripts/cs6120_report_pdf.py REPORT.md REPORT.pdf
"""

from html import escape
from pathlib import Path
import re
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    PageBreak,
)


def inline(text):
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font name='Courier' size='7.7'>\1</font>", text)
    return re.sub(
        r"https?://[^\s<]+", lambda m: f'<link href="{m[0]}" color="#174a70">{m[0]}</link>', text
    )


def build(source: Path, output: Path):
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "BodyGIIM",
            fontName="Helvetica",
            fontSize=9.4,
            leading=13.5,
            spaceAfter=7,
            textColor=colors.HexColor("#263341"),
        )
    )
    styles.add(
        ParagraphStyle(
            "TitleGIIM",
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            spaceAfter=16,
            textColor=colors.HexColor("#123b59"),
        )
    )
    styles.add(
        ParagraphStyle(
            "SectionGIIM",
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=16,
            spaceBefore=13,
            spaceAfter=7,
            keepWithNext=True,
            textColor=colors.HexColor("#123b59"),
        )
    )
    styles.add(
        ParagraphStyle(
            "CellGIIM", parent=styles["BodyGIIM"], fontSize=8.3, leading=11, spaceAfter=0
        )
    )
    styles.add(ParagraphStyle("CaptionGIIM", parent=styles["BodyGIIM"], keepWithNext=True))
    flow = []
    lines = source.read_text().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("# "):
            flow.append(Paragraph(inline(line[2:]), styles["TitleGIIM"]))
            i += 1
        elif line.startswith("## "):
            if line.startswith("## 19."):
                flow.append(PageBreak())
            flow.append(Paragraph(inline(line[3:]), styles["SectionGIIM"]))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [x.strip() for x in lines[i].strip("|").split("|")]
                labels = {
                    "SAME_EVENT": "Same",
                    "FOLLOW_UP_EVENT": "Follow-up",
                    "UNRELATED_EVENT": "Unrelated",
                    "INVALID": "Invalid",
                }
                cells = [labels.get(c, c) for c in cells]
                if not all(re.fullmatch(r"[-: ]+", x) for x in cells):
                    rows.append([Paragraph(inline(x), styles["CellGIIM"]) for x in cells])
                i += 1
            widths = (
                [3.9 * inch, 2.2 * inch]
                if len(rows[0]) == 2
                else [1.1 * inch, 0.78 * inch, 1.72 * inch, 1.3 * inch, 1.2 * inch]
            )
            t = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e3edf3")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f5f8fa")],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#89a2b4")),
                        ("LEFTPADDING", (0, 0), (-1, -1), 7),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ]
                )
            )
            flow.append(KeepTogether([t, Spacer(1, 10)]))
        else:
            block = [line]
            i += 1
            while (
                i < len(lines)
                and lines[i].strip()
                and not lines[i].startswith(("#", "|", "- "))
                and not re.match(r"^\d+\. ", lines[i])
            ):
                block.append(lines[i])
                i += 1
            flow.append(
                Paragraph(
                    inline(" ".join(block)),
                    styles["CaptionGIIM"]
                    if len(block) == 1 and line.startswith("**") and line.endswith("**")
                    else styles["BodyGIIM"],
                )
            )

    def decorate(canvas, doc):
        canvas.saveState()
        width, height = A4
        canvas.setStrokeColor(colors.HexColor("#b7c6cf"))
        canvas.line(54, height - 35, width - 54, height - 35)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#567183"))
        canvas.drawString(54, height - 27, "GIIM / CS6120 / December 7, 2026")
        canvas.drawString(54, 30, "Measured evidence; see dated evaluation status in the report.")
        canvas.drawRightString(width - 54, 30, str(doc.page))
        canvas.restoreState()

    SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=54,
        leftMargin=54,
        topMargin=50,
        bottomMargin=48,
        title="GIIM CS6120 Final Project Report",
        author="Qida Wang, Dongbi Jin, Junnan Ye",
    ).build(flow, onFirstPage=decorate, onLaterPages=decorate)
    print(output)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
