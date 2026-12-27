"""
Academic Report Metadata, Preliminary Pages, Lists, References, and Verification Tables
for the B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security.
"""

METADATA = {
    "project_title": (
        "ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS MULTI-FACTOR "
        "AUTHENTICATION IN HYBRID CLOUD SECURITY"
    ),
    "short_title": "Adaptive Zero Trust-AI Framework for Continuous MFA",
    "degree": "BACHELOR OF TECHNOLOGY",
    "branch": "COMPUTER SCIENCE AND ENGINEERING",
    "department": "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING",
    "academic_year": "2025 - 2026",
    "document_ref": "BTECH-CSE-42-AZTAIF-2026",
    "classification": "Major Project Report (B.Tech IV Year - II Semester)",
    "candidate_name": "[Candidate Name]",
    "roll_number": "[Roll Number]",
    "guide_name": "[Project Supervisor / Guide Name]",
    "guide_designation": "[Designation, Department of CSE]",
    "hod_name": "[Head of Department Name]",
    "institution_name": "[College / University Name]",
    "institution_location": "[City, State]",
}

PRELIMINARY = {
    "abstract": (
        "Enterprise cloud computing and distributed remote operations have rendered traditional "
        "perimeter-based network defenses inadequate. Conventional authentication systems verify user "
        "identity once at session initiation using static passwords or one-time Multi-Factor Authentication "
        "(MFA) prompts, leaving active sessions exposed to credential theft, token hijacking, lateral "
        "movement, and unattended-terminal abuse. To address these limitations, this project presents the "
        "architecture, implementation, and empirical evaluation of an Adaptive Zero Trust-AI Framework for "
        "Continuous Multi-Factor Authentication in Hybrid Cloud Security.\n\n"
        "Aligned with NIST SP 800-207 Zero Trust Architecture (ZTA) and Gartner's Continuous Adaptive Risk "
        "and Trust Assessment (CARTA) model, the framework establishes a four-tier architecture comprising "
        "a Next.js 14.2 TypeScript client console and continuous behavioral telemetry agent, a same-origin "
        "Next.js Backend-for-Frontend (BFF) and FastAPI 0.115 Policy Enforcement Point (PEP), an autonomous "
        "Policy Decision Point (PDP) integrating dual-layer machine learning models, and persistent state "
        "storage backed by Neon Cloud PostgreSQL with automatic local SQLite fallback.\n\n"
        "Identity provisioning and recovery integrate Neon Auth for cryptographic email OTP delivery alongside "
        "mandatory strong-password enforcement, bcrypt credential hashing, and a user-defined 6-digit Secure "
        "PIN protected by HttpOnly reset cookies, rate-limiting buckets, and server-side token revocation. During "
        "active sessions, asynchronous Document Object Model (DOM) keystroke, mouse, focus, and idle telemetry "
        "drives an unsupervised Isolation Forest detector and a nine-factor continuous trust/risk scoring "
        "engine. Suspicious behavioral drift triggers step-up verification or an immediate HTTP 423 session "
        "inactivity lock.\n\n"
        "Network flow threat classification is benchmarked over a verified 500,000-record stratified "
        "CICIDS2017 Unified Multi-Class Dataset spanning 78 numerical flow features across 13 original attack "
        "categories and 4 extended 2026 attack variants. Advancing from our Phase I Recursive Feature Elimination "
        "(RFE-15 + PCA-10) HistGradientBoosting baseline (92.36% 17-class accuracy, 99.97% binary accuracy) to a "
        "leak-free Phase II pipeline retaining 70 non-zero-variance raw attributes plus 12 kinematic flow ratios "
        "(82 engineered features) with Optuna hyperparameter optimization across 7 models and ensembles, the "
        "selected XGBoost + LightGBM + CatBoost Soft-Voting Ensemble achieves 96.72% 17-class accuracy (96.70% "
        "weighted F1, 95.42% macro F1, 0.9991 macro OvR ROC-AUC) and 100.00% binary benign-vs-attack detection "
        "(35,808 TP / 39,192 TN / 0 FP / 0 FN, 0.2651 ms per-flow test batch latency), paired with SHAP-aligned "
        "plain-English Explainable AI (XAI) records. Modules lacking live external infrastructure—including the "
        "local four-partition FedAvg prototype, hybrid-cloud gateway simulator, and untagged image inspection "
        "endpoint—are transparently scoped and labeled without fabricated results. Verification across Next.js "
        "production builds (41/41 routes), automated backend test suites, and end-to-end Chromium browser execution "
        "(12/12 specs) confirms security correctness, auditability, and operational stability."
    ),
    "acknowledgement": (
        "The completion of this B.Tech final-year major project report reflects the sustained academic guidance, "
        "institutional support, and constructive technical feedback received throughout the project lifecycle.\n\n"
        "First, sincere gratitude is expressed to [Project Supervisor / Guide Name], [Designation], Department of "
        "Computer Science and Engineering, [College / University Name], for rigorous technical mentoring, review "
        "of security threat models, and continuous encouragement during system architecture, empirical model "
        "evaluation, and documentation preparation.\n\n"
        "Respectful thanks are extended to [Head of Department Name], Professor and Head of the Department of "
        "Computer Science and Engineering, as well as the Principal and management of [College / University Name], "
        "for providing computational laboratories, institutional facilities, and an academic research environment "
        "conducive to engineering innovation.\n\n"
        "Appreciation is also extended to the departmental project evaluation committee, faculty coordinators, and "
        "laboratory staff for their timely suggestions during review milestones, and to family members and peers "
        "whose patience and support made this work possible."
    ),
    "declaration": (
        "I hereby declare that the major project work titled \"ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS "
        "MULTI-FACTOR AUTHENTICATION IN HYBRID CLOUD SECURITY\" submitted to [College / University Name] in "
        "partial fulfillment of the requirements for the award of the degree of Bachelor of Technology in "
        "Computer Science and Engineering is an authentic record of engineering research and software "
        "development carried out under the supervision of [Project Supervisor / Guide Name].\n\n"
        "All architectural designs, source code implementations, empirical benchmarks, security verifications, "
        "and dataset boundaries reported in this document reflect actual implemented artifacts verified within the "
        "project repository. Wherever published algorithms, external frameworks, or simulated prototype components "
        "are referenced, they have been explicitly cited and distinguished from production functionality. This "
        "report has not been submitted elsewhere for any degree, diploma, or academic award."
    ),
    "abbreviations": [
        ("ABAC", "Attribute-Based Access Control"),
        ("API", "Application Programming Interface"),
        ("AUC", "Area Under the ROC Curve"),
        ("BFF", "Backend-for-Frontend"),
        ("CARTA", "Continuous Adaptive Risk and Trust Assessment"),
        ("CICIDS", "Canadian Institute for Cybersecurity Intrusion Detection System"),
        ("CSRF", "Cross-Site Request Forgery"),
        ("CSP", "Content Security Policy"),
        ("DFD", "Data Flow Diagram"),
        ("DOM", "Document Object Model"),
        ("EdDSA", "Edwards-Curve Digital Signature Algorithm"),
        ("ER", "Entity-Relationship"),
        ("FedAvg", "Federated Averaging"),
        ("FN / FP", "False Negative / False Positive"),
        ("FNR / FPR", "False Negative Rate / False Positive Rate"),
        ("GBDT", "Gradient Boosted Decision Trees"),
        ("HSTS", "HTTP Strict Transport Security"),
        ("HTTP 423", "HTTP Locked Status Code (Session Inactivity Lock)"),
        ("IAM", "Identity and Access Management"),
        ("IDS", "Intrusion Detection System"),
        ("IST", "Indian Standard Time (Asia/Kolkata, UTC+05:30)"),
        ("JWKS", "JSON Web Key Set"),
        ("JWT", "JSON Web Token"),
        ("MFA", "Multi-Factor Authentication"),
        ("mTLS", "Mutual Transport Layer Security"),
        ("NIST", "National Institute of Standards and Technology"),
        ("OTP", "One-Time Password"),
        ("PCA", "Principal Component Analysis"),
        ("PDP", "Policy Decision Point"),
        ("PEP", "Policy Enforcement Point"),
        ("PIN", "Personal Identification Number (6-Digit Secret Factor)"),
        ("RBAC", "Role-Based Access Control"),
        ("RFE", "Recursive Feature Elimination"),
        ("SHAP", "SHapley Additive exPlanations"),
        ("SQL", "Structured Query Language"),
        ("SVM", "Support Vector Machine"),
        ("UI / UX", "User Interface / User Experience"),
        ("XAI", "Explainable Artificial Intelligence"),
        ("ZTA", "Zero Trust Architecture"),
    ],
}

