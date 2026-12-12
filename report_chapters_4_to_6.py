"""
Academic Chapters 4, 5, and 6 for B.Tech Major Project Report
"""

CHAPTER_4 = {
    "title": "CHAPTER 4: SYSTEM ANALYSIS AND DESIGN",
    "sections": [
        {
            "id": "4.1",
            "title": "System Architecture",
            "content": (
                "The Adaptive Zero Trust-AI Framework is architected as an enterprise multi-tier distributed platform designed "
                "strictly in alignment with NIST SP 800-207 Zero Trust Architecture (ZTA) and Gartner's Continuous Adaptive Risk and Trust "
                "Assessment (CARTA) roadmap. The platform decouples concerns into four distinct, loosely coupled architectural tiers:\n\n"
                "1. Client Presentation Tier: Powered by Next.js 14 utilizing the React Server Components and App Router architecture. "
                "This tier renders the cybersecurity user interface, handles JWT token management in memory, and hosts background DOM-level "
                "event listeners that silently capture keystroke intervals, mouse coordinates, and device context.\n\n"
                "2. Security Gateway / PEP Tier: Implemented in Python utilizing FastAPI and Uvicorn ASGI. This layer acts as the Policy "
                "Enforcement Point (PEP). It intercepts all incoming HTTP requests, enforces TLS termination, applies defense-in-depth security "
                "headers (HSTS, CSP, X-Frame-Options DENY), validates JWT cryptographic signatures, and measures live API latency.\n\n"
                "3. Policy Decision Point (PDP) & Intelligence Tier: The analytical core of the platform. It encompasses the Trust and Risk "
                "Scoring Engine, the Continuous Authentication Orchestrator, the supervised Gradient Boosting flow threat classifier, the unsupervised "
                "Isolation Forest anomaly detector, and the SHAP Explainable AI attribution service.\n\n"
                "4. Persistent State & Hybrid Cloud Tier: The enterprise state store combining a serverless Neon Cloud PostgreSQL cluster with an "
                "automatic local SQLite fallback. It permanently maintains Class A application data (users, cryptographic MFA challenges, session state "
                "machines, and tamper-evident audit logs), alongside hybrid cloud routing connectors for four-node FedAvg model synchronization.\n\n"
                "The structural organization and component interactions across these four tiers are illustrated in Figure 4.1."
            ),
            "figure": {
                "file": "fig_4_1_system_architecture.png",
                "caption": "Figure 4.1: Adaptive Zero Trust-AI Multi-Tier System Architecture"
            }
        },
        {
            "id": "4.2",
            "title": "Overall System Workflow",
            "content": (
                "The end-to-end access control lifecycle within the framework operates as an automated, continuous verification pipeline. "
                "When a user or client agent issues an HTTP request to any protected resource endpoint, the Policy Enforcement Point (PEP) intercepts "
                "the transmission before routing it to the application layer. The request flow proceeds through six sequential stages:\n\n"
                "1. Request Interception: The PEP extracts the Bearer JWT token from the Authorization header and extracts the client IP address, "
                "user-agent header, and custom telemetry payloads.\n"
                "2. Session State Validation: The gateway queries the `user_sessions` table. If the session is flagged as `LOCKED` or `REVOKED`, "
                "the request is immediately terminated with HTTP 423 Locked or HTTP 401 Unauthorized without further processing.\n"
                "3. Telemetry Ingestion: Real-time biometric metrics (keystroke flight/dwell times, mouse trajectory vectors) and environmental context "
                "(IP change, device fingerprint) are ingested asynchronously.\n"
                "4. AI Model Inference: The ingested features are evaluated across the dual-stream machine learning pipeline. The Gradient Boosting classifier "
                "evaluates network flow threats, while the Isolation Forest detects behavioral biometric deviation.\n"
                "5. Dynamic Trust & Risk Scoring: The PDP synthesizes positive trust factors against anomaly penalties, calculating normalized "
                "Trust Score ($T \\in [0, 100]$) and Risk Score ($R \\in [0, 100]$) values.\n"
                "6. Policy Decision Enforcement: The Zero Trust Policy Engine evaluates the scores against defined thresholds, executing one of three "
                "binding outcomes: ALLOW (resource granted), STEP_UP_MFA (session restricted; Secret PIN challenge enforced), or REVOKE (session terminated; "
                "security incident logged).\n\n"
                "This end-to-end workflow is depicted comprehensively in Figure 4.2."
            ),
            "figure": {
                "file": "fig_4_2_system_workflow.png",
                "caption": "Figure 4.2: End-to-End Zero Trust Access Evaluation Workflow"
            }
        },
        {
            "id": "4.3",
            "title": "Use Case Diagram",
            "content": (
                "The system interactions, functional boundaries, and primary actors are formally modeled using a UML Use Case diagram. "
                "Three principal actors interact with the framework:\n\n"
                "1. Authenticated User: Represents enterprise employees or end-users. Primary use cases include Account Registration, Primary "
                "Credential Authentication, MFA Enrollment (TOTP / Secret PIN), Submission of Passive Behavioral Biometrics, Viewing Real-Time Trust "
                "Scores, and Performing Step-Up PIN Verification when challenged.\n\n"
                "2. Security Administrator: Represents privileged security officers and SOC analysts. Use cases include System Login via Cryptographic "
                "Admin Access Key, Enterprise Policy Management (creating and prioritizing ABAC rules), Attack Scenario Simulation (Threat Emulation), "
                "Federated Model Synchronization, and Inspection of Immutable Audit Logs.\n\n"
                "3. Threat Actor / Attacker: Represents external adversaries or malicious insiders attempting credential stuffing, session hijacking, "
                "or lateral traversal. Associated use cases include Triggering Behavioral Biometric Deviation, Exceeding Inactivity Limits, and Inducing "
                "Session Lockout and Security Incident Logging.\n\n"
                "The complete use case diagram is presented in Figure 4.3."
            ),
            "figure": {
                "file": "fig_4_3_use_case_diagram.png",
                "caption": "Figure 4.3: Adaptive Zero Trust-AI Framework Use Case Diagram"
            }
        },
        {
            "id": "4.4",
            "title": "Data Flow Diagram (Level 0)",
            "content": (
                "The Context-Level Data Flow Diagram (DFD Level 0) models the highest-level operational boundary of the framework. "
                "The central system process—designated as Process 0.0: Adaptive Zero Trust-AI Core Framework—mediates all data exchanges between four "
                "external entities:\n\n"
                "- Client Browser / End User: Transmits primary credentials, DOM keystroke telemetry, and step-up PIN responses; receives session tokens, "
                "dynamic trust scores, and MFA challenge notifications.\n"
                "- Security Administrator: Supplies administrative access keys, policy definitions, and threat simulation parameters; receives real-time "
                "security telemetry, audit records, and performance KPIs.\n"
                "- Neon PostgreSQL Cloud Data Store: Receives permanent writes for authenticated users, active sessions, risk events, and immutable audit logs; "
                "supplies stored credentials, policy rules, and historical trust baselines.\n"
                "- Distributed Hybrid Cloud Nodes: Exchanges federated model weights during FedAvg aggregation cycles and reports edge gateway health metrics.\n\n"
                "Figure 4.4 illustrates the Level 0 Context DFD."
            ),
            "figure": {
                "file": "fig_4_4_dfd_level_0.png",
                "caption": "Figure 4.4: Context-Level Data Flow Diagram (DFD Level 0)"
            }
        },
        {
            "id": "4.5",
            "title": "Data Flow Diagram (Level 1)",
            "content": (
                "The Detailed Data Flow Diagram (DFD Level 1) decomposes the central framework process into six sub-processes, tracking data flow "
                "across internal data stores:\n\n"
                "- Process 1.0 (Authentication & Session Management): Validates credentials, mints JWTs, and updates `D1: Users & Sessions`.\n"
                "- Process 2.0 (Behavioral Telemetry Ingestion): Receives high-frequency DOM event vectors, normalizes keystroke/mouse dynamics, and routes "
                "feature payloads to AI inference.\n"
                "- Process 3.0 (AI Anomaly & Flow Classification): Executes the Gradient Boosting classifier and Isolation Forest detector, feeding raw anomaly "
                "probabilities into the scoring engine.\n"
                "- Process 4.0 (Trust & Risk Scoring Engine): Aggregates weights and deductions, outputting Trust Score ($T$) and Risk Score ($R$), stored in "
                "`D2: Trust & Risk Scores`.\n"
                "- Process 5.0 (Policy Decision & Enforcement): Evaluates scores against active rules, commanding session locking or resource release.\n"
                "- Process 6.0 (Audit Logging & Compliance Store): Asynchronously commits tamper-evident records to `D3: Audit Logs & Events`.\n\n"
                "Figure 4.5 illustrates the complete DFD Level 1 architecture."
            ),
            "figure": {
                "file": "fig_4_5_dfd_level_1.png",
                "caption": "Figure 4.5: Detailed System Data Flow Diagram (DFD Level 1)"
            }
        },
        {
            "id": "4.6",
            "title": "Entity Relationship Diagram",
            "content": (
                "The Entity-Relationship (ER) Diagram models the relational data structures, entity attributes, primary keys (PK), foreign keys (FK), "
                "and cardinality constraints governing the system state in PostgreSQL and SQLite.\n\n"
                "The core entities include:\n"
                "- `USERS`: Primary identity entity. Attributes: `id` (UUID, PK), `email` (Unique), `password_hash`, `pin_hash`, `role`, `is_active`, `created_at`.\n"
                "- `USER_SESSIONS`: Tracks active access state. Attributes: `id` (Integer, PK), `user_id` (UUID, FK referencing USERS), `session_token`, "
                "`session_status` (ACTIVE/LOCKED/REVOKED), `trust_score`, `risk_score`, `step_up_required`, `locked_at`.\n"
                "- `MFA_CHALLENGES`: Manages single-use verification. Attributes: `id` (VARCHAR, PK), `user_id` (UUID, FK), `challenge_type`, `expires_at`, `consumed_at`.\n"
                "- `AUDIT_LOGS`: Immutable compliance trail. Attributes: `id` (Integer, PK), `user_id` (UUID, FK), `action`, `risk_level`, `ip_address`, `details` (JSONB), `recorded_at`.\n"
                "- `TRUST_POLICIES`: Zero Trust policy metadata. Attributes: `id` (Integer, PK), `name`, `policy_type`, `priority`, `min_trust_score`, `is_active`.\n"
                "- `POLICY_RULES`: Specific conditions attached to policies. Attributes: `id` (Integer, PK), `policy_id` (Integer, FK referencing TRUST_POLICIES), "
                "`rule_name`, `condition_type`, `condition_value`, `action`.\n\n"
                "The cardinality between USERS and SESSIONS, CHALLENGES, and AUDIT_LOGS is strictly 1:N. Figure 4.6 displays the relational ER model."
            ),
            "figure": {
                "file": "fig_4_6_er_diagram.png",
                "caption": "Figure 4.6: Database Entity-Relationship (ER) Diagram"
            }
        },
        {
            "id": "4.7",
            "title": "Database Design",
            "content": (
                "The physical database design enforces absolute data provenance, tamper-evident auditability, and defense-in-depth isolation. "
                "Under Class A data governance, no simulated or hardcoded data is ever seeded. In accordance with NIST SP 800-207 recommendations, "
                "all relational schemas enforce strict relational integrity, cascading deletes where appropriate, and indexed timestamp columns for "
                "efficient time-series range queries. The complete database schema incorporates 31 distinct relational tables across users, credentials, "
                "sessions, biometric patterns, trust histories, policy matrices, cloud topologies, and audit trails.\n\n"
                "A unified database abstraction layer (`DatabaseConnection` in `backend/database.py`) seamlessly translates query syntax between cloud "
                "PostgreSQL (utilizing Psycopg 3 with SSL require) and offline SQLite (utilizing aiosqlite with type normalization). This dual-engine "
                "architecture guarantees high-availability failover while preserving strict data types and relational constraints."
            )
        },
        {
            "id": "4.8",
            "title": "Authentication Workflow",
            "content": (
                "The primary authentication pipeline decomposes identity verification into a multi-stage progressive funnel. Rather than granting "
                "instantaneous access upon password validation, the system executes four progressive verification stages:\n\n"
                "- Stage 1 (Primary Credentials): The user submits email and password. The system verifies the identity against the stored Bcrypt/Argon2 "
                "hash and checks account status (`is_active = TRUE`, `is_suspended = FALSE`, `is_blocked = FALSE`).\n"
                "- Stage 2 (Contextual Risk Evaluation): The gateway extracts the client IP, parses browser user-agent tokens, computes device fingerprint "
                "hashes, and checks for geographic velocity anomalies.\n"
                "- Stage 3 (Adaptive Multi-Factor Challenge): If the account has MFA enabled, or if the contextual risk score exceeds normal bounds ($R > 29$), "
                "the system generates a cryptographically random, single-use challenge record (`mfa_challenges`) and prompts for TOTP or Secret PIN verification.\n"
                "- Stage 4 (Session Token Issuance): Upon successful challenge consumption, the gateway issues signed JWT access and refresh tokens, creates an "
                "active record in `user_sessions`, and initializes the continuous telemetry monitoring cycle.\n\n"
                "Figure 4.8 illustrates this multi-stage workflow."
            ),
            "figure": {
                "file": "fig_4_8_auth_workflow.png",
                "caption": "Figure 4.8: Multi-Stage Adaptive Authentication Pipeline"
            }
        },
        {
            "id": "4.9",
            "title": "Adaptive MFA Workflow",
            "content": (
                "The Adaptive MFA engine eliminates the rigidity of conventional two-factor authentication by continuously modulating verification "
                "demands according to calculated risk levels. When the Continuous Authentication Orchestrator recalculates session risk, it branches into "
                "one of three distinct enforcement paths:\n\n"
                "- Low Risk Tier ($R \\le 29$): Access continues uninterrupted. Biometric telemetry is sampled silently in the background without user intervention.\n"
                "- Medium Risk Tier ($30 \\le R \\le 59$): The session is placed in a `RESTRICTED` state (`step_up_required = TRUE`). The client is presented with an "
                "inline challenge modal prompting for the user's 6-digit Secret PIN or TOTP passcode. Successful verification deducts 25 points from the risk score, "
                "restoring full `ACTIVE` access.\n"
                "- High / Critical Risk Tier ($R \\ge 60$): The session is immediately placed in `LOCKED` or `REVOKED` state. The access token is blacklisted, "
                "a critical security indicator (`threat_indicators`) is logged, and the user must re-authenticate from scratch.\n\n"
                "Figure 4.9 depicts the adaptive MFA decision tree."
            ),
            "figure": {
                "file": "fig_4_9_adaptive_mfa_workflow.png",
                "caption": "Figure 4.9: Risk-Based Adaptive Step-Up MFA & Challenge Workflow"
            }
        },
        {
            "id": "4.10",
            "title": "Zero Trust Access Control Workflow",
            "content": (
                "Zero Trust access control is governed strictly by the interaction between the Policy Enforcement Point (PEP) and Policy Decision Point (PDP). "
                "In alignment with NIST SP 800-207 Tenet 6, all resource access is dynamic and strictly authorized before access is permitted. When a client "
                "targets a sensitive resource (such as `/api/cloud/resources` or `/api/admin/*`), the PEP intercepts the request and queries the PDP.\n\n"
                "The PDP inspects: (1) Active Policy Rules (`trust_policies` and `policy_rules`), (2) Resource Sensitivity Level (Normal vs. High/Private Cloud), "
                "(3) Current Dynamic Trust Score ($T$), and (4) Activity-Based Lock State. Sensitive resources apply a threshold offset (+10 risk stringency). "
                "If the trust score satisfies policy thresholds ($T \\ge 60$), the PEP permits the request to reach the underlying resource. If the score is "
                "insufficient, the PEP immediately intercepts the transmission, returning HTTP 403 Forbidden or HTTP 423 Locked with a detailed reason header.\n\n"
                "Figure 4.10 illustrates this Zero Trust access control workflow."
            ),
            "figure": {
                "file": "fig_4_10_zero_trust_access.png",
                "caption": "Figure 4.10: NIST SP 800-207 Zero Trust Access Control Decision Workflow"
            }
        },
        {
            "id": "4.11",
            "title": "Trust Score Calculation Architecture",
            "content": (
                "The Trust Score Calculation Engine (`TrustRiskEngine` in `backend/trust_risk_engine.py`) formulates the user's instantaneous trust "
                "score ($T \\in [0, 100]$) from a synthesis of positive behavioral signals and penalty deductions. Starting from a neutral baseline of 50.0 points, "
                "positive trust signals contribute up to 100 maximum points:\n\n"
                "- Authentication History (Max +20): Recent successful logins (+4 points per login up to 20).\n"
                "- Device Trust Score (Max +20): Hardware fingerprint match and platform consistency ($(\\text{device\\_trust} / 100) \\times 20$).\n"
                "- Behavioral Consistency (Max +20): Alignment with baseline typing and mouse kinematics ($(\\text{consistency} / 100) \\times 20$).\n"
                "- Step-Up PIN Verification (Max +15): Granted when Secret PIN or TOTP was successfully validated in the active session.\n"
                "- Session Stability (Max +10): Established session longevity without anomaly ($+1.5$ per minute after 3 minutes).\n"
                "- Environmental Consistency (Max +15): Unchanged browser client (+7.5) and unchanged IP geolocation (+7.5).\n\n"
                "Penalties are subtracted dynamically: AI anomaly scores deduct up to -35 points ($(\\text{ai\\_anomaly} / 100) \\times 35$), and failed "
                "attempts deduct up to -30 points (-10 per failed attempt). The resulting score is clamped strictly between 0.0 and 100.0.\n\n"
                "Figure 4.11 illustrates the weight distribution across trust calculation factors."
            ),
            "figure": {
                "file": "fig_4_11_trust_score_architecture.png",
                "caption": "Figure 4.11: Multi-Factor Trust Score Calculation Architecture"
            }
        },
        {
            "id": "4.12",
            "title": "AI-Based Risk Detection Architecture",
            "content": (
                "The AI-based risk detection architecture operates as a dual-stream analytical engine processing both network-level traffic anomalies "
                "and client-side behavioral deviations:\n\n"
                "- Stream A (Network Flow Attack Classifier): Ingests high-dimensional NetFlow traffic parameters (78 dimensions). Raw flow metrics are "
                "scaled using `StandardScaler` and filtered through Recursive Feature Elimination (`rfe.joblib`) to extract the top informative dimensions. "
                "The optimized Gradient Boosting Classifier evaluates the vectors, outputting threat probabilities for BENIGN vs. ATTACK classes with 100.0% accuracy.\n\n"
                "- Stream B (Behavioral Biometric Anomaly Detector): Ingests client-side DOM event metrics (keystroke flight time, typing velocity, mouse acceleration, "
                "pointer curvature). Features are scaled using `RobustScaler` and evaluated by an Isolation Forest (`behavioral_anomaly_detector.joblib`). "
                "The model computes the average path length across 100 isolation trees, generating an anomaly score. This score feeds directly into the SHAP "
                "Explainable AI service to quantify individual feature attributions.\n\n"
                "Figure 4.12 illustrates this dual-stream machine learning architecture."
            ),
            "figure": {
                "file": "fig_4_12_dual_model_architecture.png",
                "caption": "Figure 4.12: Dual-Model Machine Learning Threat & Anomaly Architecture"
            }
        },
        {
            "id": "4.13",
            "title": "Sequence Diagram",
            "content": (
                "The dynamic runtime message sequencing during continuous authentication is formally modeled using a UML Sequence Diagram. "
                "The sequence captures the asynchronous interaction between four lifeline objects: Client Browser (DOM Agent), Policy Enforcement Point "
                "(FastAPI PEP), Policy Decision Point (PDP Trust Engine), and Neon PostgreSQL (State Store).\n\n"
                "When the Client Browser submits an HTTP request accompanied by a Bearer JWT and keystroke telemetry, the PEP intercepts the transmission. "
                "The PEP queries PostgreSQL to verify that the session is active and unexpired. Upon session validation, the PEP delegates telemetry context "
                "to the PDP. The PDP invokes the machine learning models, calculates the instantaneous Trust Score ($T$) and Risk Score ($R$), and returns the "
                "binding access decision. The PEP updates session records and audit logs asynchronously in the database, appending security score headers "
                "to the final HTTP 200 response.\n\n"
                "Figure 4.13 displays this complete continuous authentication sequence."
            ),
            "figure": {
                "file": "fig_4_13_sequence_diagram.png",
                "caption": "Figure 4.13: Continuous Authentication Sequence Diagram (CARTA Cycle)"
            }
        },
        {
            "id": "4.14",
            "title": "Activity Diagram",
            "content": (
                "The operational control logic and state transitions governing user request evaluation are represented using a UML Activity Diagram. "
                "The activity begins at an initial solid node upon receipt of an incoming user request. The system executes sequential validation steps: "
                "parsing HTTP headers, validating cryptographic JWT signatures, verifying session activity state, sampling client biometrics, executing "
                "ensemble ML models, and computing the dynamic trust score ($T = \\max(0, 100 - R)$).\n\n"
                "Control flow reaches a central decision diamond evaluating the trust threshold: if $T \\ge 60$, the system executes the ALLOW activity branch, "
                "granting resource access; if $T < 60$, control branches to the CHALLENGE activity, restricting session permissions and prompting for "
                "Secret PIN re-authentication. Both branches merge into an asynchronous audit logging state before reaching final termination nodes.\n\n"
                "Figure 4.14 illustrates the complete activity state diagram."
            ),
            "figure": {
                "file": "fig_4_14_activity_diagram.png",
                "caption": "Figure 4.14: User Request Evaluation Activity State Diagram"
            }
        }
    ]
}

