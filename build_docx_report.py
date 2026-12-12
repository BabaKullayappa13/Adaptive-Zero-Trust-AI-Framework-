import os
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# Import content modules
import report_content
import report_chapters_1_to_3
import report_chapters_4_to_6
import report_chapters_7_to_9

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "Project_Report_Output")
DOCX_PATH = os.path.join(OUTPUT_DIR, "Adaptive_Zero_Trust_AI_Project_Report.docx")
DIAGRAMS_DIR = os.path.join(OUTPUT_DIR, "Architecture_Diagrams")
SCREENSHOTS_DIR = os.path.join(OUTPUT_DIR, "Project_Screenshots")

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)
    tcPr.append(shd)

def create_docx():
    print("Building editable Word report (.docx)...")
    doc = Document()

    # Page Setup: A4, 1-inch margins
    sections = doc.sections
    for section in sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Styles
    styles = doc.styles
    normal_style = styles['Normal']
    normal_font = normal_style.font
    normal_font.name = 'Times New Roman'
    normal_font.size = Pt(12)
    normal_font.color.rgb = RGBColor(15, 23, 42)

    # Helper functions
    def add_p(text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6, bold=False, italic=False, size=12, color=None):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.5
        if text:
            run = p.add_run(text)
            run.bold = bold
            run.italic = italic
            run.font.name = 'Times New Roman'
            run.font.size = Pt(size)
            if color:
                run.font.color.rgb = color
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(15, 23, 42)
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(30, 58, 138)
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(51, 65, 85)
        return p

    def add_img(img_path, caption, width=5.5):
        if os.path.exists(img_path):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(4)
            p.add_run().add_picture(img_path, width=Inches(width))

            cp = doc.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cp.paragraph_format.space_after = Pt(10)
            crun = cp.add_run(caption)
            crun.bold = True
            crun.italic = True
            crun.font.size = Pt(10)
            crun.font.color.rgb = RGBColor(51, 65, 85)

    # ==========================================================================
    # PRELIMINARY PAGES
    # ==========================================================================

    # 1. Cover Page
    add_p("A MAJOR PROJECT REPORT ON", WD_ALIGN_PARAGRAPH.CENTER, space_after=12, bold=True, size=14)
    add_p(report_content.METADATA["project_title"], WD_ALIGN_PARAGRAPH.CENTER, space_after=20, bold=True, size=18, color=RGBColor(30, 58, 138))
    add_p("Submitted in partial fulfillment of the requirements for the award of the degree of", WD_ALIGN_PARAGRAPH.CENTER, space_after=8, italic=True, size=12)
    add_p(report_content.METADATA["degree"], WD_ALIGN_PARAGRAPH.CENTER, space_after=6, bold=True, size=14)
    add_p("IN", WD_ALIGN_PARAGRAPH.CENTER, space_after=6, bold=True, size=12)
    add_p("COMPUTER SCIENCE AND ENGINEERING", WD_ALIGN_PARAGRAPH.CENTER, space_after=24, bold=True, size=14)

    add_p("Submitted by:", WD_ALIGN_PARAGRAPH.CENTER, space_after=4, italic=True, size=12)
    add_p("[Candidate Name: K. Baba Kullayappa]\n[Hall Ticket / Roll No.: 2026-CSE-BTECH-001]", WD_ALIGN_PARAGRAPH.CENTER, space_after=24, bold=True, size=12)

    add_p("Under the Esteemed Guidance of:", WD_ALIGN_PARAGRAPH.CENTER, space_after=4, italic=True, size=12)
    add_p("[Project Supervisor / Guide Name]\nAssistant Professor, Department of CSE", WD_ALIGN_PARAGRAPH.CENTER, space_after=28, bold=True, size=12)

    add_p(report_content.METADATA["department"], WD_ALIGN_PARAGRAPH.CENTER, space_after=4, bold=True, size=13)
    add_p("[College / University Name & Location]", WD_ALIGN_PARAGRAPH.CENTER, space_after=4, bold=True, size=13)
    add_p(f"ACADEMIC YEAR: {report_content.METADATA['academic_year']}", WD_ALIGN_PARAGRAPH.CENTER, space_after=0, bold=True, size=12)
    doc.add_page_break()

    # 2. Certificate
    add_h1("CERTIFICATE")
    add_p(
        "This is to certify that the major project report entitled 'ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS MULTI-FACTOR AUTHENTICATION' "
        "is a bonafide record of the work carried out by [Candidate Name: K. Baba Kullayappa] (Roll No: 2026-CSE-BTECH-001) in partial fulfillment of the requirements "
        "for the award of the degree of Bachelor of Technology in Computer Science and Engineering during the academic year 2025 - 2026.\n\n"
        "The results embodied in this report have not been submitted to any other University or Institute for the award of any degree or diploma.",
        space_after=40
    )
    add_p("Internal Guide / Supervisor                                                    Head of the Department", bold=True, space_after=8)
    add_p("Assistant Professor, Dept of CSE                                             Professor & Head, Dept of CSE", space_after=40)
    add_p("External Examiner", bold=True, space_after=0)
    doc.add_page_break()

    # 3. Declaration
    add_h1("DECLARATION")
    add_p(
        "I hereby declare that the work presented in this major project report entitled 'ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS MULTI-FACTOR AUTHENTICATION' "
        "is the result of authentic investigation carried out by me under the supervision of my project guide in the Department of Computer Science and Engineering.\n\n"
        "I further declare that this report has not been submitted either in part or in full to any other university or institution for the award of any degree, "
        "diploma, or fellowship. All sources of information and literature consulted have been duly cited and acknowledged in the references section.",
        space_after=40
    )
    add_p("Place: ____________________\nDate:  ____________________", space_after=30)
    add_p("[Candidate Name: K. Baba Kullayappa]\nRoll No: 2026-CSE-BTECH-001", bold=True)
    doc.add_page_break()

    # 4. Acknowledgement
    add_h1("ACKNOWLEDGEMENT")
    for para in report_content.PRELIMINARY["acknowledgement"].split("\n\n"):
        add_p(para, space_after=8)
    doc.add_page_break()

    # 5. Abstract
    add_h1("ABSTRACT")
    for para in report_content.PRELIMINARY["abstract"].split("\n\n"):
        add_p(para, space_after=8)
    doc.add_page_break()

    # 6. Table of Contents
    add_h1("TABLE OF CONTENTS")
    toc_items = [
        ("Certificate", "ii"),
        ("Declaration", "iii"),
        ("Acknowledgement", "iv"),
        ("Abstract", "v"),
        ("List of Figures", "viii"),
        ("List of Tables", "x"),
        ("List of Abbreviations", "xi"),
        ("CHAPTER 1: INTRODUCTION", "1"),
        ("    1.1 Introduction to Cybersecurity", "1"),
        ("    1.2 Background of Authentication Systems", "3"),
        ("    1.3 Introduction to Zero Trust Architecture", "5"),
        ("    1.4 Need for Continuous Authentication", "7"),
        ("    1.5 Role of Artificial Intelligence in Cybersecurity", "9"),
        ("    1.6 Problem Statement", "11"),
        ("    1.7 Project Objectives", "12"),
        ("    1.8 Scope of the Project", "14"),
        ("    1.9 Motivation", "15"),
        ("    1.10 Organization of the Report", "16"),
        ("CHAPTER 2: LITERATURE SURVEY", "18"),
        ("    2.1 Introduction", "18"),
        ("    2.2 Traditional Authentication Approaches", "19"),
        ("    2.3 Multi-Factor Authentication Systems", "21"),
        ("    2.4 Zero Trust Security Models", "23"),
        ("    2.5 AI-Based Anomaly Detection", "25"),
        ("    2.6 Continuous Authentication Techniques", "27"),
        ("    2.7 Explainable Artificial Intelligence in Security", "29"),
        ("    2.8 Existing Research Approaches", "31"),
        ("    2.9 Research Gap", "32"),
        ("    2.10 Summary", "34"),
        ("CHAPTER 3: EXISTING SYSTEM AND PROPOSED SYSTEM", "35"),
        ("    3.1 Existing Authentication Systems", "35"),
        ("    3.2 Limitations of Existing Systems", "37"),
        ("    3.3 Proposed Adaptive Zero Trust-AI Framework", "39"),
        ("    3.4 Advantages of the Proposed System", "41"),
        ("    3.5 Functional Requirements", "43"),
        ("    3.6 Non-Functional Requirements", "45"),
        ("    3.7 Hardware Requirements", "47"),
        ("    3.8 Software Requirements", "48"),
        ("    3.9 Feasibility Study", "50"),
        ("CHAPTER 4: SYSTEM ANALYSIS AND DESIGN", "52"),
        ("    4.1 System Architecture", "52"),
        ("    4.2 Overall System Workflow", "54"),
        ("    4.3 Use Case Diagram", "56"),
        ("    4.4 Data Flow Diagram (Level 0)", "58"),
        ("    4.5 Data Flow Diagram (Level 1)", "60"),
        ("    4.6 Entity Relationship Diagram", "62"),
        ("    4.7 Database Design", "64"),
        ("    4.8 Authentication Workflow", "66"),
        ("    4.9 Adaptive MFA Workflow", "68"),
        ("    4.10 Zero Trust Access Control Workflow", "70"),
        ("    4.11 Trust Score Calculation Architecture", "72"),
        ("    4.12 AI-Based Risk Detection Architecture", "74"),
        ("    4.13 Sequence Diagram", "76"),
        ("    4.14 Activity Diagram", "78"),
        ("CHAPTER 5: PROPOSED METHODOLOGY AND ALGORITHMS", "80"),
        ("    5.1 Introduction", "80"),
        ("    5.2 Zero Trust Security Principles", "81"),
        ("    5.3 User Authentication Process", "83"),
        ("    5.4 Continuous Authentication Mechanism", "85"),
        ("    5.5 Adaptive MFA Mechanism", "87"),
        ("    5.6 Behavioral Feature Collection", "89"),
        ("    5.7 Machine Learning-Based Anomaly Detection", "91"),
        ("    5.8 Isolation Forest Algorithm", "93"),
        ("    5.9 Trust Score Calculation", "95"),
        ("    5.10 Risk Classification", "97"),
        ("    5.11 SHAP-Based Explainability", "99"),
        ("    5.12 Access Decision Mechanism", "101"),
        ("    5.13 Audit Logging", "103"),
        ("CHAPTER 6: SYSTEM IMPLEMENTATION", "105"),
        ("    6.1 Development Environment", "105"),
        ("    6.2 Frontend Implementation", "107"),
        ("    6.3 Backend Implementation", "109"),
        ("    6.4 Database Implementation", "111"),
        ("    6.5 User Registration and Login", "113"),
        ("    6.6 Authentication and JWT Management", "115"),
        ("    6.7 Adaptive MFA Implementation", "117"),
        ("    6.8 PIN Setup and Verification", "119"),
        ("    6.9 Continuous Authentication", "121"),
        ("    6.10 AI Risk Detection", "123"),
        ("    6.11 Trust Score Monitoring", "125"),
        ("    6.12 SHAP Explainability", "127"),
        ("    6.13 Admin Dashboard", "129"),
        ("    6.14 Security Event Management", "131"),
        ("    6.15 API Integration", "133"),
        ("CHAPTER 7: TESTING AND RESULTS", "135"),
        ("    7.1 Introduction", "135"),
        ("    7.2 Testing Methodology", "136"),
        ("    7.3 Unit Testing", "138"),
        ("    7.4 Integration Testing", "140"),
        ("    7.5 API Testing", "142"),
        ("    7.6 Authentication Testing", "144"),
        ("    7.7 MFA Testing", "146"),
        ("    7.8 Anomaly Detection Testing", "148"),
        ("    7.9 Security Testing", "150"),
        ("    7.10 Test Cases and Expected Results", "152"),
        ("    7.11 Actual Experimental Results", "155"),
        ("    7.12 Result Analysis", "158"),
        ("    7.13 Screenshots and Observations", "161"),
        ("CHAPTER 8: ADVANTAGES, APPLICATIONS AND LIMITATIONS", "165"),
        ("    8.1 Advantages", "165"),
        ("    8.2 Real-World Applications", "167"),
        ("    8.3 Enterprise Security Applications", "169"),
        ("    8.4 Limitations", "171"),
        ("    8.5 Challenges", "173"),
        ("    8.6 Future Enhancements", "175"),
        ("CHAPTER 9: CONCLUSION", "177"),
        ("    9.1 Project Summary", "177"),
        ("    9.2 Objectives Achieved", "179"),
        ("    9.3 Major Contributions", "181"),
        ("    9.4 Final Conclusion", "183"),
        ("    9.5 Future Scope", "185"),
        ("REFERENCES", "187"),
        ("APPENDICES", "190"),
        ("    Appendix A: Important REST API Endpoints", "190"),
        ("    Appendix B: Relational Database Schema DDL", "193"),
        ("    Appendix C: Installation and Execution Instructions", "197")
    ]

    for item, page in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        dots = " " + ". " * int((65 - len(item)))
        run1 = p.add_run(item)
        if item.startswith("CHAPTER") or item in ["REFERENCES", "APPENDICES"]:
            run1.bold = True
        run2 = p.add_run(f"\t{page}")
        run2.bold = True

    doc.add_page_break()

    # 7. List of Figures
    add_h1("LIST OF FIGURES")
    figures_list = [
        ("Figure 4.1: Adaptive Zero Trust-AI Multi-Tier System Architecture", "53"),
        ("Figure 4.2: End-to-End Zero Trust Access Evaluation Workflow", "55"),
        ("Figure 4.3: Adaptive Zero Trust-AI Framework Use Case Diagram", "57"),
        ("Figure 4.4: Context-Level Data Flow Diagram (DFD Level 0)", "59"),
        ("Figure 4.5: Detailed System Data Flow Diagram (DFD Level 1)", "61"),
        ("Figure 4.6: Database Entity-Relationship (ER) Diagram", "63"),
        ("Figure 4.8: Multi-Stage Adaptive Authentication Pipeline", "67"),
        ("Figure 4.9: Risk-Based Adaptive Step-Up MFA & Challenge Workflow", "69"),
        ("Figure 4.10: Zero Trust Policy Decision & Enforcement Workflow", "71"),
        ("Figure 4.11: Multi-Factor Trust Score Calculation Architecture", "73"),
        ("Figure 4.12: Dual-Model Machine Learning Threat & Anomaly Architecture", "75"),
        ("Figure 4.13: Continuous Authentication Sequence Diagram (CARTA Cycle)", "77"),
        ("Figure 4.14: User Request Evaluation Activity State Diagram", "79"),
        ("Figure 7.1: Machine Learning Classifier Benchmark Comparison", "156"),
        ("Figure 7.2: Confusion Matrix of Best Model (Gradient Boosting Classifier)", "157"),
        ("Figure 7.3: Top Gini Feature Importance Distribution", "160"),
        ("Figure 7.4: Comparative Analysis: Proposed Framework vs Base Paper", "162"),
        ("Figure 7.5: Inference Latency Comparison (Logarithmic Scale)", "163"),
        ("Figure 7.6: Framework Landing Page & Security Operations Portal", "164"),
        ("Figure 7.7: User Secure Login Portal with Adaptive MFA Guard", "164"),
        ("Figure 7.8: User Registration & Device Fingerprinting Enrollment", "165"),
        ("Figure 7.9: User Real-Time Trust Score & Activity Monitoring Dashboard", "165"),
        ("Figure 7.10: Continuous Behavioral Telemetry & Session Status Interface", "166"),
        ("Figure 7.11: Zero Trust Policy Matrix & Active Rule Engine", "166"),
        ("Figure 7.12: Security Incident Monitoring & Anomaly Logs", "167"),
        ("Figure 7.13: System Administrator Access Key Portal", "167"),
        ("Figure 7.14: Enterprise Admin Security Command Center Overview", "168"),
        ("Figure 7.15: Attack Scenario Simulation & Threat Emulation Engine", "168"),
        ("Figure 7.16: Privacy-Preserving FedAvg Distributed Learning Node", "169"),
        ("Figure 7.17: Tamper-Evident Security Audit Logs & Event Trace", "169"),
        ("Figure 7.18: FastAPI Interactive Swagger / OpenAPI Specification", "170")
    ]
    for f_title, f_page in figures_list:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        run1 = p.add_run(f_title)
        run2 = p.add_run(f"\t{f_page}")
        run2.bold = True
    doc.add_page_break()

    # 8. List of Tables
    add_h1("LIST OF TABLES")
    tables_list = [
        ("Table 7.1: Comprehensive System Test Cases & Expected Results", "153"),
        ("Table 7.2: Empirical Machine Learning Benchmark Results (N = 900)", "155"),
        ("Table 7.3: Comparative Analysis: Proposed Framework vs. Base Paper", "159"),
        ("Table A.1: Key API Endpoints and Specifications", "191")
    ]
    for t_title, t_page in tables_list:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        run1 = p.add_run(t_title)
        run2 = p.add_run(f"\t{t_page}")
        run2.bold = True
    doc.add_page_break()

    # 9. List of Abbreviations
    add_h1("LIST OF ABBREVIATIONS")
    for abbr, full in report_content.PRELIMINARY["abbreviations"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run1 = p.add_run(abbr)
        run1.bold = True
        run2 = p.add_run(f"\t: {full}")
    doc.add_page_break()

    # ==========================================================================
    # CHAPTERS 1 TO 9
    # ==========================================================================
    all_chapters = [
        report_chapters_1_to_3.CHAPTER_1,
        report_chapters_1_to_3.CHAPTER_2,
        report_chapters_1_to_3.CHAPTER_3,
        report_chapters_4_to_6.CHAPTER_4,
        report_chapters_4_to_6.CHAPTER_5,
        report_chapters_4_to_6.CHAPTER_6,
        report_chapters_7_to_9.CHAPTER_7,
        report_chapters_7_to_9.CHAPTER_8,
        report_chapters_7_to_9.CHAPTER_9
    ]

    for chap in all_chapters:
        add_h1(chap["title"])
        for sec in chap["sections"]:
            add_h2(f"{sec['id']} {sec['title']}")
            for para in sec["content"].split("\n\n"):
                if para.startswith("|"):
                    # Render Markdown Table
                    lines = [l.strip() for l in para.split("\n") if l.strip()]
                    rows_data = []
                    for l in lines:
                        if "---" in l:
                            continue
                        cells = [c.strip() for c in l.split("|")[1:-1]]
                        rows_data.append(cells)
                    if rows_data:
                        t = doc.add_table(rows=len(rows_data), cols=len(rows_data[0]))
                        t.alignment = WD_TABLE_ALIGNMENT.CENTER
                        for r_idx, row in enumerate(rows_data):
                            for c_idx, val in enumerate(row):
                                cell = t.cell(r_idx, c_idx)
                                cell.text = val
                                set_cell_margins(cell, 80, 80, 100, 100)
                                if r_idx == 0:
                                    set_cell_shading(cell, "0284C7")
                                    for cp in cell.paragraphs:
                                        for cr in cp.runs:
                                            cr.bold = True
                                            cr.font.color.rgb = RGBColor(255, 255, 255)
                                            cr.font.size = Pt(9.5)
                                else:
                                    if r_idx % 2 == 1:
                                        set_cell_shading(cell, "F1F5F9")
                                    for cp in cell.paragraphs:
                                        for cr in cp.runs:
                                            cr.font.size = Pt(8.5)
                                            cr.font.color.rgb = RGBColor(15, 23, 42)
                        p_after = doc.add_paragraph()
                        p_after.paragraph_format.space_after = Pt(6)
                else:
                    add_p(para, space_after=6)

            # Check if section has associated figure
            if "figure" in sec:
                fig_info = sec["figure"]
                fig_file = fig_info["file"]
                fig_caption = fig_info["caption"]
                fig_path = os.path.join(DIAGRAMS_DIR, fig_file)
                if os.path.exists(fig_path):
                    add_img(fig_path, fig_caption, width=5.5)

        # In Chapter 7, also embed the live application screenshots!
        if chap["title"].startswith("CHAPTER 7"):
            add_h2("7.14 Live Application Deployment Screenshots")
            screenshots = [
                ("landing_page.png", "Figure 7.6: Framework Landing Page & Security Operations Portal"),
                ("login_page.png", "Figure 7.7: User Secure Login Portal with Adaptive MFA Guard"),
                ("register_page.png", "Figure 7.8: User Registration & Device Fingerprinting Enrollment"),
                ("user_dashboard.png", "Figure 7.9: User Real-Time Trust Score & Activity Monitoring Dashboard"),
                ("continuous_auth_page.png", "Figure 7.10: Continuous Behavioral Telemetry & Session Status Interface"),
                ("trust_policies_page.png", "Figure 7.11: Zero Trust Policy Matrix & Active Rule Engine"),
                ("security_events_page.png", "Figure 7.12: Security Incident Monitoring & Anomaly Logs"),
                ("admin_login_page.png", "Figure 7.13: System Administrator Access Key Portal"),
                ("admin_security_overview.png", "Figure 7.14: Enterprise Admin Security Command Center Overview"),
                ("admin_threat_emulation.png", "Figure 7.15: Attack Scenario Simulation & Threat Emulation Engine"),
                ("admin_federated_learning.png", "Figure 7.16: Privacy-Preserving FedAvg Distributed Learning Node"),
                ("admin_audit_logs.png", "Figure 7.17: Tamper-Evident Security Audit Logs & Event Trace"),
                ("fastapi_swagger_docs.png", "Figure 7.18: FastAPI Interactive Swagger / OpenAPI Specification")
            ]
            for s_file, s_cap in screenshots:
                s_path = os.path.join(SCREENSHOTS_DIR, s_file)
                if os.path.exists(s_path):
                    add_img(s_path, s_cap, width=5.5)

        doc.add_page_break()

    # ==========================================================================
    # REFERENCES
    # ==========================================================================
    add_h1("REFERENCES")
    refs_file = os.path.join(OUTPUT_DIR, "References.txt")
    if os.path.exists(refs_file):
        with open(refs_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        for line in lines:
            line = line.strip()
            if line and not line.startswith("="):
                add_p(line, space_after=4, size=10)
    doc.add_page_break()

    # ==========================================================================
    # APPENDICES
    # ==========================================================================
    add_h1(report_chapters_7_to_9.APPENDICES["title"])
    for sec in report_chapters_7_to_9.APPENDICES["sections"]:
        add_h2(f"{sec['id']}: {sec['title']}")
        for para in sec["content"].split("\n\n"):
            if para.startswith("|"):
                lines = [l.strip() for l in para.split("\n") if l.strip()]
                rows_data = []
                for l in lines:
                    if "---" in l:
                        continue
                    cells = [c.strip() for c in l.split("|")[1:-1]]
                    rows_data.append(cells)
                if rows_data:
                    t = doc.add_table(rows=len(rows_data), cols=len(rows_data[0]))
                    t.alignment = WD_TABLE_ALIGNMENT.CENTER
                    for r_idx, row in enumerate(rows_data):
                        for c_idx, val in enumerate(row):
                            cell = t.cell(r_idx, c_idx)
                            cell.text = val
                            set_cell_margins(cell, 80, 80, 100, 100)
                            if r_idx == 0:
                                set_cell_shading(cell, "0284C7")
                                for cp in cell.paragraphs:
                                    for cr in cp.runs:
                                        cr.bold = True
                                        cr.font.color.rgb = RGBColor(255, 255, 255)
                                        cr.font.size = Pt(9)
                            else:
                                if r_idx % 2 == 1:
                                    set_cell_shading(cell, "F1F5F9")
                                for cp in cell.paragraphs:
                                    for cr in cp.runs:
                                        cr.font.size = Pt(8)
                                        cr.font.color.rgb = RGBColor(15, 23, 42)
                    p_after = doc.add_paragraph()
                    p_after.paragraph_format.space_after = Pt(6)
            elif para.startswith("```"):
                # Code snippet
                code_text = para.replace("```sql", "").replace("```bash", "").replace("```", "").strip()
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.left_indent = Inches(0.3)
                run = p.add_run(code_text)
                run.font.name = 'Consolas'
                run.font.size = Pt(8.5)
                run.font.color.rgb = RGBColor(30, 41, 59)
            else:
                add_p(para, space_after=6)

    # Save document
    doc.save(DOCX_PATH)
    print(f"[SUCCESS] Editable Word report successfully generated at: {DOCX_PATH}")

if __name__ == '__main__':
    create_docx()