LIST_OF_FIGURES = [
    ("Figure 5.1", "Overall 4-Tier Adaptive Zero Trust-AI System Architecture", "fig_5_1_system_architecture.png"),
    ("Figure 5.2", "Proposed SecurityEventPipeline End-to-End Enforcement Architecture", "fig_5_2_framework_pipeline.png"),
    ("Figure 5.3", "Context Data Flow Diagram (DFD Level 0)", "fig_5_3_dfd_level_0.png"),
    ("Figure 5.4", "Level 1 Data Flow Diagram (DFD Level 1)", "fig_5_4_dfd_level_1.png"),
    ("Figure 5.5", "UML Use Case Diagram for Operator, Administrator, Neon Auth, and AI Engine", "fig_5_5_use_case_diagram.png"),
    ("Figure 5.6", "UML Activity Diagram for Continuous Session Lifecycle & Adaptive Enforcement", "fig_5_6_activity_diagram.png"),
    ("Figure 5.7", "UML Sequence Diagram Across Authentication, Heartbeat, AI Scoring, and Admin Audit", "fig_5_7_sequence_diagram.png"),
    ("Figure 5.8", "Entity-Relationship (ER) Diagram of Core PostgreSQL / SQLite Tables", "fig_5_8_er_diagram.png"),
    ("Figure 5.9", "Secure PIN Reset Workflow Using Neon Auth Sign-In OTP & HttpOnly Server Session", "fig_5_9_auth_and_pin_recovery_workflow.png"),
    ("Figure 5.10", "Dual-Stream AI/ML Risk Scoring and Private/Public Hybrid Cloud ZTA Decision Flow", "fig_5_10_ml_and_zta_workflow.png"),
    ("Figure 7.1", "17-Class Distribution in CICIDS2017 Unified Dataset (500,000 Flows)", "fig_7_1_dataset_class_distribution.png"),
    ("Figure 7.2", "17-Class CICIDS2017 Phase II Multi-Classifier Benchmark vs. Phase I Baseline (75,000 Held-Out Test)", "fig_7_2_model_benchmark_comparison.png"),
    ("Figure 7.3", "Binary Confusion Matrix & Per-Class F1-Score Evaluation (XGBoost + LightGBM + CatBoost Soft-Voting)", "fig_7_3_confusion_matrix.png"),
    ("Figure 7.4", "Top 15 Selected Features Across the 82-Feature Phase II Pipeline", "fig_7_4_rfe_feature_importance.png"),
    ("Figure 7.5", "Base Paper Comparison & Phase II Per-Flow Inference Latency Analysis", "fig_7_5_base_paper_and_latency.png"),
    ("Figure 8.1", "Public Landing Portal & Zero Trust Platform Entry Interface", "landing_page.png"),
    ("Figure 8.2", "User Registration Screen with Real-Time 5-Rule Strong Password Checklist", "register_page.png"),
    ("Figure 8.3", "Operator Login Interface with Password Visibility & Forgot Password Recovery", "login_page.png"),
    ("Figure 8.4", "Neon Auth Password Recovery & Email OTP Verification Flow", "forgot_password_otp.png"),
    ("Figure 8.5", "Post-Registration 6-Digit Secure PIN Setup & Bcrypt Enrollment Confirmation", "setup_secure_pin_success.png"),
    ("Figure 8.6", "Self-Service Secure PIN Reset Confirmation Bound to Neon Auth OTP Session", "reset_secure_pin_success.png"),
    ("Figure 8.7", "Authenticated Operator Command Center Dashboard with Live Trust Telemetry", "user_dashboard.png"),
    ("Figure 8.8", "User Security Profile Modal (Identity, Registration Date, MFA & Session View)", "user_profile_modal.png"),
    ("Figure 8.9", "Continuous Authentication Console & Real-Time Behavioral Telemetry Monitor", "continuous_auth_page.png"),
    ("Figure 8.10", "HTTP 423 Session Inactive & Locked Overlay Requiring 6-Digit Secret PIN Unlock", "session_locked_modal.png"),
    ("Figure 8.11", "User Audit Activities Console with User-Scoped English Activity Summaries", "user_audit_activities.png"),
    ("Figure 8.12", "Administrator Operations Portal Login & Explicit Authentication Feedback", "admin_login_page.png"),
    ("Figure 8.13", "Administrator SOC Command Center Overview & Real-Time Posture Metrics", "admin_security_overview.png"),
    ("Figure 8.14", "Admin Live Threat Feed & Searchable Zero Trust User Sessions Panel", "admin_live_threat_feed.png"),
    ("Figure 8.15", "Admin Threat Simulation & Response Lab with Real-Time Policy Enforcement", "admin_threat_simulation.png"),
    ("Figure 8.16", "Admin User Management Console Demonstrating Safe Confirmation & Account Deletion", "admin_users_deleted.png"),
    ("Figure 8.17", "Admin Immutable Audit Trail with Asia/Kolkata Timestamps & English Reason Explanations", "admin_audit_logs.png"),
    ("Figure 8.18", "Admin AI Monitoring & CICIDS2017 Dataset Intelligence Dashboard (Phase I Baseline Capture)", "admin_xai_dataset_intel.png"),
    ("Figure 8.19", "Hybrid Cloud Security Gateway Topology & Private/Public Risk Posture", "admin_cloud_gateways.png"),
    ("Figure 8.20", "Federated Learning Prototype Console & Round Progression Telemetry", "admin_federated_learning.png"),
    ("Figure 8.21", "FastAPI OpenAPI / Swagger Documentation Portal Verification", "fastapi_swagger_docs.png"),
]

