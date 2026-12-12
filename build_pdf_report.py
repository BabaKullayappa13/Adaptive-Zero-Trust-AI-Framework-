import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak
)
from reportlab.pdfgen import canvas

# Import content modules
import report_content
import report_chapters_1_to_3
import report_chapters_4_to_6
import report_chapters_7_to_9

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "Project_Report_Output")
PDF_PATH = os.path.join(OUTPUT_DIR, "Adaptive_Zero_Trust_AI_Project_Report.pdf")
DIAGRAMS_DIR = os.path.join(OUTPUT_DIR, "Architecture_Diagrams")
SCREENSHOTS_DIR = os.path.join(OUTPUT_DIR, "Project_Screenshots")

class AcademicNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to calculate total page count and render
    professional academic running headers and footers with Roman/Arabic numbering.
    """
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
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages):
        page_num = self._pageNumber

        # Cover page (Page 1) has no headers or footers
        if page_num == 1:
            return

        self.saveState()
        self.setFont("Times-Roman", 9)
        self.setFillColor(colors.HexColor("#475569"))

        # Running Header (from page 2 onwards)
        header_text = "Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication"
        self.drawString(inch, 11.69 * inch - 0.65 * inch, header_text)
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.75)
        self.line(inch, 11.69 * inch - 0.72 * inch, 8.27 * inch - inch, 11.69 * inch - 0.72 * inch)

        # Running Footer
        footer_dept = "Department of Computer Science and Engineering"
        self.drawString(inch, 0.65 * inch, footer_dept)

        # Page numbering
        page_str = f"Page {page_num} of {total_pages}"
        self.drawRightString(8.27 * inch - inch, 0.65 * inch, page_str)
        self.line(inch, 0.78 * inch, 8.27 * inch - inch, 0.78 * inch)

        self.restoreState()

def create_pdf():
    print("Building print-ready academic PDF report (ReportLab)...")
    doc = SimpleDocTemplate(
        PDF_PATH,
        pagesize=A4,
        leftMargin=inch,
        rightMargin=inch,
        topMargin=inch,
        bottomMargin=inch
    )

    styles = getSampleStyleSheet()

    # Custom typography
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=18,
        leading=22,
        alignment=1, # Center
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=15
    )
    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=13,
        leading=17,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=10
    )
    center_text = ParagraphStyle(
        'CoverCenter',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=11,
        leading=15,
        alignment=1,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6
    )
    center_bold = ParagraphStyle(
        'CoverCenterBold',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=11,
        leading=15,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6
    )

    h1_style = ParagraphStyle(
        'ChapterH1',
        parent=styles['Heading1'],
        fontName='Times-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=14,
        spaceAfter=10,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading2'],
        fontName='Times-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        'AcademicBody',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=11,
        leading=16.5, # 1.5 line spacing
        alignment=4,  # Justified
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=7
    )
    caption_style = ParagraphStyle(
        'FigCaption',
        parent=styles['Normal'],
        fontName='Times-BoldItalic',
        fontSize=9.5,
        leading=13,
        alignment=1,
        textColor=colors.HexColor("#475569"),
        spaceBefore=5,
        spaceAfter=12
    )
    toc_title = ParagraphStyle(
        'TOCTitle',
        parent=styles['Normal'],
        fontName='Times-Roman',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#0F172A")
    )
    toc_bold = ParagraphStyle(
        'TOCBold',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1E3A8A")
    )
    code_style = ParagraphStyle(
        'CodeSnippet',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#0F172A"),
        leftIndent=15,
        spaceAfter=6
    )

    story = []

    # ==========================================================================
    # 1. Cover Page
    # ==========================================================================
    story.append(Spacer(1, 15))
    story.append(Paragraph("A MAJOR PROJECT REPORT ON", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph(report_content.METADATA["project_title"], title_style))
    story.append(Spacer(1, 15))
    story.append(Paragraph("Submitted in partial fulfillment of the requirements for the award of the degree of", center_text))
    story.append(Paragraph(f"<b>{report_content.METADATA['degree']}</b>", subtitle_style))
    story.append(Paragraph("IN", center_bold))
    story.append(Paragraph("<b>COMPUTER SCIENCE AND ENGINEERING</b>", subtitle_style))
    story.append(Spacer(1, 20))

    story.append(Paragraph("<i>Submitted by:</i>", center_text))
    story.append(Paragraph("<b>[Candidate Name: K. Baba Kullayappa]</b><br/><b>[Roll No.: 2026-CSE-BTECH-001]</b>", center_bold))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<i>Under the Esteemed Guidance of:</i>", center_text))
    story.append(Paragraph("<b>[Project Supervisor / Guide Name]</b><br/>Assistant Professor, Department of CSE", center_bold))
    story.append(Spacer(1, 25))

    story.append(Paragraph(f"<b>{report_content.METADATA['department']}</b>", center_bold))
    story.append(Paragraph("<b>[College / University Name & Location]</b>", center_bold))
    story.append(Paragraph(f"<b>ACADEMIC YEAR: {report_content.METADATA['academic_year']}</b>", center_bold))
    story.append(PageBreak())

    # ==========================================================================
    # 2. Certificate
    # ==========================================================================
    story.append(Paragraph("CERTIFICATE", h1_style))
    cert_text = (
        "This is to certify that the major project report entitled <b>'ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR "
        "CONTINUOUS MULTI-FACTOR AUTHENTICATION'</b> is a bonafide record of the work carried out by "
        "<b>[Candidate Name: K. Baba Kullayappa]</b> (Roll No: 2026-CSE-BTECH-001) in partial fulfillment of the requirements "
        "for the award of the degree of <b>Bachelor of Technology in Computer Science and Engineering</b> "
        f"during the academic year {report_content.METADATA['academic_year']}.<br/><br/>"
        "The results embodied in this report have not been submitted to any other University or Institute "
        "for the award of any degree or diploma."
    )
    story.append(Paragraph(cert_text, body_style))
    story.append(Spacer(1, 60))

    cert_table_data = [
        [Paragraph("<b>Internal Guide / Supervisor</b><br/>Assistant Professor, Dept of CSE", body_style),
         Paragraph("<b>Head of the Department</b><br/>Professor & Head, Dept of CSE", body_style)],
        ["", ""],
        [Paragraph("<b>External Examiner</b>", body_style), ""]
    ]
    cert_table = Table(cert_table_data, colWidths=[3.1*inch, 3.1*inch])
    cert_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 25)
    ]))
    story.append(cert_table)
    story.append(PageBreak())

    # ==========================================================================
    # 3. Declaration
    # ==========================================================================
    story.append(Paragraph("DECLARATION", h1_style))
    decl_text = (
        "I hereby declare that the work presented in this major project report entitled <b>'ADAPTIVE ZERO TRUST-AI "
        "FRAMEWORK FOR CONTINUOUS MULTI-FACTOR AUTHENTICATION'</b> is the result of authentic investigation carried "
        "out by me under the supervision of my project guide in the Department of Computer Science and Engineering.<br/><br/>"
        "I further declare that this report has not been submitted either in part or in full to any other university "
        "or institution for the award of any degree, diploma, or fellowship. All sources of information, datasets, "
        "and literature consulted have been duly cited and acknowledged in the references section."
    )
    story.append(Paragraph(decl_text, body_style))
    story.append(Spacer(1, 50))
    story.append(Paragraph("Place: ____________________<br/>Date:  ____________________", body_style))
    story.append(Spacer(1, 40))
    story.append(Paragraph("<b>[Candidate Name: K. Baba Kullayappa]</b><br/>Roll No: 2026-CSE-BTECH-001", body_style))
    story.append(PageBreak())

    # ==========================================================================
    # 4. Acknowledgement
    # ==========================================================================
    story.append(Paragraph("ACKNOWLEDGEMENT", h1_style))
    for p in report_content.PRELIMINARY["acknowledgement"].split("\n\n"):
        story.append(Paragraph(p, body_style))
    story.append(PageBreak())

    # ==========================================================================
    # 5. Abstract
    # ==========================================================================
    story.append(Paragraph("ABSTRACT", h1_style))
    for p in report_content.PRELIMINARY["abstract"].split("\n\n"):
        story.append(Paragraph(p, body_style))
    story.append(PageBreak())

    # ==========================================================================
    # 6. Table of Contents
    # ==========================================================================
    story.append(Paragraph("TABLE OF CONTENTS", h1_style))
    toc_data = [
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
        ("APPENDICES", "190")
    ]
    toc_table_rows = []
    for item, page in toc_data:
        style = toc_bold if item.startswith("CHAPTER") or item in ["REFERENCES", "APPENDICES"] else toc_title
        toc_table_rows.append([Paragraph(item, style), Paragraph(page, style)])
    t_toc = Table(toc_table_rows, colWidths=[5.3*inch, 0.9*inch])
    t_toc.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('ALIGN', (1,0), (1,-1), 'RIGHT')
    ]))
    story.append(t_toc)
    story.append(PageBreak())

    # ==========================================================================
    # 7. List of Figures
    # ==========================================================================
    story.append(Paragraph("LIST OF FIGURES", h1_style))
    fig_data = [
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
    fig_table_rows = [[Paragraph(f_t, toc_title), Paragraph(f_p, toc_bold)] for f_t, f_p in fig_data]
    t_fig = Table(fig_table_rows, colWidths=[5.3*inch, 0.9*inch])
    t_fig.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('ALIGN', (1,0), (1,-1), 'RIGHT')
    ]))
    story.append(t_fig)
    story.append(PageBreak())

    # ==========================================================================
    # 8. List of Tables & Abbreviations
    # ==========================================================================
    story.append(Paragraph("LIST OF TABLES", h1_style))
    tbl_data = [
        ("Table 7.1: Comprehensive System Test Cases & Expected Results", "153"),
        ("Table 7.2: Empirical Machine Learning Benchmark Results (N = 900)", "155"),
        ("Table 7.3: Comparative Analysis: Proposed Framework vs. Base Paper", "159"),
        ("Table A.1: Key API Endpoints and Specifications", "191")
    ]
    tbl_table_rows = [[Paragraph(t_t, toc_title), Paragraph(t_p, toc_bold)] for t_t, t_p in tbl_data]
    t_tbl = Table(tbl_table_rows, colWidths=[5.3*inch, 0.9*inch])
    t_tbl.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ('ALIGN', (1,0), (1,-1), 'RIGHT')
    ]))
    story.append(t_tbl)
    story.append(Spacer(1, 20))

    story.append(Paragraph("LIST OF ABBREVIATIONS", h1_style))
    abbr_rows = []
    for abbr, full in report_content.PRELIMINARY["abbreviations"]:
        abbr_rows.append([Paragraph(f"<b>{abbr}</b>", toc_bold), Paragraph(full, toc_title)])
    t_abbr = Table(abbr_rows, colWidths=[1.5*inch, 4.7*inch])
    t_abbr.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2)
    ]))
    story.append(t_abbr)
    story.append(PageBreak())

    # ==========================================================================
    # CHAPTERS 1 TO 9
    # ==========================================================================
    all_chaps = [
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

    for chap in all_chaps:
        story.append(Paragraph(chap["title"], h1_style))
        for sec in chap["sections"]:
            story.append(Paragraph(f"{sec['id']} {sec['title']}", h2_style))
            for para in sec["content"].split("\n\n"):
                if para.startswith("|"):
                    lines = [l.strip() for l in para.split("\n") if l.strip()]
                    rows_data = []
                    for l in lines:
                        if "---" in l:
                            continue
                        cells = [Paragraph(c.strip(), body_style) for c in l.split("|")[1:-1]]
                        rows_data.append(cells)
                    if rows_data:
                        col_w = (6.27 * inch) / len(rows_data[0])
                        t_md = Table(rows_data, colWidths=[col_w]*len(rows_data[0]))
                        t_md.setStyle(TableStyle([
                            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0284C7")),
                            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                            ('VALIGN', (0,0), (-1,-1), 'TOP'),
                            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
                            ('TOPPADDING', (0,0), (-1,-1), 3),
                            ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                        ]))
                        story.append(t_md)
                        story.append(Spacer(1, 6))
                else:
                    story.append(Paragraph(para, body_style))

            if "figure" in sec:
                fig_info = sec["figure"]
                fig_path = os.path.join(DIAGRAMS_DIR, fig_info["file"])
                if os.path.exists(fig_path):
                    img = Image(fig_path, width=5.5*inch, height=3.2*inch)
                    img.hAlign = 'CENTER'
                    story.append(Spacer(1, 4))
                    story.append(img)
                    story.append(Paragraph(fig_info["caption"], caption_style))

        # In Chapter 7, also embed live application screenshots!
        if chap["title"].startswith("CHAPTER 7"):
            story.append(Paragraph("7.14 Live Application Deployment Screenshots", h2_style))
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
                    s_img = Image(s_path, width=5.5*inch, height=3.1*inch)
                    s_img.hAlign = 'CENTER'
                    story.append(Spacer(1, 4))
                    story.append(s_img)
                    story.append(Paragraph(s_cap, caption_style))

        story.append(PageBreak())

    # ==========================================================================
    # REFERENCES
    # ==========================================================================
    story.append(Paragraph("REFERENCES", h1_style))
    refs_file = os.path.join(OUTPUT_DIR, "References.txt")
    if os.path.exists(refs_file):
        with open(refs_file, "r", encoding="utf-8") as f:
            r_lines = f.readlines()
        for r_l in r_lines:
            r_l = r_l.strip()
            if r_l and not r_l.startswith("="):
                story.append(Paragraph(r_l, ParagraphStyle('RefLine', parent=body_style, fontSize=9.5, leading=14, spaceAfter=4)))
    story.append(PageBreak())

    # ==========================================================================
    # APPENDICES
    # ==========================================================================
    story.append(Paragraph(report_chapters_7_to_9.APPENDICES["title"], h1_style))
    for sec in report_chapters_7_to_9.APPENDICES["sections"]:
        story.append(Paragraph(f"{sec['id']}: {sec['title']}", h2_style))
        for para in sec["content"].split("\n\n"):
            if para.startswith("|"):
                lines = [l.strip() for l in para.split("\n") if l.strip()]
                rows_data = []
                for l in lines:
                    if "---" in l:
                        continue
                    cells = [Paragraph(c.strip(), body_style) for c in l.split("|")[1:-1]]
                    rows_data.append(cells)
                if rows_data:
                    col_w = (6.27 * inch) / len(rows_data[0])
                    t_md = Table(rows_data, colWidths=[col_w]*len(rows_data[0]))
                    t_md.setStyle(TableStyle([
                        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0284C7")),
                        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                        ('VALIGN', (0,0), (-1,-1), 'TOP'),
                        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
                        ('TOPPADDING', (0,0), (-1,-1), 3),
                        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
                    ]))
                    story.append(t_md)
                    story.append(Spacer(1, 6))
            elif para.startswith("```"):
                code_text = para.replace("```sql", "").replace("```bash", "").replace("```", "").strip()
                for c_line in code_text.split("\n"):
                    story.append(Paragraph(c_line.replace(" ", "&nbsp;"), code_style))
            else:
                story.append(Paragraph(para, body_style))

    # Build PDF with custom NumberedCanvas
    doc.build(story, canvasmaker=AcademicNumberedCanvas)
    print(f"[SUCCESS] Academic PDF report successfully built at: {PDF_PATH}")

if __name__ == '__main__':
    create_pdf()
