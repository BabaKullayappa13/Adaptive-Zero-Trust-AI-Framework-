"""
Academic Chapters 1, 2, and 3 for the B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security.
"""

CHAPTER_1 = {
    "title": "CHAPTER 1: INTRODUCTION",
    "sections": [
        {
            "id": "1.1",
            "title": "Introduction to the Project",
            "content": (
                "Contemporary enterprise infrastructure relies heavily on distributed web applications, microservice APIs, "
                "and hybrid cloud deployments that extend well beyond traditional organizational firewalls. As workloads "
                "transition across private datacenters, public cloud regions, and remote developer endpoints, security failures "
                "increasingly stem from compromised identities and hijacked post-login sessions rather than raw perimeter "
                "penetration alone. The Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid "
                "Cloud Security addresses this operational risk by replacing static, login-only verification with a continuous, "
                "telemetry-driven control plane.\n\n"
                "Constructed with a Next.js 14.2 TypeScript client portal, a FastAPI 0.115 Policy Enforcement Point (PEP), "
                "a scikit-learn 1.6.1 dual-model Policy Decision Point (PDP), Neon Auth OTP identity provisioning, and "
                "Neon Cloud PostgreSQL persistence (with automatic SQLite local fallback), the framework continuously "
                "computes user trust scores (0-100) and risk scores (0-100). Rather than extending blind session trust after "
                "password validation, every user action and telemetry heartbeat undergoes automated behavioral, environmental, "
                "and network-flow risk assessment, producing deterministic ALLOW, CHALLENGE, or DENY enforcement actions "
                "recorded in an immutable audit ledger."
            ),
        },
        {
            "id": "1.2",
            "title": "Background of Cloud Security",
            "content": (
                "Classic enterprise network defenses were engineered around the castle-and-moat topology, wherein edge "
                "firewalls, demilitarized zones (DMZs), and virtual private networks (VPNs) partitioned traffic into an "
                "untrusted external internet and a trusted internal intranet. Within hybrid cloud environments, however, the "
                "network boundary has fractured across ephemeral containers, cloud SaaS identity providers, managed serverless "
                "databases, and distributed client browsers.\n\n"
                "Once an adversary acquires valid credentials via phishing, credential stuffing, or cross-site session token "
                "exfiltration, perimeter firewalls permit the attacker unimpeded lateral movement across cloud APIs. Hybrid "
                "cloud workloads therefore require workload-level segmentation where private core workloads enforce stricter "
                "trust thresholds than public-facing endpoints, while cryptographic identity binding, rate limiting, and audit "
                "traceability operate uniformly across every tier."
            ),
        },
        {
            "id": "1.3",
            "title": "Overview of Zero Trust Architecture",
            "content": (
                "Zero Trust Architecture (ZTA), formally standardized in NIST Special Publication 800-207 [1] following "
                "Kindervag's foundational Forrester model [13], operates under the axiom 'Never Trust, Always Verify.' "
                "Zero Trust rejects implicit trust rooted in source IP ranges, corporate subnets, or initial login completion. "
                "Every access request targeting any computing asset must undergo dynamic authentication, explicit authorization, "
                "and continuous policy evaluation.\n\n"
                "NIST SP 800-207 separates the control plane from the data plane via two logical components: the Policy "
                "Decision Point (PDP), responsible for ingesting behavioral telemetry, device metadata, and security rules to "
                "derive quantitative trust verdicts; and the Policy Enforcement Point (PEP), which intercepts inbound requests, "
                "enforces HTTP challenge/denial boundaries, and isolates sessions when trust drops below acceptable baselines."
            ),
        },
        {
            "id": "1.4",
            "title": "Importance of Continuous Authentication",
            "content": (
                "Conventional Multi-Factor Authentication (MFA) strengthens session entry by combining password knowledge "
                "with secondary factors such as One-Time Passwords (OTPs) [11] or hardware tokens. Yet conventional MFA executes "
                "strictly at t = 0. Between authentication events, sessions remain blind to post-login behavioral shifts, "
                "session replay over stolen bearer tokens, or unauthorized physical use of an unlocked workstation.\n\n"
                "Continuous Authentication closes this post-login vulnerability window by passively observing interaction "
                "cadence—such as keystroke timing intervals, pointer velocity, application focus changes, device-fingerprint "
                "consistency, and inactivity duration—throughout an active session. Combined with Gartner's Continuous Adaptive "
                "Risk and Trust Assessment (CARTA) philosophy [14], step-up verification or an immediate inactivity session lock "
                "(HTTP 423 Locked) triggers strictly when observed signals deviate from benign operating envelopes, preserving "
                "low friction for legitimate users while containing live hijack attempts."
            ),
        },
        {
            "id": "1.5",
            "title": "Role of Artificial Intelligence in Cybersecurity",
            "content": (
                "Rule-based firewalls and static signature Intrusion Detection Systems (IDS) struggle against adaptive, "
                "multi-vector attacks and subtle behavioral anomalies. Supervised and unsupervised machine learning models enable "
                "security platforms to generalize over high-dimensional telemetry features. In this project, unsupervised Isolation "
                "Forest [3] detects behavioral outliers without requiring exhaustive per-user attack labels, while an Optuna-tuned "
                "Soft-Voting Ensemble (XGBoost + LightGBM + CatBoost) [5, 6] trained on 500,000 curated CICIDS2017 network flows "
                "across 82 clean and kinematic attributes classifies both legacy and modern multi-class attack signatures at sub-millisecond per-flow latency.\n\n"
                "Crucially, black-box AI predictions are insufficient for Security Operations Center (SOC) governance. "
                "Administrators and auditors require causal visibility into why a session was challenged or blocked. Integrating "
                "SHAP-aligned attribution mechanics [4] translates raw numerical feature deviations into plain-English "
                "decision explanations stored alongside each policy evaluation."
            ),
        },
        {
            "id": "1.6",
            "title": "Problem Identification",
            "content": (
                "Detailed analysis of conventional authentication portals and academic prototypes revealed five persistent engineering gaps:\n"
                "1. Point-in-Time Authentication Blindness: Standard JWT and cookie sessions remain valid until static expiry even "
                "when unattended, compromised, or exhibiting anomalous interaction behavior.\n"
                "2. Fragile Credential & PIN Recovery Flows: Improperly scoped recovery flows can decouple identity verification "
                "from server-side token binding, introduce default PIN exposure risks, or fail when third-party SMTP relays are absent.\n"
                "3. Unprotected Telemetry & Admin Endpoints: Academic prototypes frequently expose dashboard metrics, user rosters, "
                "or ML retraining routes without strict Role-Based Access Control (RBAC) or token-session revocation checks.\n"
                "4. Black-Box ML Decisions & Metric Overstatement: Many IDS studies report binary metrics on tiny synthetic subsets "
                "without preserving stratified holdout rigor or transparent plain-English explainability.\n"
                "5. Conflation of Simulation & Live External Telemetry: Prototype cloud routers, federated rounds, and attack simulations "
                "are frequently mislabeled as live cloud traffic, undermining engineering credibility."
            ),
        },
        {
            "id": "1.7",
            "title": "Motivation",
            "content": (
                "The primary motivation for this major project is to bridge theoretical Zero Trust principles [1] with a rigorously "
                "hardened, full-stack production-ready software engineering artifact. Beyond attaining high detection performance on "
                "the CICIDS2017 benchmark, a security framework must enforce genuine security invariants: verified-email account gating, "
                "bcrypt-hashed credentials and 6-digit Secure PINs, CSRF origin validation, strict HTTP 423 session locking, rate "
                "limiting, Asia/Kolkata (IST) synchronized immutable audit records, and complete transparency between live database-backed "
                "functionality and local research prototypes."
            ),
        },
        {
            "id": "1.8",
            "title": "Project Objectives",
            "content": (
                "The engineering and research objectives achieved in this project are:\n"
                "- Implement a four-tier Zero Trust-AI framework separating Next.js presentation, FastAPI PEP, scikit-learn PDP, "
                "and PostgreSQL/SQLite persistence.\n"
                "- Enforce end-to-end authentication hygiene with 5-rule strong passwords, Neon Auth email verification and "
                "OTP recovery, two-stage password + 6-digit Secure PIN login, and atomic session revocation.\n"
                "- Engineer asynchronous DOM behavioral telemetry and dual-AI scoring combining Isolation Forest anomaly "
                "detection with an Optuna-tuned 17-class CICIDS2017 Soft-Voting Ensemble (XGBoost + LightGBM + CatBoost).\n"
                "- Deliver SHAP-aligned plain-English XAI explanations persisted in PostgreSQL for both operators and SOC admins.\n"
                "- Build role-isolated User Security Consoles and Admin SOC Operations tools (Live Threat Feed search, Threat "
                "Simulation Lab, Policy CRUD, Active Session management, PDF Audit Statements, and Dataset Intelligence).\n"
                "- Validate the complete stack via pytest security suites, Next.js production compilation, and Playwright Chromium E2E testing."
            ),
        },
        {
            "id": "1.9",
            "title": "Scope of the Project",
            "content": (
                "The implemented system covers full-stack user registration, email verification, two-stage login MFA, "
                "self-service password reset and Secure PIN reset via Neon Auth Sign-In OTP, continuous client telemetry "
                "streaming, inactivity lock and step-up unlock, trust policy evaluation, offline ML pipeline training on "
                "500,000 CICIDS2017 flows, XAI decision auditing, SOC monitoring dashboards, and PDF statement generation.\n\n"
                "Within the scope of a local academic deployment without external Kubernetes cloud clusters or commercial "
                "annotated security-image corpora, federated learning across four client subsets, hybrid cloud gateway routing "
                "evaluations, controlled threat vector simulations, and uploaded image property inspections are executed "
                "locally and explicitly tagged with provenance metadata so simulated diagnostics are never disguised as live external "
                "cloud telemetry or fabricated classifiers."
            ),
        },
        {
            "id": "1.10",
            "title": "Organization of the Report",
            "content": (
                "The remainder of this report is organized systematically across nine technical chapters:\n"
                "- Chapter 2 reviews peer-reviewed literature across Zero Trust, continuous authentication, IDS datasets, "
                "XAI, and federated learning, contrasting external studies against our implementation.\n"
                "- Chapter 3 contrasts traditional static authentication systems with the proposed adaptive framework.\n"
                "- Chapter 4 specifies exact hardware, software package versions, database design, and system requirements.\n"
                "- Chapter 5 illustrates overall system architecture, Data Flow Diagrams, UML diagrams, ER schema, and workflows.\n"
                "- Chapter 6 details the 15 implemented architectural modules including inputs, outputs, logic, and security controls.\n"
                "- Chapter 7 presents CICIDS2017 dataset validation, 82-feature engineering, Optuna 7-model benchmarks, CV audits, and XAI results.\n"
                "- Chapter 8 documents unit, security hardening (M1-M10), build, API, and live Playwright browser E2E verification.\n"
                "- Chapter 9 synthesizes performance metrics, base-paper comparisons, and honest system boundaries.\n"
                "- Chapter 10 concludes the project and outlines concrete pathways for enterprise enhancement."
            ),
        },
    ],
}

