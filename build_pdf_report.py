"""
PDF Academic Major Project Report Builder using ReportLab (A4, Times-Roman 12pt, 1.5 Spacing,
Two-Pass Page Numbering & Exact Verified Table of Contents).
Generates: Project_Report_Output/Adaptive_Zero_Trust_AI_Project_Report.pdf
"""

import re
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, Spacer, Table, TableStyle
from reportlab.platypus.doctemplate import BaseDocTemplate, Frame, PageTemplate
from reportlab.platypus.tableofcontents import TableOfContents

import report_content
import report_chapters_1_to_3
import report_chapters_4_to_6
import report_chapters_7_to_10

ROOT = Path(__file__).resolve().parent
DIAG_DIR = ROOT / "Project_Report_Output" / "Architecture_Diagrams"
SS_DIR = ROOT / "Project_Report_Output" / "Project_Screenshots"
OUT_PATH = ROOT / "Project_Report_Output" / "Adaptive_Zero_Trust_AI_Project_Report.pdf"

ALL_TABLES = {}
ALL_TABLES.update(report_chapters_1_to_3.TABLES_CH2_CH3)
ALL_TABLES.update(report_chapters_4_to_6.TABLES_CH4_TO_CH6)
ALL_TABLES.update(report_chapters_7_to_10.TABLES_CH7_TO_CH9)

FIGURE_LOOKUP = {item[2]: (item[0], item[1]) for item in report_content.LIST_OF_FIGURES}


class AcademicCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(num_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        page_num = self._pageNumber
        if page_num == 1:
            return
        w, h = A4
        self.saveState()
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(1.0 * inch, h - 0.72 * inch, w - 1.0 * inch, h - 0.72 * inch)
        self.setFont("Times-Italic", 9)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawRightString(w - 1.0 * inch, h - 0.65 * inch, report_content.METADATA["short_title"])

        self.line(1.0 * inch, 0.75 * inch, w - 1.0 * inch, 0.75 * inch)
        self.setFont("Times-Roman", 9.5)
        self.setFillColor(colors.HexColor("#475569"))
        self.drawString(1.0 * inch, 0.58 * inch, "B.Tech Major Project Report | Dept. of CSE")
        self.drawRightString(w - 1.0 * inch, 0.58 * inch, f"Page {page_num} of {total_pages}")
        self.restoreState()


class ZTAReportDocTemplate(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, **kw)
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            A4[0] - self.leftMargin - self.rightMargin,
            A4[1] - self.topMargin - self.bottomMargin,
            id="normal",
        )
        self.addPageTemplates([PageTemplate(id="main", frames=[frame])])

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            style_name = flowable.style.name
            text = flowable.getPlainText()
            if style_name == "ChapterH1":
                self.notify("TOCEntry", (0, text, self.page))
            elif style_name == "SectionH2":
                self.notify("TOCEntry", (1, text, self.page))


