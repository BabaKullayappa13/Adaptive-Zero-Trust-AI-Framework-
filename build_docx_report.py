"""
DOCX Academic Major Project Report Builder (A4, Times New Roman, 12pt/14pt/16pt, 1.5 Spacing)
Generates: Project_Report_Output/Adaptive_Zero_Trust_AI_Project_Report.docx
"""

import re
from pathlib import Path
from PIL import Image as PILImage
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

import report_content
import report_chapters_1_to_3
import report_chapters_4_to_6
import report_chapters_7_to_10

ROOT = Path(__file__).resolve().parent
DIAG_DIR = ROOT / "Project_Report_Output" / "Architecture_Diagrams"
SS_DIR = ROOT / "Project_Report_Output" / "Project_Screenshots"
OUT_PATH = ROOT / "Project_Report_Output" / "Adaptive_Zero_Trust_AI_Project_Report.docx"

ALL_TABLES = {}
ALL_TABLES.update(report_chapters_1_to_3.TABLES_CH2_CH3)
ALL_TABLES.update(report_chapters_4_to_6.TABLES_CH4_TO_CH6)
ALL_TABLES.update(report_chapters_7_to_10.TABLES_CH7_TO_CH9)

FIGURE_LOOKUP = {item[2]: (item[0], item[1]) for item in report_content.LIST_OF_FIGURES}


def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _add_page_number_fields(paragraph) -> None:
    run1 = paragraph.add_run("Page ")
    run1.font.name = "Times New Roman"
    run1.font.size = Pt(9.5)
    run1.font.color.rgb = RGBColor(71, 85, 105)

    for fld_name in ("PAGE", " of ", "NUMPAGES"):
        if fld_name == " of ":
            r = paragraph.add_run(" of ")
            r.font.name = "Times New Roman"
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(71, 85, 105)
            continue
        r = paragraph.add_run()
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(71, 85, 105)
        fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
        instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {fld_name} </w:instrText>')
        fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
        fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
        r._r.append(fldChar1)
        r._r.append(instrText)
        r._r.append(fldChar2)
        r._r.append(fldChar3)


def _apply_font(run, size_pt=12, bold=False, italic=False, color=RGBColor(15, 23, 42), font_name="Times New Roman"):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color