CHAPTER_2 = {
    "title": "CHAPTER 2: LITERATURE SURVEY",
    "sections": [
        {
            "id": "2.1",
            "title": "Existing Cybersecurity Authentication Approaches",
            "content": (
                "Digital authentication evolved from plaintext password lookup tables into salted cryptographic password "
                "hashing (such as bcrypt and Argon2) and bearer session tokens. In enterprise web applications, JSON Web "
                "Tokens (JWT, RFC 7519 [10]) enable stateless claim transmission across microservices, typically signed "
                "with HMAC-SHA256 or asymmetric RSA/EdDSA keys exposed via JSON Web Key Sets (JWKS). While asymmetric identity "
                "federation separates identity providers from application servers, reliance on long-lived access tokens without "
                "server-side session state creates revocation blind spots if tokens leak."
            ),
        },
        {
            "id": "2.2",
            "title": "Traditional Authentication Limitations",
            "content": (
                "NIST SP 800-63B [9] outlines digital identity assurance levels and warns against weak password composition "
                "policies, knowledge-based recovery secrets, and unthrottled verification attempts. Static single-factor and "
                "point-in-time login systems fail along three structural vectors: (1) replay vulnerability when a valid JWT is "
                "captured from browser storage or logs; (2) missing post-authentication anomaly detection when user behavior or "
                "IP context shifts abruptly; and (3) lack of automated session isolation during prolonged idle intervals."
            ),
        },
        {
            "id": "2.3",
            "title": "Zero Trust Security Models",
            "content": (
                "Kindervag [13] coined the Zero Trust paradigm at Forrester Research in 2010 to eliminate implicit subnet trust. "
                "NIST SP 800-207 [1] codified seven foundational tenets, stipulating that all data sources and computing services "
                "be governed per session via dynamic Policy Engine and Policy Enforcement Point mediation. Complementing NIST, "
                "Gartner's CARTA model [14] frames access control as a continuous risk/trust loop rather than a binary gate. "
                "Our framework directly implements these models via explicit `evaluate_policy` rulesets dividing private core "
                "resources (stricter trust threshold >= 70, risk <= 40) from public cloud entry points."
            ),
        },
        {
            "id": "2.4",
            "title": "AI-Based Intrusion Detection",
            "content": (
                "Network intrusion research shifted from brittle signature matching toward statistical and tree-based machine "
                "learning over flow metadata. Sharafaldin et al. [2] introduced CICIDS2017 to overcome synthetic artifacts of "
                "older KDD99/NSL-KDD benchmarks by capturing realistic benign traffic alongside DoS, DDoS, PortScan, Brute Force, "
                "XSS, SQL Injection, Bot, Infiltration, and Heartbleed captures across 78+ CICFlowMeter features.\n\n"
                "Ensemble methods including Breiman's Random Forests [7] and Friedman's Gradient Boosting Machines [5]—and "
                "histogram-binned variants such as LightGBM [6] and scikit-learn's `HistGradientBoostingClassifier`—consistently "
                "outperform linear classifiers (e.g., linear SVM) on non-linear tabular flow distributions. Meanwhile, Liu et al.'s "
                "Isolation Forest [3] isolates anomalies in O(n log n) tree paths without requiring labeled attack samples."
            ),
        },
        {
            "id": "2.5",
            "title": "Continuous Authentication Approaches",
            "content": (
                "Patel et al. [15] surveyed continuous behavioral authentication spanning keystroke dynamics, mouse kinematics, "
                "and contextual sensors. Key challenges identified in published literature include privacy preservation, avoiding "
                "excessive false-positive lockouts during normal multitasking, and maintaining sub-second scoring latency. In our "
                "web-native implementation, DOM event aggregation (`behaviorTracker.ts`) batches typing interval, mouse velocity, "
                "focus, and idle signals asynchronously via throttled `/api/continuous/events` calls rather than transmitting raw keystrokes."
            ),
        },
        {
            "id": "2.6",
            "title": "Hybrid Cloud Security Techniques & Federated Learning",
            "content": (
                "Organizations straddling private clusters and public clouds must prevent uniform privilege leakage across "
                "workloads while preserving sensitive tenant telemetry. McMahan et al. [8] introduced Federated Averaging "
                "(FedAvg) so distributed nodes compute local model updates on private data shards and aggregate weights at a "
                "central coordinator without centralizing raw records. In our framework, multi-zone gateway separation models "
                "hybrid cloud trust boundaries, while `FederatedLearningService` demonstrates local four-partition FedAvg "
                "training clearly marked as a local prototype without Differential Privacy or multi-host TLS transport."
            ),
        },
        {
            "id": "2.7",
            "title": "Analysis of Existing Research Works & Comparative Matrix",
            "content": (
                "Table 2.1 contrasts seminal peer-reviewed standards and empirical research against the concrete engineering "
                "mechanisms implemented in this project, clearly distinguishing published literature from project contributions."
            ),
            "table_ref": "table_2_1",
        },
        {
            "id": "2.8",
            "title": "Research Gaps",
            "content": (
                "Cross-referencing the literature highlights four gaps addressed by this project:\n"
                "1. Disconnected Silos: IDS papers [2] rarely couple network classification outputs to real session lifecycle actions "
                "(e.g., JWT revocation or HTTP 423 inactivity lock).\n"
                "2. Lack of Audit Explainability: Automated risk engines often log cryptic status flags rather than SHAP-aligned [4] "
                "human-readable security rationales.\n"
                "3. Unverified Security Flows in Prototypes: Many academic implementations neglect CSRF guards, PIN brute-force "
                "lockouts, verified-email gating, and replay-safe recovery tokens recommended by NIST SP 800-63B [9].\n"
                "4. Dataset Provenance Ambiguity: Reporting inflated accuracy without disaggregating legacy classes from extended "
                "modern threat profiles obscures real per-class blind spots."
            ),
        },
        {
            "id": "2.9",
            "title": "Summary of Literature Survey",
            "content": (
                "Synthesizing NIST SP 800-207 [1], CARTA [14], CICIDS2017 [2], Isolation Forest [3], Histogram Gradient Boosting "
                "[5, 6], SHAP [4], and FedAvg [8] provides the theoretical basis for this framework. Crucially, the literature "
                "confirms that durable enterprise security requires uniting low-latency tabular ML detection with cryptographic "
                "session governance, explainable auditing, and strict separation of production logic from local simulations."
            ),
        },
    ],
}