def build_pdf() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = ZTAReportDocTemplate(
        str(OUT_PATH),
        pagesize=A4,
        topMargin=1.0 * inch,
        bottomMargin=1.0 * inch,
        leftMargin=1.0 * inch,
        rightMargin=1.0 * inch,
        title=report_content.METADATA["project_title"],
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CoverTitle", parent=styles["Normal"], fontName="Times-Bold", fontSize=17, leading=22, alignment=1, textColor=colors.HexColor("#1E3A8A"), spaceAfter=14)
    subtitle_style = ParagraphStyle("CoverSub", parent=styles["Normal"], fontName="Times-Bold", fontSize=14, leading=19, alignment=1, textColor=colors.HexColor("#0F172A"), spaceAfter=8)
    center_text = ParagraphStyle("CenterNorm", parent=styles["Normal"], fontName="Times-Roman", fontSize=12, leading=18, alignment=1, textColor=colors.HexColor("#1E293B"), spaceAfter=6)
    center_bold = ParagraphStyle("CenterBold", parent=styles["Normal"], fontName="Times-Bold", fontSize=12, leading=18, alignment=1, textColor=colors.HexColor("#0F172A"), spaceAfter=8)
    h1_style = ParagraphStyle("ChapterH1", parent=styles["Heading1"], fontName="Times-Bold", fontSize=16, leading=21, textColor=colors.HexColor("#1E3A8A"), spaceBefore=4, spaceAfter=12, keepWithNext=True)
    h2_style = ParagraphStyle("SectionH2", parent=styles["Heading2"], fontName="Times-Bold", fontSize=14, leading=18, textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=6, keepWithNext=True)
    body_style = ParagraphStyle("Body12", parent=styles["Normal"], fontName="Times-Roman", fontSize=12, leading=18, alignment=4, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    ref_style = ParagraphStyle("Ref11", parent=styles["Normal"], fontName="Times-Roman", fontSize=11, leading=16, alignment=4, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    fig_cap_style = ParagraphStyle("FigCap", parent=styles["Normal"], fontName="Times-BoldItalic", fontSize=10, leading=13, alignment=1, textColor=colors.HexColor("#334155"), spaceBefore=4, spaceAfter=10)
    tbl_cap_style = ParagraphStyle("TblCap", parent=styles["Normal"], fontName="Times-Bold", fontSize=10.5, leading=14, alignment=0, textColor=colors.HexColor("#1E3A8A"), spaceBefore=8, spaceAfter=4, keepWithNext=True)
    cell_hdr_style = ParagraphStyle("CellHdr", parent=styles["Normal"], fontName="Times-Bold", fontSize=9.5, leading=12, textColor=colors.white)
    cell_body_style = ParagraphStyle("CellBody", parent=styles["Normal"], fontName="Times-Roman", fontSize=9, leading=12, textColor=colors.HexColor("#0F172A"))
    code_style = ParagraphStyle("CodePre", parent=styles["Normal"], fontName="Courier", fontSize=8.0, leading=10.5, textColor=colors.HexColor("#0F172A"), backColor=colors.HexColor("#F8FAFC"))

    story = []

    def _fmt_rl(text: str) -> str:
        return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escape(text))

    def add_rich_paragraphs(content: str):
        for block in content.split("\n\n"):
            lines = block.split("\n")
            if all(ln.strip().startswith(("-", "1.", "2.", "3.", "4.", "5.", "6.")) for ln in lines if ln.strip()):
                for ln in lines:
                    s = ln.strip()
                    if s:
                        story.append(Paragraph(_fmt_rl(s), body_style))
            else:
                story.append(Paragraph(_fmt_rl(block.strip()), body_style))

    def add_table(caption: str, headers: list[str], rows: list[list[str]], col_widths=None):
        story.append(Paragraph(_fmt_rl(caption), tbl_cap_style))
        data = [[Paragraph(_fmt_rl(str(h)), cell_hdr_style) for h in headers]]
        for r in rows:
            data.append([Paragraph(_fmt_rl(str(c)), cell_body_style) for c in r])
        avail_w = A4[0] - 2.0 * inch
        if col_widths is None:
            col_widths = [avail_w / len(headers)] * len(headers)
        t = Table(data, colWidths=col_widths, repeatRows=1)
        t.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.append(t)
        story.append(Spacer(1, 8))

    def add_figure(filename: str):
        fpath = DIAG_DIR / filename if (DIAG_DIR / filename).exists() else SS_DIR / filename
        if not fpath.exists():
            story.append(Paragraph(escape(f"[Missing Figure Asset: {filename}]"), fig_cap_style))
            return
        with PILImage.open(fpath) as im:
            w_px, h_px = im.size
        max_w = 6.0 * inch
        max_h = 6.6 * inch
        aspect = h_px / float(max(w_px, 1))
        draw_w = max_w
        draw_h = draw_w * aspect
        if draw_h > max_h:
            draw_h = max_h
            draw_w = draw_h / aspect
        story.append(Spacer(1, 6))
        story.append(Image(str(fpath), width=draw_w, height=draw_h))
        fig_id, fig_title = FIGURE_LOOKUP.get(filename, ("Figure", filename))
        story.append(Paragraph(escape(f"{fig_id}: {fig_title}"), fig_cap_style))

    # ==========================================================================
    # PRELIMINARY PAGES
    # ==========================================================================
    story.append(Spacer(1, 22))
    story.append(Paragraph("A MAJOR PROJECT REPORT ON", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph(escape(report_content.METADATA["project_title"]), title_style))
    story.append(Spacer(1, 14))
    story.append(Paragraph("<i>Submitted in partial fulfillment of the requirements for the award of the degree of</i>", center_text))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['degree'])}</b>", subtitle_style))
    story.append(Paragraph("IN", center_bold))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['branch'])}</b>", subtitle_style))
    story.append(Spacer(1, 20))
    story.append(Paragraph("<i>Submitted by</i>", center_text))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['candidate_name'])}</b><br/><b>Roll No.: {escape(report_content.METADATA['roll_number'])}</b>", center_bold))
    story.append(Spacer(1, 18))
    story.append(Paragraph("<i>Under the Supervision of</i>", center_text))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['guide_name'])}</b><br/>{escape(report_content.METADATA['guide_designation'])}", center_bold))
    story.append(Spacer(1, 26))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['department'])}</b>", center_bold))
    story.append(Paragraph(f"<b>{escape(report_content.METADATA['institution_name'])}, {escape(report_content.METADATA['institution_location'])}</b>", center_bold))
    story.append(Paragraph(f"<b>ACADEMIC YEAR: {escape(report_content.METADATA['academic_year'])}</b>", center_bold))
    story.append(PageBreak())

    # Certificate
    story.append(Paragraph("CERTIFICATE", h1_style))
    cert_txt = (
        f"This is to certify that the major project work titled \"{report_content.METADATA['project_title']}\" "
        f"is a bonafide work carried out by {report_content.METADATA['candidate_name']} "
        f"(Roll No.: {report_content.METADATA['roll_number']}) in partial fulfillment of the requirements for "
        f"the award of the degree of Bachelor of Technology in Computer Science and Engineering at "
        f"{report_content.METADATA['institution_name']} during the academic year {report_content.METADATA['academic_year']}."
    )
    story.append(Paragraph(escape(cert_txt), body_style))
    story.append(Spacer(1, 56))
    sig_tbl = Table(
        [
            [f"Internal Supervisor\n{report_content.METADATA['guide_name']}", f"Head of the Department\n{report_content.METADATA['hod_name']}"],
            ["\n\nExternal Examiner", "\n\nPrincipal / Institutional Seal"],
        ],
        colWidths=[3.1 * inch, 3.1 * inch],
    )
    sig_tbl.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Times-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 11), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(sig_tbl)
    story.append(PageBreak())

    # Declaration
    story.append(Paragraph("DECLARATION", h1_style))
    add_rich_paragraphs(report_content.PRELIMINARY["declaration"])
    story.append(Spacer(1, 28))
    story.append(Paragraph(f"<b>Place:</b> ____________________<br/><b>Date:</b>  ____________________<br/><br/><b>{escape(report_content.METADATA['candidate_name'])}</b><br/><b>Roll No.: {escape(report_content.METADATA['roll_number'])}</b>", body_style))
    story.append(PageBreak())

    # Acknowledgement & Abstract
    story.append(Paragraph("ACKNOWLEDGEMENT", h1_style))
    add_rich_paragraphs(report_content.PRELIMINARY["acknowledgement"])
    story.append(PageBreak())

    story.append(Paragraph("ABSTRACT", h1_style))
    add_rich_paragraphs(report_content.PRELIMINARY["abstract"])
    story.append(PageBreak())

    # Table of Contents (auto-populated page numbers via multiBuild)
    story.append(Paragraph("TABLE OF CONTENTS", h1_style))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(fontName="Times-Bold", fontSize=11, name="TOCH1", leftIndent=0, firstLineIndent=0, spaceBefore=4, leading=14, textColor=colors.HexColor("#1E3A8A")),
        ParagraphStyle(fontName="Times-Roman", fontSize=10, name="TOCH2", leftIndent=18, firstLineIndent=0, spaceBefore=1, leading=13, textColor=colors.HexColor("#1E293B")),
    ]
    story.append(toc)
    story.append(PageBreak())

    # List of Figures, List of Tables, List of Abbreviations
    story.append(Paragraph("LIST OF FIGURES", h1_style))
    add_table("Index of Diagrams, Charts & Verified Application Screenshots", ["Figure No.", "Caption", "Asset Filename"], report_content.LIST_OF_FIGURES, col_widths=[0.9 * inch, 3.6 * inch, 1.77 * inch])
    story.append(PageBreak())

    story.append(Paragraph("LIST OF TABLES", h1_style))
    add_table("Index of Technical, Benchmark & Verification Tables", ["Table No.", "Caption"], report_content.LIST_OF_TABLES, col_widths=[1.1 * inch, 5.17 * inch])
    story.append(PageBreak())

    story.append(Paragraph("LIST OF ABBREVIATIONS", h1_style))
    add_table("Standard Technical & Cybersecurity Abbreviations", ["Acronym", "Expansion"], report_content.PRELIMINARY["abbreviations"], col_widths=[1.4 * inch, 4.87 * inch])

    # Chapters 1 - 10 + Appendices + References
    chapters_list = [
        report_chapters_1_to_3.CHAPTER_1,
        report_chapters_1_to_3.CHAPTER_2,
        report_chapters_1_to_3.CHAPTER_3,
        report_chapters_4_to_6.CHAPTER_4,
        report_chapters_4_to_6.CHAPTER_5,
        report_chapters_4_to_6.CHAPTER_6,
        report_chapters_7_to_10.CHAPTER_7,
        report_chapters_7_to_10.CHAPTER_8,
        report_chapters_7_to_10.CHAPTER_9,
        report_chapters_7_to_10.CHAPTER_10,
        report_chapters_7_to_10.APPENDICES,
    ]
    for ch in chapters_list:
        story.append(PageBreak())
        story.append(Paragraph(escape(ch["title"]), h1_style))
        for sec in ch["sections"]:
            story.append(Paragraph(escape(f"{sec['id']}  {sec['title']}"), h2_style))
            add_rich_paragraphs(sec["content"])

            if "code" in sec:
                story.append(Spacer(1, 4))
                story.append(Preformatted(sec["code"], code_style))
                story.append(Spacer(1, 6))

            if "table_ref" in sec and sec["table_ref"] in ALL_TABLES:
                t = ALL_TABLES[sec["table_ref"]]
                add_table(t["caption"], t["headers"], t["rows"])

            if "figure_ref" in sec:
                add_figure(sec["figure_ref"])
            if "figure_refs" in sec:
                for fn in sec["figure_refs"]:
                    add_figure(fn)

    story.append(PageBreak())
    story.append(Paragraph("REFERENCES", h1_style))
    for ref in report_content.REFERENCES:
        story.append(Paragraph(escape(ref), ref_style))

    doc.multiBuild(story, canvasmaker=AcademicCanvas)
    print(f"PDF generated successfully: {OUT_PATH}")


if __name__ == "__main__":
    build_pdf()