LIST_OF_TABLES = [
    ("Table 2.1", "Comparative Analysis of Published Research Works vs. Implemented Framework"),
    ("Table 3.1", "Technical Comparison Between Existing Static Security Systems and Proposed Framework"),
    ("Table 4.1", "Minimum & Recommended Hardware Specifications"),
    ("Table 4.2", "Verified Software Stack & Exact Dependency Versions"),
    ("Table 4.3", "Core Functional Requirements Specification"),
    ("Table 4.4", "Core Non-Functional & Security Requirements Specification"),
    ("Table 5.1", "Primary PostgreSQL / SQLite Database Tables & Key Relationships"),
    ("Table 6.1", "Overview of the 15 Verified Architectural & Functional Modules"),
    ("Table 7.1", "CICIDS2017 Unified Dataset Verification & Provenance Breakdown (500,000 Flows)"),
    ("Table 7.2", "Dual-Phase 17-Class Classifier Benchmark Results (Phase I Baseline & Phase II Optuna 7-Model Suite)"),
    ("Table 7.3", "Phase II Binary Benign-vs-Attack Detection Performance & Confusion Matrix Statistics"),
    ("Table 7.4", "Top 15 Selected Features (82-Feature Phase II Pipeline) & Cross-Validation Audit"),
    ("Table 7.5", "Five-State ML Model Governance Telemetry Exposure (Zero-Null-Safety Architecture)"),
    ("Table 8.1", "Security Hardening Verification Matrix (Fixes M1-M10 & Session Controls)"),
    ("Table 8.2", "Consolidated Automated Pytest, Next.js Build, and Playwright Chromium E2E Results"),
    ("Table 9.1", "Empirical Comparison Against Published Baseline Targets & Existing Static Systems"),
    ("Table 9.2", "Transparent Boundary Classification: Production Features vs. Simulated Prototypes"),
]

