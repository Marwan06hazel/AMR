"""Shared ReportLab styles and helpers for the project documents."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, PageBreak, Paragraph, Preformatted, Spacer, Table, TableStyle

GREEN = colors.HexColor("#126b57")
INK = colors.HexColor("#191919")
INK2 = colors.HexColor("#555555")
SOFT = colors.HexColor("#f3f6f5")
LINE = colors.HexColor("#d9e2df")
WARN_BG, WARN = colors.HexColor("#fff6e6"), colors.HexColor("#b26b00")
OK_BG = colors.HexColor("#eaf6ee")

_ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=_ss["Normal"], fontName="Helvetica", fontSize=10, leading=14.5,
                      textColor=INK, spaceAfter=6)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11.5, textColor=INK2, spaceAfter=3)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.4, leading=11, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold")
HEAD = ParagraphStyle("headcell", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
H1 = ParagraphStyle("h1", parent=BODY, fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=GREEN,
                    spaceBefore=4, spaceAfter=10, keepWithNext=1)
H2 = ParagraphStyle("h2", parent=BODY, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=GREEN,
                    spaceBefore=10, spaceAfter=5, keepWithNext=1)
H3 = ParagraphStyle("h3", parent=BODY, fontName="Helvetica-Bold", fontSize=10.5, leading=14, spaceBefore=6,
                    spaceAfter=3, keepWithNext=1)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
CODE = ParagraphStyle("code", parent=BODY, fontName="Courier", fontSize=7.9, leading=10, backColor=SOFT,
                      borderColor=LINE, borderWidth=0.6, borderPadding=6, leftIndent=6, rightIndent=6,
                      spaceBefore=4, spaceAfter=10)
CAP = ParagraphStyle("cap", parent=SMALL, alignment=TA_CENTER, spaceAfter=10)
FRAME_W = 16.6


class Doc:
    def __init__(self):
        self.story = []

    def p(self, text, style=BODY):
        self.story.append(Paragraph(text, style))

    def h1(self, text, new_page=True):
        if new_page:
            while self.story and isinstance(self.story[-1], Spacer):
                self.story.pop()      # a trailing spacer can spill onto an empty page
            self.story.append(PageBreak())
        self.story.append(Paragraph(text, H1))

    def h2(self, text):
        self.story.append(Paragraph(text, H2))

    def h3(self, text):
        self.story.append(Paragraph(text, H3))

    def bullets(self, items):
        for it in items:
            self.story.append(Paragraph(it, BUL, bulletText="•"))

    def code(self, text):
        self.story.append(Preformatted(text.strip("\n"), CODE))

    def space(self, h=8):
        self.story.append(Spacer(1, h))

    def fig(self, path, width_cm, caption, heading=None):
        path = Path(path)
        if not path.exists():
            self.p(f"[missing figure: {path.name}]", SMALL)
            return
        img = Image(str(path))
        ratio = img.imageHeight / img.imageWidth
        img.drawWidth = width_cm * cm
        img.drawHeight = width_cm * cm * ratio
        max_h = 21 * cm
        if img.drawHeight > max_h:
            img.drawHeight, img.drawWidth = max_h, max_h / ratio
        parts = ([Paragraph(heading, H2)] if heading else []) + [img, Paragraph(caption, CAP)]
        self.story.append(KeepTogether(parts))

    def box(self, title, text, bg=WARN_BG, edge=WARN):
        t = Table([[Paragraph(f"<b>{title}</b><br/>{text}", CELL)]], colWidths=[FRAME_W * cm])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                               ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                               ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        self.story.append(t)
        self.space()

    def table(self, rows, widths, header=True, bold_first_col=False, highlight_rows=()):
        data = []
        for r_i, row in enumerate(rows):
            out = []
            for c_i, cell in enumerate(row):
                style = HEAD if (header and r_i == 0) else CELLB if (bold_first_col and c_i == 0) else CELL
                out.append(Paragraph(str(cell), style))
            data.append(out)
        t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
        style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
                 ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                 ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), GREEN))
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i), SOFT))
        for i in highlight_rows:
            style.append(("BACKGROUND", (0, i), (-1, i), OK_BG))
        t.setStyle(TableStyle(style))
        self.story.append(t)
        self.space()


def footer_factory(title):
    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(INK2)
        if doc.page > 1:
            canvas.drawString(2 * cm, 1.2 * cm, title)
            canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))
        canvas.setFillColor(GREEN)
        canvas.rect(A4[0] - 1.1 * cm, 2 * cm, 0.18 * cm, A4[1] - 4 * cm, stroke=0, fill=1)
        canvas.restoreState()
    return footer