def build_docx() -> None:
    doc = Document()

    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.different_first_page_header_footer = True

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    h_run = header.add_run(report_content.METADATA["short_title"])
    _apply_font(h_run, size_pt=9.5, italic=True, color=RGBColor(100, 116, 139))

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number_fields(footer)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(12)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(6)

    def _add_rich_runs(p, text: str, size_pt=12, bold=False, italic=False, color=RGBColor(15, 23, 42)):
        parts = re.split(r"(\*\*[^*]+\*\*)", text)
        for part in parts:
            if not part:
                continue
            is_bold_seg = part.startswith("**") and part.endswith("**") and len(part) > 4
            seg_txt = part[2:-2] if is_bold_seg else part
            r = p.add_run(seg_txt)
            _apply_font(r, size_pt=size_pt, bold=(bold or is_bold_seg), italic=italic, color=color)

    def add_p(text: str, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, bold=False, italic=False, space_before=0, space_after=6, line_spacing=1.5, color=RGBColor(15, 23, 42), keep_with_next=False):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.line_spacing = line_spacing
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.keep_with_next = keep_with_next
        _add_rich_runs(p, text, size_pt=size, bold=bold, italic=italic, color=color)
        return p

    def add_chapter_heading(text: str):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        _apply_font(r, size_pt=16, bold=True, color=RGBColor(30, 58, 138))
        return p

    def add_section_heading(text: str):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        _apply_font(r, size_pt=14, bold=True, color=RGBColor(15, 23, 42))
        return p

    def add_bullets_or_paragraphs(content: str):
        for block in content.split("\n\n"):
            lines = block.split("\n")
            if all(ln.strip().startswith(("-", "1.", "2.", "3.", "4.", "5.", "6.")) for ln in lines if ln.strip()):
                for ln in lines:
                    s = ln.strip()
                    if not s:
                        continue
                    add_p(s, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, space_after=4)
            else:
                add_p(block.strip(), align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, space_after=6)

    def add_styled_table(caption: str, headers: list[str], rows: list[list[str]]):
        add_p(caption, align=WD_ALIGN_PARAGRAPH.LEFT, size=10.5, bold=True, space_before=8, space_after=4, color=RGBColor(30, 58, 138), keep_with_next=True)
        tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.style = "Table Grid"
        for c_idx, h in enumerate(headers):
            cell = tbl.rows[0].cells[c_idx]
            _set_cell_bg(cell, "1E3A8A")
            _set_cell_margins(cell, 90, 90, 100, 100)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(h)
            _apply_font(r, size_pt=10, bold=True, color=RGBColor(255, 255, 255))
        for r_idx, row in enumerate(rows):
            bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(row):
                cell = tbl.rows[r_idx + 1].cells[c_idx]
                _set_cell_bg(cell, bg)
                _set_cell_margins(cell, 75, 75, 100, 100)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(0)
                _add_rich_runs(p, str(val), size_pt=9.5, bold=(c_idx == 0), color=RGBColor(15, 23, 42))
        add_p("", space_after=4, size=6)

    def add_figure(filename: str):
        fpath = DIAG_DIR / filename if (DIAG_DIR / filename).exists() else SS_DIR / filename
        if not fpath.exists():
            add_p(f"[Missing Figure Asset: {filename}]", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, size=10)
            return
        with PILImage.open(fpath) as im:
            w_px, h_px = im.size
        target_w_in = 6.1
        aspect = h_px / float(max(w_px, 1))
        if target_w_in * aspect > 7.2:
            target_w_in = 7.2 / aspect
        pic_p = doc.add_paragraph()
        pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic_p.paragraph_format.space_before = Pt(8)
        pic_p.paragraph_format.space_after = Pt(3)
        pic_p.paragraph_format.keep_with_next = True
        pic_p.add_run().add_picture(str(fpath), width=Inches(target_w_in))

        fig_id, fig_title = FIGURE_LOOKUP.get(filename, ("Figure", filename))
        add_p(f"{fig_id}: {fig_title}", align=WD_ALIGN_PARAGRAPH.CENTER, size=10, bold=True, italic=True, space_after=10, color=RGBColor(51, 65, 85))

    # ==========================================================================
    # PRELIMINARY PAGES
    # ==========================================================================
    # 1. Cover Page
    add_p("A MAJOR PROJECT REPORT ON", align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, space_before=18, space_after=16)
    add_p(report_content.METADATA["project_title"], align=WD_ALIGN_PARAGRAPH.CENTER, size=17, bold=True, space_after=22, color=RGBColor(30, 58, 138))
    add_p("Submitted in partial fulfillment of the requirements for the award of the degree of", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=8)
    add_p(report_content.METADATA["degree"], align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, space_after=4)
    add_p("IN", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=4)
    add_p(report_content.METADATA["branch"], align=WD_ALIGN_PARAGRAPH.CENTER, size=14, bold=True, space_after=24)
    add_p("Submitted by", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=4)
    add_p(f"{report_content.METADATA['candidate_name']}\nRoll No.: {report_content.METADATA['roll_number']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=20)
    add_p("Under the Supervision of", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, italic=True, space_after=4)
    add_p(f"{report_content.METADATA['guide_name']}\n{report_content.METADATA['guide_designation']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=28)
    add_p(report_content.METADATA["department"], align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=4)
    add_p(f"{report_content.METADATA['institution_name']}, {report_content.METADATA['institution_location']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, bold=True, space_after=6)
    add_p(f"ACADEMIC YEAR: {report_content.METADATA['academic_year']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, bold=True, space_after=0)
    doc.add_page_break()

    # 2. Certificate
    add_chapter_heading("CERTIFICATE")
    add_p(
        f"This is to certify that the major project work titled \"{report_content.METADATA['project_title']}\" "
        f"is a bonafide work carried out by {report_content.METADATA['candidate_name']} "
        f"(Roll No.: {report_content.METADATA['roll_number']}) in partial fulfillment of the requirements for "
        f"the award of the degree of Bachelor of Technology in Computer Science and Engineering at "
        f"{report_content.METADATA['institution_name']} during the academic year {report_content.METADATA['academic_year']}.",
        space_after=48,
    )
    sig = doc.add_table(rows=2, cols=2)
    sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig.rows[0].cells[0].paragraphs[0].add_run(f"Internal Supervisor\n{report_content.METADATA['guide_name']}").font.name = "Times New Roman"
    sig.rows[0].cells[1].paragraphs[0].add_run(f"Head of the Department\n{report_content.METADATA['hod_name']}").font.name = "Times New Roman"
    sig.rows[1].cells[0].paragraphs[0].add_run("\n\nExternal Examiner").font.name = "Times New Roman"
    sig.rows[1].cells[1].paragraphs[0].add_run("\n\nPrincipal / Institutional Seal").font.name = "Times New Roman"
    doc.add_page_break()

    # 3. Declaration
    add_chapter_heading("DECLARATION")
    add_bullets_or_paragraphs(report_content.PRELIMINARY["declaration"])
    add_p(f"\nPlace: ____________________\nDate:  ____________________\n\n{report_content.METADATA['candidate_name']}\nRoll No.: {report_content.METADATA['roll_number']}", size=12, bold=True, space_before=24)
    doc.add_page_break()

    # 4. Acknowledgement
    add_chapter_heading("ACKNOWLEDGEMENT")
    add_bullets_or_paragraphs(report_content.PRELIMINARY["acknowledgement"])
    doc.add_page_break()

    # 5. Abstract
    add_chapter_heading("ABSTRACT")
    add_bullets_or_paragraphs(report_content.PRELIMINARY["abstract"])
    doc.add_page_break()

    # 6. Table of Contents
    add_chapter_heading("TABLE OF CONTENTS")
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
    toc_rows = [
        ["Preliminary", "Certificate / Declaration / Acknowledgement / Abstract / Lists", "Prelim"],
    ]
    for ch in chapters_list:
        toc_rows.append([ch["title"], "Chapter Overview", "Section"])
        for sec in ch["sections"]:
            toc_rows.append([f"    {sec['id']}", sec["title"], "Included"])
    toc_rows.append(["References", "IEEE Technical Citations [1]-[15]", "End"])
    add_styled_table("Document Outline & Chapters", ["Section / Chapter", "Title", "Inclusion Status"], toc_rows)
    doc.add_page_break()

    # 7. List of Figures
    add_chapter_heading("LIST OF FIGURES")
    add_styled_table("Index of Architecture Diagrams, Flowcharts, ML Plots & Verified Screenshots", ["Figure No.", "Caption Description", "Asset File"], report_content.LIST_OF_FIGURES)
    doc.add_page_break()

    # 8. List of Tables
    add_chapter_heading("LIST OF TABLES")
    add_styled_table("Index of Empirical, Architectural & Verification Tables", ["Table No.", "Table Caption"], report_content.LIST_OF_TABLES)
    doc.add_page_break()

    # 9. List of Abbreviations
    add_chapter_heading("LIST OF ABBREVIATIONS")
    add_styled_table("Standard Security, AI/ML & Systems Abbreviations", ["Acronym", "Full Form"], report_content.PRELIMINARY["abbreviations"])

    # ==========================================================================
    # MAIN CHAPTERS 1 - 10 + APPENDICES + REFERENCES
    # ==========================================================================
    for ch in chapters_list:
        doc.add_page_break()
        add_chapter_heading(ch["title"])
        for sec in ch["sections"]:
            add_section_heading(f"{sec['id']}  {sec['title']}")
            add_bullets_or_paragraphs(sec["content"])

            if "code" in sec:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.left_indent = Inches(0.25)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(8)
                r = p.add_run(sec["code"])
                _apply_font(r, size_pt=9.0, font_name="Consolas", color=RGBColor(15, 23, 42))

            if "table_ref" in sec and sec["table_ref"] in ALL_TABLES:
                t = ALL_TABLES[sec["table_ref"]]
                add_styled_table(t["caption"], t["headers"], t["rows"])

            if "figure_ref" in sec:
                add_figure(sec["figure_ref"])
            if "figure_refs" in sec:
                for fn in sec["figure_refs"]:
                    add_figure(fn)

    doc.add_page_break()
    add_chapter_heading("REFERENCES")
    for ref in report_content.REFERENCES:
        add_p(ref, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=11, space_after=6)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print(f"DOCX generated successfully: {OUT_PATH}")


if __name__ == "__main__":
    build_docx()
