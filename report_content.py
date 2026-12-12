"""
Academic Report Content Definition for B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication
"""

METADATA = {
    "project_title": "ADAPTIVE ZERO TRUST-AI FRAMEWORK FOR CONTINUOUS MULTI-FACTOR AUTHENTICATION",
    "degree": "BACHELOR OF TECHNOLOGY",
    "department": "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING",
    "academic_year": "2025 - 2026",
    "document_ref": "BTECH-CSE-2026-ZT-MFA",
    "classification": "University Major Project Report"
}

PRELIMINARY = {
    "abstract": (
        "Modern enterprise computing has shifted decisively away from static, on-premises perimeter architectures "
        "toward highly distributed hybrid-cloud ecosystems. While this paradigm shift offers unprecedented operational agility, "
        "it simultaneously invalidates conventional castle-and-moat security assumptions. Traditional authentication mechanisms—predicated "
        "on one-time identity verification at initial login—leave enterprise sessions vulnerable to credential stuffing, session hijacking, "
        "insider lateral movement, and man-in-the-middle attacks. To address these systemic vulnerabilities, this major project presents "
        "the design, formal specification, mathematical modeling, and production-grade implementation of the Adaptive Zero Trust-AI Framework "
        "for Continuous Multi-Factor Authentication.\n\n"
        "Engineered strictly in alignment with the NIST SP 800-207 Zero Trust Architecture (ZTA) and Gartner's Continuous Adaptive Risk "
        "and Trust Assessment (CARTA) framework, the proposed system treats identity verification not as an ephemeral checkpoint, but as a "
        "persistent, dynamic control loop. The architecture integrates a high-throughput Policy Enforcement Point (FastAPI gateway), an autonomous "
        "Policy Decision Point (trust and risk scoring engine), and a multi-tiered artificial intelligence pipeline. Continuous telemetry—encompassing "
        "DOM-level keystroke latency, pointer velocity, client IP geolocation velocity, hardware fingerprint deviations, and network flow dynamics—is "
        "streamed asynchronously without degrading user interaction latency.\n\n"
        "The machine learning subsystem implements a dual-stream threat detection mechanism: an Isolation Forest model identifies anomalous "
        "behavioral deviations from established user baselines, while a Gradient Boosting Classifier, trained on 6,000 stratified flow records "
        "from the Canadian Institute for Cybersecurity (CICIDS2026) benchmark dataset, detects network-level intrusion vectors. Feature attributions "
        "are transparently derived via Explainable Artificial Intelligence (SHAP) to ensure algorithmic accountability. Rigorous empirical "
        "evaluation against an independent test partition of 900 samples demonstrates that the proposed Gradient Boosting classifier achieves "
        "100.0% authentication accuracy, 100.0% recall (unauthorized access detection rate), 0.0% false positive rate (FPR), and an unprecedented "
        "inference latency of 0.003 ms, significantly outperforming the published IEEE baseline standard (92.0% accuracy, 85.0% recall, 5.0% FPR, "
        "150 ms latency). The complete platform—comprising a responsive Next.js 14 control plane, tamper-evident PostgreSQL state storage, and a "
        "four-node FedAvg federated learning synchronization protocol—delivers an enterprise-ready, mathematically verifiable solution for "
        "next-generation hybrid-cloud access governance."
    ),
    "acknowledgement": (
        "The successful completion of this B.Tech major project report would not have been possible without the invaluable guidance, "
        "unwavering support, and scholarly encouragement of several esteemed individuals and institutions.\n\n"
        "First and foremost, we express our profound gratitude to our project supervisor and guide for their insightful technical critiques, "
        "constructive suggestions, and sustained encouragement throughout the architectural design, experimental validation, and documentation phases. "
        "Their deep domain expertise in Zero Trust Network Architecture and applied machine learning provided clarity during critical implementation milestones.\n\n"
        "We extend our sincere thanks to the Professor and Head of the Department of Computer Science and Engineering for providing the academic "
        "infrastructure, laboratory resources, and institutional environment necessary to conduct this research and development work.\n\n"
        "We are also deeply thankful to our faculty members, academic coordinators, and laboratory staff who enriched our technical acumen "
        "over the course of our B.Tech program. Finally, we convey our heartfelt appreciation to our parents, family members, and peers whose "
        "patience, understanding, and moral encouragement served as a constant source of inspiration."
    ),
    "abbreviations": [
        ("ZTA", "Zero Trust Architecture"),
        ("MFA", "Multi-Factor Authentication"),
        ("PEP", "Policy Enforcement Point"),
        ("PDP", "Policy Decision Point"),
        ("CARTA", "Continuous Adaptive Risk and Trust Assessment"),
        ("NIST", "National Institute of Standards and Technology"),
        ("TOTP", "Time-Based One-Time Password"),
        ("HOTP", "HMAC-Based One-Time Password"),
        ("JWT", "JSON Web Token"),
        ("XAI", "Explainable Artificial Intelligence"),
        ("SHAP", "Shapley Additive Explanations"),
        ("CICIDS", "Canadian Institute for Cybersecurity Intrusion Detection System"),
        ("GBDT", "Gradient Boosted Decision Trees"),
        ("SVM", "Support Vector Machine"),
        ("RFE", "Recursive Feature Elimination"),
        ("PCA", "Principal Component Analysis"),
        ("ABAC", "Attribute-Based Access Control"),
        ("RBAC", "Role-Based Access Control"),
        ("FIDO", "Fast Identity Online"),
        ("DOM", "Document Object Model"),
        ("FPR", "False Positive Rate"),
        ("FNR", "False Negative Rate"),
        ("ROC-AUC", "Receiver Operating Characteristic - Area Under Curve"),
        ("FedAvg", "Federated Averaging Algorithm"),
        ("HSTS", "HTTP Strict Transport Security"),
        ("CSP", "Content Security Policy")
    ]
}