REFERENCES = [
    "[1] S. Rose, O. Borchert, S. Mitchell, and S. Connelly, \"Zero Trust Architecture,\" National Institute of Standards and Technology (NIST), Gaithersburg, MD, USA, NIST Special Publication 800-207, Aug. 2020. doi: 10.6028/NIST.SP.800-207.",
    "[2] I. Sharafaldin, A. H. Lashkari, and A. A. Ghorbani, \"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,\" in Proc. 4th Int. Conf. Information Systems Security and Privacy (ICISSP), Funchal, Portugal, Jan. 2018, pp. 108-116. doi: 10.5220/0006639801080116.",
    "[3] F. T. Liu, K. M. Ting, and Z.-H. Zhou, \"Isolation Forest,\" in Proc. 8th IEEE Int. Conf. Data Mining (ICDM), Pisa, Italy, Dec. 2008, pp. 413-422. doi: 10.1109/ICDM.2008.17.",
    "[4] S. M. Lundberg and S.-I. Lee, \"A Unified Approach to Interpreting Model Predictions,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 30, Long Beach, CA, USA, 2017, pp. 4765-4774.",
    "[5] J. H. Friedman, \"Greedy Function Approximation: A Gradient Boosting Machine,\" Annals of Statistics, vol. 29, no. 5, pp. 1189-1232, Oct. 2001. doi: 10.1214/aos/1013203451.",
    "[6] G. Ke et al., \"LightGBM: A Highly Efficient Gradient Boosting Decision Tree,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 30, 2017, pp. 3146-3154 (algorithmic basis for scikit-learn HistGradientBoostingClassifier).",
    "[7] L. Breiman, \"Random Forests,\" Machine Learning, vol. 45, no. 1, pp. 5-32, Oct. 2001. doi: 10.1023/A:1010933404324.",
    "[8] B. McMahan, E. Moore, D. Ramage, S. Hampson, and B. A. y Arcas, \"Communication-Efficient Learning of Deep Networks from Decentralized Data,\" in Proc. 20th Int. Conf. Artificial Intelligence and Statistics (AISTATS), PMLR, vol. 54, Apr. 2017, pp. 1273-1282.",
    "[9] P. A. Grassi, M. E. Garcia, and J. L. Fenton, \"Digital Identity Guidelines: Authentication and Lifecycle Management,\" National Institute of Standards and Technology (NIST), NIST SP 800-63B, Jun. 2017.",
    "[10] M. Jones, J. Bradley, and N. Sakimura, \"JSON Web Token (JWT),\" Internet Engineering Task Force (IETF), RFC 7519, May 2015.",
    "[11] D. M'Raihi, S. Machani, M. Pei, and J. Rydell, \"TOTP: Time-Based One-Time Password Algorithm,\" Internet Engineering Task Force (IETF), RFC 6238, May 2011.",
    "[12] I. Guyon, J. Weston, S. Barnhill, and V. Vapnik, \"Gene Selection for Cancer Classification Using Support Vector Machines,\" Machine Learning, vol. 46, nos. 1-3, pp. 389-422, Jan. 2002 (foundation for Recursive Feature Elimination).",
    "[13] J. Kindervag, \"No More Chewy Centers: Introducing the Zero Trust Model of Information Security,\" Forrester Research, Cambridge, MA, USA, Sep. 2010.",
    "[14] N. MacDonald and F. Lawson, \"Designing a Continuous Adaptive Risk and Trust Assessment (CARTA) Strategic Approach,\" Gartner Research, Stamford, CT, USA, Tech. Rep., 2017.",
    "[15] V. M. Patel, R. Chellappa, D. Chandra, and B. Barbello, \"Continuous User Authentication on Mobile Devices: Recent Progress and Remaining Challenges,\" IEEE Signal Processing Magazine, vol. 33, no. 4, pp. 49-61, Jul. 2016. doi: 10.1109/MSP.2016.2555335.",
]