CHAPTER_3 = {
    "title": "CHAPTER 3: EXISTING SYSTEM AND PROPOSED SYSTEM",
    "sections": [
        {
            "id": "3.1",
            "title": "Existing System Architecture & Limitations",
            "content": (
                "Traditional web and enterprise security deployments rely on three foundational pillars:\n"
                "1. Static Perimeter & Password-Only Gates: Authentication verifies username/password pairs at initial login "
                "and relies on corporate network boundaries or static bearer JWT expiration.\n"
                "2. Point-in-Time MFA Checkpoints: Even when secondary OTPs or authenticator codes are required during sign-in, "
                "no mechanism monitors behavioral cadence, IP velocity shifts, or terminal inactivity afterward.\n"
                "3. Isolated Signature Intrusion Detection: Conventional IDS sensors analyze packet headers asynchronously "
                "outside application session control loops, lacking the ability to revoke compromised user tokens or trigger "
                "step-up PIN verification inline.\n\n"
                "Consequently, existing systems suffer from post-login hijacking exposure, absence of causal AI explainability "
                "for SOC analysts, manual non-unified audit logs without timezone normalization, and high false-negative risks "
                "when novel flow patterns evade rigid signature rules."
            ),
        },
        {
            "id": "3.2",
            "title": "Proposed System: Adaptive Zero Trust-AI Framework",
            "content": (
                "The proposed system operationalizes continuous Zero Trust governance across four synchronized layers:\n"
                "- Hardened Identity & Two-Stage MFA: Account creation enforces 5-rule strong password validation, Neon Auth email "
                "verification, and user-created bcrypt-hashed 6-digit Secure PIN enrollment. Self-service password reset and "
                "Secure PIN reset leverage Neon Auth OTP verification bound exclusively to single-use database tokens and "
                "server-side HttpOnly cookies.\n"
                "- Continuous Behavioral & Contextual Verification: After authentication, the frontend telemetry agent feeds "
                "typing, pointer kinematics, focus, and idle signals into `/api/continuous/events` and `/api/session/heartbeat`. "
                "Prolonged inactivity or elevated behavioral risk locks the session (`HTTP 423 Locked`), requiring Secure PIN unlock.\n"
                "- Dual-AI Threat Detection & Explainability: An Isolation Forest detector evaluates behavioral deviations while an "
                "Optuna-tuned 17-class CICIDS2017 Soft-Voting Ensemble (XGBoost + LightGBM + CatBoost) classifies network "
                "attack categories, with SHAP-aligned plain-English explanations saved to `xai_decision_records`.\n"
                "- Hybrid Cloud Policy Segregation & SOC Governance: Private internal gateways apply tighter thresholds than public "
                "gateways, and administrators manage users, policies, sessions, simulations, dataset health, and PDF audit "
                "statements through an RBAC-enforced SOC console.\n\n"
                "Table 3.1 summarizes the technical contrast between traditional systems and the implemented framework."
            ),
            "table_ref": "table_3_1",
        },
        {
            "id": "3.3",
            "title": "Advantages of the Proposed System",
            "content": (
                "Key engineering advantages verified in the implementation include:\n"
                "1. Continuous Post-Login Protection: Session security does not degrade after initial sign-in; anomalous shifts "
                "dynamically elevate risk and invoke step-up or revocation mechanisms.\n"
                "2. Cryptographic & Session Hygiene: Server-tracked JTI revocation, atomic MFA challenge consumption, CSRF origin "
                "verification, and persistent PostgreSQL/SQLite rate-limit buckets defend against brute-force and replay attacks.\n"
                "3. Sub-Millisecond ML Screening: The Phase II XGBoost + LightGBM + CatBoost Soft-Voting Ensemble executes held-out "
                "flow classification in 0.2651 ms per flow with 96.72% 17-class test accuracy and 100.00% binary benign-vs-attack "
                "accuracy (0 false positives, 0 false negatives across 75,000 test records), improving upon the Phase I 92.36% baseline.\n"
                "4. Auditable Transparency: Every audit entry stores UTC timestamps formatted uniformly into `Asia/Kolkata` (IST), "
                "human-readable English explanations, and explicit `is_simulation` tags separating controlled drills from live traffic."
            ),
        },
    ],
}