CHAPTER_5 = {
    "title": "CHAPTER 5: PROPOSED METHODOLOGY AND ALGORITHMS",
    "sections": [
        {
            "id": "5.1",
            "title": "Introduction",
            "content": (
                "This chapter establishes the theoretical foundations, mathematical formulations, algorithmic models, and pseudocode implementations "
                "governing the Adaptive Zero Trust-AI Framework. Moving beyond empirical heuristics, the framework structures access control as a mathematically "
                "rigorous, closed-loop optimization problem. We articulate the core Zero Trust access principles, formulate continuous risk and trust score "
                "equations, define the unsupervised Isolation Forest and supervised Gradient Boosting decision tree algorithms, detail the SHAP cooperative "
                "game theory formulation, and specify the distributed Federated Averaging (FedAvg) synchronization protocol."
            )
        },
        {
            "id": "5.2",
            "title": "Zero Trust Security Principles",
            "content": (
                "The operational behavior of the framework is governed strictly by five core mathematical axioms derived from NIST SP 800-207:\n\n"
                "1. Axiom of Zero Implicit Trust: Let $\\mathcal{C}$ represent the client context and $\\mathcal{N}$ represent the network location. "
                "The baseline trust function satisfies: $\\forall \\mathcal{N}, \\, \\text{Trust}(\\mathcal{N}) = 0$. Physical or network location grants zero trust.\n\n"
                "2. Axiom of Continuous Evaluation: Let $t$ represent continuous session time. Access authorization $\\mathcal{A}(t)$ is not constant over "
                "session duration $[t_0, t_{\\text{exp}}]$; rather, $\\mathcal{A}(t) = f(T(t), R(t), \\mathcal{P})$, evaluated on every discrete transaction.\n\n"
                "3. Axiom of Least Privilege: Access permissions granted to identity $\\mathcal{U}$ are restricted strictly to the minimal resource subset "
                "$\\mathcal{R}_{\\text{min}}$ required for the specific transaction.\n\n"
                "4. Axiom of Dynamic Context: Risk $R(t)$ is a monotonic function of environmental deviation $\\Delta \\mathcal{E} = ||\\mathcal{E}(t) - \\mathcal{E}_{\\text{base}}||$.\n\n"
                "5. Axiom of Fail-Closed Resilience: In the event of system degradation, database disconnect, or model failure, the policy enforcement engine "
                "must transition into a fail-closed state, denying access or enforcing maximum step-up authentication."
            )
        },
        {
            "id": "5.3",
            "title": "User Authentication Process",
            "content": (
                "Primary credential verification is executed utilizing salted, adaptive work-factor cryptographic hashing. When a user registers with "
                "password $P$, the system generates a cryptographically secure random 16-byte salt $S \\leftarrow \\text{CSPRNG}(16)$ and calculates the "
                "hash utilizing Bcrypt with a work factor cost of $12$:\n\n"
                "$$H = \\text{Bcrypt}(P, \\, S, \\, \\text{cost}=12)$$\n\n"
                "For Secret PIN verification, the framework enforces a 6-digit numeric sequence $PIN \\in [000000, 999999]$ validated against trivial patterns "
                "(rejecting repetitive strings such as '111111' or sequential numbers such as '123456'). The PIN hash is computed using SHA-256 with "
                "an independent cryptographic salt: $H_{\\text{PIN}} = \\text{SHA-256}(S_{\\text{PIN}} \\, || \\, PIN)$. Upon successful credential verification, "
                "the server mints an asymmetric or HMAC-SHA256 signed JSON Web Token (JWT) encapsulating claims: subject UUID ($sub$), issuance timestamp ($iat$), "
                "expiration ($exp$), session ID ($sid$), and role ($role$)."
            )
        },
        {
            "id": "5.4",
            "title": "Continuous Authentication Mechanism",
            "content": (
                "Continuous authentication operationalizes Gartner's CARTA model by tracking behavioral vectors asynchronously during active sessions. "
                "Let $\\mathcal{B}(t) = \\{v_{\\text{type}}, \\Delta t_{\\text{flight}}, a_{\\text{mouse}}, \\kappa_{\\text{traj}}\\}$ denote the real-time biometric vector. "
                "The client-side DOM agent continuously buffers event latencies, transmitting aggregated statistical summaries every 10 to 30 seconds or upon "
                "significant user interaction milestones. If the user becomes inactive, the system monitors idle duration $\\tau_{\\text{idle}} = t_{\\text{current}} - t_{\\text{last\\_active}}$. "
                "When $\\tau_{\\text{idle}} > \\tau_{\\text{threshold}}$ (configured default: 600 seconds), the session status automatically mutates from "
                "`ACTIVE` to `LOCKED`. In the locked state, all protected API routes immediately reject authorization with HTTP 423 Locked, demanding "
                "cryptographic Secret PIN re-authentication before releasing the lock."
            )
        },
        {
            "id": "5.5",
            "title": "Adaptive MFA Mechanism",
            "content": (
                "The Adaptive MFA algorithm dynamically adjusts verification challenges based on continuous risk scoring. The step-up challenge lifecycle "
                "is strictly managed through the `mfa_challenges` database table. When risk reaches the medium threshold ($30 \\le R \\le 59$), the engine "
                "generates a single-use cryptographic challenge ID: $C_{\\text{id}} = \\text{UUIDv4}()$, associated with expiration $t_{\\text{exp}} = t_{\\text{now}} + 300\\text{s}$. "
                "The user must submit the correct 6-digit Secret PIN or TOTP passcode referencing $C_{\\text{id}}$. Upon verification, the record is immediately "
                "consumed by updating `consumed_at = NOW()`. Re-submission of an already-consumed challenge ID is strictly rejected, completely neutralizing "
                "challenge-replay attacks."
            )
        },
        {
            "id": "5.6",
            "title": "Behavioral Feature Collection",
            "content": (
                "The framework extracts two distinct categories of behavioral biometrics:\n\n"
                "1. Keystroke Dynamics: Measures the precise timing characteristics of alphanumeric input. Dwell time represents the duration a key is depressed: "
                "$T_{\\text{dwell}} = t_{\\text{key\\_up}} - t_{\\text{key\\_down}}$. Flight time represents the interval between consecutive keystrokes: "
                "$T_{\\text{flight}} = t_{\\text{key\\_down}}^{(k+1)} - t_{\\text{key\\_up}}^{(k)}$. Typing velocity is measured in characters per second: "
                "$V_{\\text{type}} = N_{\\text{chars}} / \\Delta t$.\n\n"
                "2. Mouse Kinematics: Captures pointer movements across the Cartesian coordinate space $(x, y)$. Velocity is calculated as: "
                "$v_m = \\sqrt{(x_{k+1} - x_k)^2 + (y_{k+1} - y_k)^2} / \\Delta t$. Trajectory curvature $\\kappa$ measures deviations from the direct Euclidean path: "
                "$\\kappa = L_{\\text{actual}} / d_{\\text{Euclidean}}$, where $L_{\\text{actual}} = \\sum_{i=1}^n \\sqrt{\\Delta x_i^2 + \\Delta y_i^2}$ and "
                "$d_{\\text{Euclidean}} = \\sqrt{(x_n - x_0)^2 + (y_n - y_0)^2}$."
            )
        },
        {
            "id": "5.7",
            "title": "Machine Learning-Based Anomaly Detection",
            "content": (
                "The machine learning subsystem employs an optimized dual-classifier approach. For network intrusion detection, the framework deploys a "
                "supervised Gradient Boosted Decision Tree (GBDT) model. For client-side behavioral anomaly detection, an unsupervised Isolation Forest "
                "model isolates deviations from nominal user baselines. Raw telemetry vectors are normalized using `StandardScaler` and `RobustScaler` "
                "to ensure zero mean and unit variance, preventing high-magnitude features (e.g., raw byte counts) from dominating lower-magnitude kinematic "
                "features (e.g., keystroke flight times)."
            )
        },
        {
            "id": "5.8",
            "title": "Isolation Forest Algorithm",
            "content": (
                "The Isolation Forest algorithm isolates anomalies rather than profiling normal data points. Given a dataset $\\mathcal{X} = \\{x_1, \\dots, x_n\\}$ "
                "of $d$-dimensional observations, the algorithm recursively partitions data points by randomly selecting a feature $q$ and a split value $p \\in [\\min(q), \\max(q)]$. "
                "Recursive partitioning constructs an ensemble of $t$ Isolation Trees (iTrees). The anomaly score $s(x, n)$ for an instance $x$ is defined as:\n\n"
                "$$s(x, n) = 2^{-\\frac{\\mathbb{E}(h(x))}{c(n)}}$$\n\n"
                "Where $\\mathbb{E}(h(x))$ represents the expected path length (number of edges traversed from root to termination leaf) across all iTrees, and "
                "$c(n)$ is the average path length of unsuccessful searches in a Binary Search Tree (BST):\n\n"
                "$$c(n) = 2 \\ln(n - 1) + 0.5772156649 \\, (\\text{Euler's constant}) - \\frac{2(n - 1)}{n}$$\n\n"
                "If $\\mathbb{E}(h(x)) \\to 0$, $s(x, n) \\to 1$, indicating a definitive anomaly. If $\\mathbb{E}(h(x)) \\to n - 1$, $s(x, n) \\to 0$, indicating nominal behavior."
            )
        },
        {
            "id": "5.9",
            "title": "Trust Score Calculation",
            "content": (
                "The instantaneous Trust Score ($T \\in [0, 100]$) is computed by aggregating positive trust factors and applying anomaly penalties:\n\n"
                "$$T = \\min\\left(100, \\, \\max\\left(0, \\, T_{\\text{base}} + \\sum_{i=1}^6 w_i F_i - \\sum_{j=1}^2 P_j\\right)\\right)$$\n\n"
                "Where:\n"
                "- $T_{\\text{base}} = 50.0$ (neutral starting baseline).\n"
                "- $F_1$: Authentication History (weight $w_1 = 4.0$, max $+20.0$).\n"
                "- $F_2$: Device Trust Score (weight $w_2 = 0.20$, max $+20.0$).\n"
                "- $F_3$: Behavioral Consistency (weight $w_3 = 0.20$, max $+20.0$).\n"
                "- $F_4$: Step-Up PIN Verified ($w_4 = 15.0$ if verified, else $0$).\n"
                "- $F_5$: Session Stability ($w_5 = 1.5$ per min after 3 min, max $+10.0$).\n"
                "- $F_6$: Environmental Consistency ($w_6 = 7.5$ for consistent browser $+ 7.5$ for consistent IP, max $+15.0$).\n"
                "- $P_1$: AI Anomaly Deduction ($P_1 = (\\text{AnomalyScore} / 100) \\times 35.0$).\n"
                "- $P_2$: Failed Attempts Penalty ($P_2 = \\min(30.0, \\, N_{\\text{failed}} \\times 10.0)$)."
            )
        },
        {
            "id": "5.10",
            "title": "Risk Classification",
            "content": (
                "The Dynamic Risk Score ($R \\in [0, 100]$) quantifies instantaneous environmental and threat indicators:\n\n"
                "$$R = \\min\\left(100, \\, \\max\\left(0, \\, R_{\\text{base}} + \\sum_{k=1}^{11} r_k - R_{\\text{credit}}\\right)\\right)$$\n\n"
                "Where $R_{\\text{base}} = 5.0$, and risk indicators $r_k$ contribute additively: New Device ($+25$), Browser Changed ($+15$), IP Changed ($+15$), "
                "Location Changed ($+15$), Keystroke Anomaly ($+20$), Mouse Anomaly ($+20$), AI Isolation Forest Anomaly (up to $+35$), Failed Attempts (up to $+30$), "
                "Extended Inactivity ($+15$), VPN/Proxy Detection ($+15$), and Impossible Travel Velocity ($+35$, triggered when distance/time $> 800\\text{ km/h}$). "
                "Secret PIN validation grants a risk credit $R_{\\text{credit}} = 25.0$.\n\n"
                "The aggregate risk score is classified into four operational tiers: LOW ($R \\le 29$), MEDIUM ($30 \\le R \\le 59$), HIGH ($60 \\le R \\le 79$), "
                "and CRITICAL ($R \\ge 80$)."
            )
        },
        {
            "id": "5.11",
            "title": "SHAP-Based Explainability",
            "content": (
                "To ensure algorithmic transparency, the framework integrates Shapley Additive Explanations (SHAP). Under cooperative game theory, the Shapley "
                "attribution $\\phi_i$ allocates fair contribution values to feature $i$ across all possible coalition subsets $S \\subseteq F \\setminus \\{i\\}$:\n\n"
                "$$\\phi_i(v) = \\sum_{S \\subseteq F \\setminus \\{i\\}} \\frac{|S|!(|F| - |S| - 1)!}{|F|!} \\left[ v(S \\cup \\{i\\}) - v(S) \\right]$$\n\n"
                "In our production implementation (`ExplainableAIService` in `backend/explainable_ai.py`), feature attributions are computed by evaluating feature "
                "deviations against established user baselines, weighted by empirical impact coefficients: Keystroke Speed (1.4), Mouse Speed (1.2), Device Trust (2.0), "
                "Browser Mismatch (1.5), Location Change (1.8), AI Anomaly (2.5), Failed Attempts (2.2), Inactivity (1.0), and VPN Detection (1.6). "
                "Contribution percentages are normalized to sum to 100%, generating human-readable explanations (e.g., 'Typing cadence deviation contributed 34.2% to risk elevation')."
            )
        },
        {
            "id": "5.12",
            "title": "Access Decision Mechanism",
            "content": (
                "The Policy Decision Point executes the final binding decision $\\mathcal{D}$ based on synthesized risk, trust, and resource sensitivity:\n\n"
                "$$\\mathcal{D} = \\begin{cases} "
                "\\text{ALLOW}, & \\text{if } R \\le 29 \\text{ and } T \\ge 60 \\\\ "
                "\\text{ALLOW\\_WITH\\_MONITORING}, & \\text{if } 30 \\le R \\le 39 \\text{ and } T \\ge 50 \\\\ "
                "\\text{STEP\\_UP\\_MFA}, & \\text{if } 40 \\le R \\le 59 \\text{ or } T < 50 \\\\ "
                "\\text{RESTRICT / REVOKE}, & \\text{if } R \\ge 60 \\text{ or } \\text{Session Locked} "
                "\\end{cases}$$\n\n"
                "Sensitive resources (e.g., administrator consoles or private cloud databases) lower risk thresholds by an offset $\\Delta_{\\text{offset}} = 10.0$, "
                "enforcing tighter security boundaries."
            )
        },
        {
            "id": "5.13",
            "title": "Audit Logging",
            "content": (
                "In compliance with enterprise compliance standards (SOC 2, ISO 27001, HIPAA), every security event, policy decision, authentication attempt, "
                "and administrative modification is asynchronously committed to the `audit_logs` table. Audit records capture: event timestamp (UTC ISO-8601), "
                "acting user UUID, event category (`LOGIN`, `MFA_CHALLENGE`, `PIN_VERIFIED`, `POLICY_EVALUATION`, `SESSION_LOCKED`), assessed risk level, "
                "client origin IP, user agent, and a structured JSONB payload detailing contributing risk factors and SHAP feature attributions. "
                "Audit logs are immutable and can only be queried through authenticated administrative endpoints."
            )
        }
    ]
}

