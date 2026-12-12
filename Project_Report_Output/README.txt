================================================================================
B.TECH FINAL-YEAR MAJOR PROJECT REPORT DELIVERABLE PACKAGE
PROJECT: ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS MULTI-FACTOR AUTHENTICATION
================================================================================

This folder ("Project_Report_Output") contains the complete, university-standard B.Tech
Computer Science and Engineering Major Project Report deliverables prepared in accordance
with academic guidelines, IEEE formatting standards, and NIST SP 800-207 Zero Trust Architecture.

--------------------------------------------------------------------------------
1. DELIVERABLE FILE INVENTORY
--------------------------------------------------------------------------------

1. Adaptive_Zero_Trust_AI_Project_Report.pdf
   - Complete, publication-quality, print-ready B.Tech Major Project Report in PDF format.
   - Formatted in A4, Times New Roman, 1.5 line spacing, 1-inch margins, justified text.
   - Includes Roman numeral pagination for preliminary sections and Arabic numerals for Chapters 1-9.
   - Fully illustrated with high-resolution 300 DPI system architecture diagrams and live screenshots.

2. Adaptive_Zero_Trust_AI_Project_Report.docx
   - Fully editable Microsoft Word (.docx) document corresponding exactly to the final PDF report.
   - Contains formatted headings, academic front matter, complete chapters, equations, tables,
     and embedded high-resolution graphics.
   - Allows students and project coordinators to customize personal details (Student Name, Roll Number,
     Supervisor / Guide Name, College / University Department, and Academic Year).

3. Architecture_Diagrams/
   - Directory containing all 18 standalone high-resolution (300 DPI) technical diagrams:
     * fig_4_1_system_architecture.png       - Multi-Tier System Architecture (Next.js, FastAPI, AI, DB)
     * fig_4_2_system_workflow.png           - End-to-End Zero Trust Access Evaluation Workflow
     * fig_4_3_use_case_diagram.png          - System Use Case Diagram (User, Admin, Attacker)
     * fig_4_4_dfd_level_0.png               - Context-Level Data Flow Diagram (DFD Level 0)
     * fig_4_5_dfd_level_1.png               - Detailed Data Flow Diagram (DFD Level 1)
     * fig_4_6_er_diagram.png                - Relational Entity-Relationship (ER) Schema Diagram
     * fig_4_8_auth_workflow.png             - Multi-Stage Adaptive Authentication Pipeline
     * fig_4_9_adaptive_mfa_workflow.png     - Risk-Based Adaptive Step-Up MFA & Challenge Workflow
     * fig_4_10_zero_trust_access.png        - NIST SP 800-207 Zero Trust Access Control Decision
     * fig_4_11_trust_score_architecture.png - Multi-Factor Trust Score Weight Distribution
     * fig_4_12_dual_model_architecture.png  - Dual-Model NetFlow & Behavioral Anomaly Architecture
     * fig_4_13_sequence_diagram.png         - Continuous Authentication Sequence Diagram (CARTA Cycle)
     * fig_4_14_activity_diagram.png         - User Request Evaluation Activity State Diagram
     * fig_7_1_model_benchmark.png           - Machine Learning Classifier Benchmark Comparison
     * fig_7_2_confusion_matrix.png          - Confusion Matrix of Best Model (Gradient Boosting)
     * fig_7_3_feature_importance.png        - Top Gini Feature Importance Distribution
     * fig_7_4_base_paper_comparison.png     - Comparative Analysis: Proposed Framework vs Base Paper
     * fig_7_5_latency_comparison.png        - Real Inference Latency Comparison (Logarithmic Scale)

4. Project_Screenshots/
   - Directory containing actual application screenshots extracted from the live Next.js / FastAPI system:
     * landing_page.png                      - Framework Landing Page & Security Operations Portal
     * login_page.png                        - User Secure Login with Adaptive MFA Guard
     * register_page.png                     - User Registration & Device Fingerprinting Enrollment
     * user_dashboard.png                    - User Real-Time Trust Score & Activity Monitoring
     * continuous_auth_page.png              - Continuous Behavioral Telemetry & Session Status
     * trust_policies_page.png               - Zero Trust Policy Matrix & Active Rule Engine
     * security_events_page.png              - Security Incident Monitoring & Anomaly Logs
     * admin_login_page.png                  - System Administrator Access Key Portal
     * admin_security_overview.png           - Enterprise Admin Security Command Center
     * admin_threat_emulation.png            - Attack Scenario Simulation & Emulation Engine
     * admin_federated_learning.png          - Privacy-Preserving FedAvg Distributed Learning Node
     * admin_audit_logs.png                  - Tamper-Evident Security Audit Logs & Event Trace
     * fastapi_swagger_docs.png              - FastAPI Interactive Swagger / OpenAPI Specification

5. References.txt
   - Complete, verified academic bibliography formatted strictly in IEEE citation style.

6. README.txt
   - This comprehensive instructions and guide document.

--------------------------------------------------------------------------------
2. CUSTOMIZING THE EDITABLE WORD REPORT (.DOCX)
--------------------------------------------------------------------------------

To customize candidate details for college submission:
1. Open `Adaptive_Zero_Trust_AI_Project_Report.docx` in Microsoft Word, LibreOffice Writer, or Google Docs.
2. On the Cover Page and Certificate Page, update the following placeholders:
   - [Candidate Name] -> Your Full Name (e.g., K. Baba Kullayappa)
   - [Hall Ticket / Roll No.] -> Your University Registration Number
   - [Project Supervisor / Guide] -> Assistant Professor / Guide Name & Designation
   - [Head of Department] -> Professor & Head of CSE Department
   - [College / University Name] -> Your Institution Name & Location
   - [Academic Year] -> 2025 - 2026
3. Save the document. To re-export to PDF from Word:
   - File -> Save As -> Select "PDF (*.pdf)" -> Save.

--------------------------------------------------------------------------------
3. REGENERATING DIAGRAMS AND REPORT VIA PYTHON
--------------------------------------------------------------------------------

The project root contains automated Python generators:
- To regenerate all architecture diagrams:
  python generate_diagrams.py

- To rebuild the PDF and DOCX reports:
  python build_academic_report.py

Requirements:
- Python 3.10+
- reportlab >= 4.0.0
- python-docx >= 1.1.0
- matplotlib >= 3.8.0
- pillow >= 10.0.0

All data points, confusion matrices, accuracy numbers (100.0%), and inference times (0.003 ms)
in the report originate directly from the actual CICIDS2026 trained model pipeline
(`backend/models/evaluation_results.json`) and the actual system database schema.
================================================================================