TABLES_CH2_CH3 = {
    "table_2_1": {
        "caption": "Table 2.1: Comparative Analysis of Published Research Works vs. Implemented Framework",
        "headers": ["Author / Standard", "Domain & Contribution", "Limitations / Scope Gap", "Project Implementation Adaptation"],
        "rows": [
            [
                "Rose et al. (NIST SP 800-207, 2020) [1]",
                "Standardized Zero Trust Architecture (PDP / PEP) & 7 core tenets.",
                "Vendor-neutral conceptual specification without concrete code.",
                "Implemented FastAPI PEP + Dual-AI PDP evaluating private/public gateway policies.",
            ],
            [
                "Sharafaldin et al. (CICIDS2017, 2018) [2]",
                "Realistic multi-class network intrusion dataset with 78+ flow features.",
                "Static offline captures; class imbalance and raw CSV encoding quirks.",
                "Verified 500,000-flow stratified benchmark across 13 legacy + 4 extended 2026 classes.",
            ],
            [
                "Liu et al. (Isolation Forest, 2008) [3]",
                "Unsupervised tree isolation anomaly detection in sub-linear space.",
                "Produces raw anomaly scores without identity/session policy linkage.",
                "Coupled Isolation Forest scores directly into continuous CARTA trust/risk equations.",
            ],
            [
                "Lundberg & Lee (SHAP, 2017) [4]",
                "Unified game-theoretic additive feature attribution framework.",
                "Exact TreeSHAP adds latency; raw vectors confuse non-ML operators.",
                "Implemented fast SHAP-aligned normalized feature weights + plain-English SOC statements.",
            ],
            [
                "McMahan et al. (FedAvg, 2017) [8]",
                "Decentralized weight averaging preserving raw local datasets.",
                "Assumes synchronous client network & separate privacy budgets (DP).",
                "Built 4-partition FedAvg simulation prototype; explicitly disclosed absence of DP/multi-cloud TLS.",
            ],
            [
                "Grassi et al. (NIST SP 800-63B, 2017) [9]",
                "Digital authentication lifecycle, throttling & recovery standards.",
                "Guidelines only; omitted in minimal student auth demos.",
                "Enforced 5-rule passwords, bcrypt PIN/PW hashing, OTP rate limits & atomic JTI revocation.",
            ],
        ],
    },
    "table_3_1": {
        "caption": "Table 3.1: Technical Comparison Between Existing Static Security Systems and Proposed Framework",
        "headers": ["Security Dimension", "Existing Static Systems", "Proposed Adaptive Zero Trust-AI Framework"],
        "rows": [
            ["Authentication Cadence", "One-time verification at login only", "Two-stage login MFA + continuous DOM & heartbeat verification"],
            ["Decision Basis", "Static credentials / subnet allowlists", "Dynamic 0-100 Trust/Risk scores + Isolation Forest + 17-class GBDT"],
            ["Session Compromise Response", "Wait until manual logout or static JWT expiry", "Instant Challenge step-up, HTTP 423 inactivity lock, or JTI revocation"],
            ["PIN & Password Recovery", "Static security questions or plaintext defaults", "Zero defaults; bcrypt hashing + Neon Auth Sign-In OTP + HttpOnly cookie"],
            ["AI Accountability", "Opaque anomaly alerts or raw JSON dumps", "SHAP-aligned attributions + plain-English explanations persisted in DB"],
            ["Cloud Segmentation", "Flat internal trust zone", "Separated Private Core (strict thresholds) vs Public Gateway policy engines"],
            ["Audit Compliance", "Fragmented local text logs", "Immutable Neon PostgreSQL audit ledger formatted in IST + PDF statements"],
        ],
    },
}