CHAPTER_6 = {
    "title": "CHAPTER 6: SYSTEM IMPLEMENTATION",
    "sections": [
        {
            "id": "6.1",
            "title": "Development Environment",
            "content": (
                "The engineering implementation of the Adaptive Zero Trust-AI Framework was developed across a full-stack cross-platform environment. "
                "The backend is developed in Python 3.12 utilizing FastAPI 0.115.6, Uvicorn ASGI server, and Scikit-Learn 1.6.1 within a virtualized Python "
                "environment (`backend/.venv`). The frontend is constructed using Next.js 14.2.35, React 18.2.0, TypeScript 5.3.3, and Tailwind CSS 3.3.6. "
                "Version control and code collaboration were managed through Git and GitHub. The primary state store is hosted on Neon Serverless PostgreSQL 16, "
                "utilizing Psycopg 3.2.3 connection pooling with SSL encryption, backed by an automated local SQLite 3 fallback for disconnected offline development."
            )
        },
        {
            "id": "6.2",
            "title": "Frontend Implementation",
            "content": (
                "The client presentation tier is structured using Next.js 14 App Router architecture. The user interface adheres to a sleek, dark-themed "
                "cybersecurity aesthetic styled with Tailwind CSS (background: `#0f172a`, cards: `#1e293b`, accents: `#0284c7` and `#10b981`). Key frontend "
                "modules include: Authentication Portals (`frontend/app/auth/login`, `register`), Security Settings (`frontend/app/security`), Continuous "
                "Authentication Telemetry Agent (`frontend/app/security/continuous-auth`), Policy Matrices (`frontend/app/dashboard/policies`), "
                "and the Enterprise Administrator Command Center (`frontend/app/admin/*`). Client-side state is managed through Zustand (`lib/auth-store.ts`), "
                "and API communications are handled through an Axios client (`lib/api.ts`) configured with automatic bearer token injection and response interceptors."
            )
        },
        {
            "id": "6.3",
            "title": "Backend Implementation",
            "content": (
                "The backend application is orchestrated through FastAPI (`backend/main.py`), offering high-throughput asynchronous request processing. "
                "The API gateway mounts modular service engines: `TrustRiskEngine` (trust and risk calculations), `ContinuousAuthenticationOrchestrator` "
                "(session lifecycle and CARTA enforcement), `MLModelTrainer` (model loading and inference), `ExplainableAIService` (SHAP attributions), "
                "`FederatedLearningService` (FedAvg coordination), and `HybridCloudService` (gateway routing). Cross-Origin Resource Sharing (CORS) is strictly "
                "restricted to authorized frontend origins, and middleware injects Defense-in-Depth HTTP security headers and measures live request execution latency."
            )
        },
        {
            "id": "6.4",
            "title": "Database Implementation",
            "content": (
                "Database access is unified through `DatabaseManager` and `DatabaseConnection` in `backend/database.py`. The connection manager operates an "
                "asynchronous connection pool (`asyncio.Queue`) connecting to Neon PostgreSQL. If cloud connectivity is unavailable (e.g., DNS error or offline mode), "
                "it gracefully falls back to local SQLite at `backend/zero_trust.db`. The `_ensure_tables()` method automatically provisions 31 required schema tables "
                "and indexes. Single-statement execution constraints under SQLite are safely resolved by delegating multi-statement scripts to `executescript()`, "
                "ensuring flawless database portability."
            )
        },
        {
            "id": "6.5",
            "title": "User Registration and Login",
            "content": (
                "User registration (`POST /api/auth/register`) accepts email, password, and full name. Passwords are salted and hashed using Bcrypt before "
                "persistence. The registration workflow automatically provisions user records with default roles (`operator`), generates email verification tokens, "
                "and initializes default baseline profile records. The login endpoint (`POST /api/auth/login`) verifies password hashes, generates cryptographically "
                "signed JWT access tokens (1-hour expiration) and refresh tokens (7-day expiration), binds the client's device fingerprint, and creates an active "
                "record in `user_sessions`."
            )
        },
        {
            "id": "6.6",
            "title": "Authentication and JWT Management",
            "content": (
                "JWT tokens are generated using PyJWT with HMAC-SHA256 signing (`backend/security.py`). Dependency injection via FastAPI's `Security(bearer_scheme)` "
                "protects all private API endpoints through `get_current_user`. The middleware decodes the JWT, extracts claims, and performs an immediate "
                "database query against `user_sessions`. If the active session is flagged as `LOCKED` (due to inactivity or elevated anomaly), the gateway "
                "aborts request processing and returns HTTP 423 Locked. If the user account is suspended or blocked, HTTP 403 Forbidden is returned."
            )
        },
        {
            "id": "6.7",
            "title": "Adaptive MFA Implementation",
            "content": (
                "Multi-factor authentication integrates standard Time-Based One-Time Passwords (TOTP) via PyOTP alongside custom single-use challenge tokens. "
                "The setup endpoint (`POST /api/auth/mfa/setup`) generates a cryptographically secure base32 secret and renders a standard TOTP URI for QR code scanning. "
                "The verification endpoint (`POST /api/auth/mfa/verify`) validates the 6-digit code against the current timestep window ($\\pm 1$ step tolerance) "
                "and commits `mfa_enabled = TRUE` to the user's database record."
            )
        },
        {
            "id": "6.8",
            "title": "PIN Setup and Verification",
            "content": (
                "To deliver a frictionless step-up authentication mechanism, the framework implements a 6-digit Secret PIN service (`backend/security.py`). "
                "PIN setup enforces strict complexity validation (`validate_secure_pin_strength`), rejecting common patterns (e.g., '123456', '000000', or birthday sequences). "
                "The PIN is salted and hashed using SHA-256 (`pin_hash`). When step-up authentication is demanded by the Policy Decision Point, the client prompts for "
                "the Secret PIN. Successful PIN verification resets failed attempt counters, unlocks the active session, updates `pin_verified = TRUE`, and credits "
                "25 points to the user's risk score."
            )
        },
        {
            "id": "6.9",
            "title": "Continuous Authentication",
            "content": (
                "Continuous authentication is orchestrated through `ContinuousAuthenticationOrchestrator` (`backend/continuous_auth.py`). The client agent "
                "asynchronously transmits telemetry packets containing keystroke intervals, mouse pointer coordinates, click velocity, and client timestamps to "
                "`POST /api/continuous/telemetry`. The orchestrator extracts deviation metrics against the user's rolling historical profile, evaluates behavioral "
                "consistency scores, and triggers the `TrustRiskEngine` to compute instantaneous security scores."
            )
        },
        {
            "id": "6.10",
            "title": "AI Risk Detection",
            "content": (
                "The AI risk detection subsystem (`MLModelTrainer` in `backend/ml_model_training.py`) maintains pre-trained model artifacts serialized via Joblib "
                "in `backend/models/`. During server startup, the system loads: (1) `best_model.joblib` (Gradient Boosting Classifier), (2) `scaler.joblib` "
                "(StandardScaler), (3) `rfe.joblib` (Recursive Feature Elimination selector), (4) `behavioral_anomaly_detector.joblib` (Isolation Forest), "
                "and (5) `behavioral_scaler.joblib` (RobustScaler). Incoming telemetry vectors are transformed and evaluated in sub-millisecond execution times, "
                "outputting threat classifications and anomaly scores."
            )
        },
        {
            "id": "6.11",
            "title": "Trust Score Monitoring",
            "content": (
                "The Trust Score Monitoring service calculates real-time trust metrics ($T \\in [0, 100]$) and maintains a historical time-series in the "
                "`trust_score_history` table. The frontend renders this score using interactive radial progress rings and historical Recharts area graphs "
                "in `frontend/components/dashboard/trust-score-card.tsx`. The card displays the instantaneous trust score, color-coded risk tier (Trusted, Normal, "
                "Suspicious, Restricted), and a natural-language breakdown of contributing trust factors."
            )
        },
        {
            "id": "6.12",
            "title": "SHAP Explainability",
            "content": (
                "Explainable AI is powered by `ExplainableAIService` (`backend/explainable_ai.py`). When an anomaly or threat is detected, the service computes "
                "feature attribution deltas across nine dimensions (keystroke speed, mouse speed, device trust, browser mismatch, location change, AI anomaly score, "
                "failed attempts, idle duration, and VPN detection). The service normalizes feature contributions into percentages and logs them to "
                "`xai_decision_records`. The admin console (`/admin/xai`) renders horizontal bar charts visualizing feature impact rankings for incident investigation."
            )
        },
        {
            "id": "6.13",
            "title": "Admin Dashboard",
            "content": (
                "The Enterprise Administrator Command Center (`frontend/app/admin/*`) provides security officers with comprehensive operational control. "
                "Access is protected by an administrative access key verified via the `x-admin-access-key` HTTP header. The admin dashboard provides dedicated "
                "modules for Security Overview (`/admin/security`), Zero Trust Policy Management (`/admin/policies`), User Governance (`/admin/users`), "
                "Session Management (`/admin/sessions`), Attack Simulation & Threat Emulation (`/admin/phase4`), Federated Learning Management (`/admin/federated-learning`), "
                "and Compliance Auditing (`/admin/audit`)."
            )
        },
        {
            "id": "6.14",
            "title": "Security Event Management",
            "content": (
                "The security event management module tracks active threat indicators (`threat_indicators` table). When risk scores exceed critical thresholds, "
                "the system logs an active indicator detailing indicator type, severity (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), user UUID, session ID, source IP, "
                "and context payload. Administrators can inspect active threats, review automated containment actions, and resolve indicators through the admin portal."
            )
        },
        {
            "id": "6.15",
            "title": "API Integration",
            "content": (
                "The backend publishes over 45 documented RESTful endpoints organized across functional tags: Authentication, Continuous Auth, Trust & Risk, "
                "Policies, Admin Operations, Federated Learning, and Health. Interactive OpenAPI / Swagger documentation is automatically served at `/docs`, "
                "providing request schemas, response models, HTTP status codes, and bearer token authorization testing interfaces."
            )
        }
    ]
}
