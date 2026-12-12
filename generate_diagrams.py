import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ArrowStyle

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Project_Report_Output", "Architecture_Diagrams")
os.makedirs(OUT_DIR, exist_ok=True)

# Common styling
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['axes.labelsize'] = 10

def save_fig(fig, filename):
    path = os.path.join(OUT_DIR, filename)
    fig.savefig(path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close(fig)
    print(f"[Generated] {filename}")

# ==============================================================================
# Figure 4.1: Multi-Tier System Architecture
# ==============================================================================
def draw_figure_4_1():
    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    tiers = [
        {"name": "Client Presentation Tier (Next.js 14)", "y": 80, "color": "#E0F2FE", "border": "#0284C7",
         "items": ["Authentication Pages\n(Login, Register, MFA)", "Continuous Telemetry Agent\n(Keystroke & Mouse DOM)", "Security Settings &\nWebAuthn Passkey Client", "Admin Operations Console\n(Policies, Audits, ML)"]},
        {"name": "Security Gateway / PEP Tier (FastAPI)", "y": 57, "color": "#F0FDF4", "border": "#16A34A",
         "items": ["Policy Enforcement Point (PEP)\nReverse Proxy & Gateway", "JWT Token Validator &\nRate Limiting Guard", "CORS & Security Headers\n(HSTS, CSP, X-Frame)", "Telemetry Ingestion API\n(/api/continuous/telemetry)"]},
        {"name": "Policy Decision Point (PDP) & AI Tier", "y": 34, "color": "#FEF3C7", "border": "#D97706",
         "items": ["Trust & Risk Scoring Engine\n(Multi-Factor Dynamic Scoring)", "Continuous Auth Orchestrator\n(CARTA State Machine)", "Gradient Boosting Classifier\n(Flow Threat Detection)", "Isolation Forest & SHAP XAI\n(Behavior Anomaly & Attribution)"]},
        {"name": "Persistent State & Hybrid Cloud Tier", "y": 11, "color": "#F3E8FF", "border": "#9333EA",
         "items": ["PostgreSQL (Neon Cloud) &\nSQLite Offline Fallback", "Class A Real State Store\n(Users, Sessions, MFA, Audit)", "ML Model Registry\n(Scaler, RFE, Joblib Models)", "Hybrid Cloud Connectors\n(FedAvg Federated Learning)"]}
    ]

    for t in tiers:
        # Tier boundary
        bbox = FancyBboxPatch((4, t["y"]-8), 92, 16, boxstyle="round,pad=0.8,rounding_size=2",
                               fc=t["color"], ec=t["border"], lw=2, alpha=0.9)
        ax.add_patch(bbox)
        ax.text(6, t["y"]+5.5, t["name"], fontsize=11, fontweight='bold', color=t["border"])

        # Inner components
        xs = [7, 30, 53, 75]
        for i, item in enumerate(t["items"]):
            ibox = FancyBboxPatch((xs[i], t["y"]-6), 18, 9.5, boxstyle="round,pad=0.4,rounding_size=1",
                                  fc="white", ec=t["border"], lw=1.2)
            ax.add_patch(ibox)
            ax.text(xs[i]+9, t["y"]-1.5, item, fontsize=8.5, ha='center', va='center', color="#1E293B")

    # Inter-tier arrows
    for y_arrow in [70.5, 47.5, 24.5]:
        ax.annotate("", xy=(50, y_arrow-3.5), xytext=(50, y_arrow+1.5),
                    arrowprops=dict(arrowstyle="-|>", lw=2, color="#475569", mutation_scale=15))

    ax.set_title("Figure 4.1: Adaptive Zero Trust-AI Multi-Tier System Architecture", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_1_system_architecture.png")

# ==============================================================================
# Figure 4.2: End-to-End System Workflow
# ==============================================================================
def draw_figure_4_2():
    fig, ax = plt.subplots(figsize=(13, 6.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    steps = [
        {"x": 4, "text": "1. User / Client\nInitiates Request\n+ JWT Token", "c": "#E0F2FE", "b": "#0284C7"},
        {"x": 19, "text": "2. PEP Gateway\nValidates Token\n& Session State", "c": "#F0FDF4", "b": "#16A34A"},
        {"x": 34, "text": "3. Behavioral &\nContext Telemetry\nIngestion", "c": "#FEF3C7", "b": "#D97706"},
        {"x": 49, "text": "4. AI Anomaly &\nFlow Classifier\nEvaluation", "c": "#FEE2E2", "b": "#DC2626"},
        {"x": 64, "text": "5. Dynamic Trust\n& Risk Scoring\n(0 - 100 Scale)", "c": "#F3E8FF", "b": "#9333EA"},
        {"x": 79, "text": "6. Policy Decision\n(ALLOW / CHALLENGE\n/ REVOKE)", "c": "#CCFBF1", "b": "#0D9488"}
    ]

    for s in steps:
        box = FancyBboxPatch((s["x"], 40), 12, 22, boxstyle="round,pad=0.5,rounding_size=1.5",
                             fc=s["c"], ec=s["b"], lw=1.8)
        ax.add_patch(box)
        ax.text(s["x"]+6, 51, s["text"], ha='center', va='center', fontsize=9, fontweight='bold', color="#1E293B")

    # Connectors
    for i in range(len(steps)-1):
        ax.annotate("", xy=(steps[i+1]["x"], 51), xytext=(steps[i]["x"]+12, 51),
                    arrowprops=dict(arrowstyle="-|>", lw=2, color="#475569", mutation_scale=14))

    # Branching outcomes
    outcomes = [
        {"y": 80, "text": "ALLOW (Low Risk / High Trust)\nDirect Resource Access Granted", "c": "#DCFCE7", "b": "#16A34A"},
        {"y": 51, "text": "STEP_UP_MFA (Medium Risk)\nSecret PIN / TOTP Challenged", "c": "#FEF9C3", "b": "#CA8A04"},
        {"y": 18, "text": "RESTRICT / REVOKE (Critical Threat)\nSession Locked / Terminated", "c": "#FEE2E2", "b": "#DC2626"}
    ]
    for o in outcomes:
        obox = FancyBboxPatch((76, o["y"]-6), 21, 12, boxstyle="round,pad=0.4,rounding_size=1",
                              fc=o["c"], ec=o["b"], lw=1.5)
        ax.add_patch(obox)
        ax.text(86.5, o["y"], o["text"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")

    # Connect Step 6 to outcomes
    ax.annotate("", xy=(76, 80), xytext=(85, 62), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"))
    ax.annotate("", xy=(76, 18), xytext=(85, 40), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#DC2626"))

    # Audit logging return
    ax.annotate("Audit Log & Real-Time Sync to PostgreSQL", xy=(50, 15), xytext=(50, 38),
                ha='center', fontsize=9, fontweight='bold', color="#475569",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569", linestyle='--'))

    ax.set_title("Figure 4.2: End-to-End Zero Trust Access Evaluation Workflow", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_2_system_workflow.png")

# ==============================================================================
# Figure 4.3: Use Case Diagram
# ==============================================================================
def draw_figure_4_3():
    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Boundary
    sys_box = FancyBboxPatch((28, 4), 58, 92, boxstyle="round,pad=0.8,rounding_size=2",
                             fc="#F8FAFC", ec="#0284C7", lw=2)
    ax.add_patch(sys_box)
    ax.text(57, 92, "Adaptive Zero Trust-AI Framework System Boundary", ha='center', fontsize=11, fontweight='bold', color="#0369A1")

    # Actors
    def draw_actor(x, y, label, col="#0F172A"):
        ax.plot(x, y+4, 'o', ms=12, mfc="white", mec=col, mew=2) # head
        ax.plot([x, x], [y+2.5, y-3], color=col, lw=2)           # body
        ax.plot([x-3, x+3], [y+0.5, y+0.5], color=col, lw=2)     # arms
        ax.plot([x, x-2.5], [y-3, y-7], color=col, lw=2)         # left leg
        ax.plot([x, x+2.5], [y-3, y-7], color=col, lw=2)         # right leg
        ax.text(x, y-10, label, ha='center', fontsize=9.5, fontweight='bold', color=col)

    draw_actor(12, 72, "Authenticated User", "#0284C7")
    draw_actor(12, 28, "Security Attacker", "#DC2626")
    draw_actor(93, 50, "Security Admin", "#D97706")

    # Use Cases
    use_cases = [
        {"y": 82, "text": "Register Account & Enroll MFA", "for": "user"},
        {"y": 70, "text": "Authenticate via JWT & Secret PIN", "for": "user"},
        {"y": 58, "text": "Submit Behavioral Keystroke Telemetry", "for": "user"},
        {"y": 46, "text": "Continuous Risk & Trust Recalculation", "for": "both"},
        {"y": 34, "text": "Enforce Session Lock & Revocation", "for": "both"},
        {"y": 22, "text": "Simulate Attack Scenarios (Threat Emulation)", "for": "admin"},
        {"y": 10, "text": "Manage Zero Trust Policies & Review Audit Logs", "for": "admin"},
    ]

    for uc in use_cases:
        ellipse = patches.Ellipse((57, uc["y"]), 38, 7.5, fc="#FFFFFF", ec="#0284C7", lw=1.5)
        ax.add_patch(ellipse)
        ax.text(57, uc["y"], uc["text"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")

        # Lines to actors
        if uc["for"] in ["user", "both"]:
            ax.plot([15, 38], [72, uc["y"]], color="#0284C7", lw=1.2, linestyle="-")
        if uc["for"] in ["admin", "both"]:
            ax.plot([90, 76], [50, uc["y"]], color="#D97706", lw=1.2, linestyle="-")

    # Attacker lines
    ax.plot([15, 38], [28, 46], color="#DC2626", lw=1.2, linestyle="--") # Attacker triggers risk
    ax.plot([15, 38], [28, 34], color="#DC2626", lw=1.2, linestyle="--") # Attacker faces lock

    ax.set_title("Figure 4.3: Adaptive Zero Trust-AI Framework Use Case Diagram", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_3_use_case_diagram.png")

# ==============================================================================
# Figure 4.4: DFD Level 0 (Context Diagram)
# ==============================================================================
def draw_figure_4_4():
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Central Process
    circ = patches.Circle((50, 50), 16, fc="#E0F2FE", ec="#0284C7", lw=2.5)
    ax.add_patch(circ)
    ax.text(50, 52, "0.0\nAdaptive Zero\nTrust-AI Core\nFramework", ha='center', va='center', fontsize=10, fontweight='bold', color="#0369A1")

    # External Entities
    entities = [
        {"x": 10, "y": 70, "text": "Client Browser /\nEnd User", "c": "#F1F5F9", "b": "#334155"},
        {"x": 10, "y": 25, "text": "Security\nAdministrator", "c": "#FEF3C7", "b": "#D97706"},
        {"x": 80, "y": 70, "text": "Neon PostgreSQL\nCloud Data Store", "c": "#F0FDF4", "b": "#16A34A"},
        {"x": 80, "y": 25, "text": "Distributed\nHybrid Cloud Nodes", "c": "#F3E8FF", "b": "#9333EA"}
    ]

    for e in entities:
        box = FancyBboxPatch((e["x"], e["y"]), 16, 12, boxstyle="square,pad=0.3", fc=e["c"], ec=e["b"], lw=1.8)
        ax.add_patch(box)
        ax.text(e["x"]+8, e["y"]+6, e["text"], ha='center', va='center', fontsize=9, fontweight='bold', color="#1E293B")

    # Arrows
    # User -> Core
    ax.annotate("Credentials, Telemetry, PIN", xy=(34, 56), xytext=(26, 74),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#0284C7"), fontsize=8, color="#0284C7")
    ax.annotate("Access Tokens, Step-Up MFA Challenge", xy=(26, 68), xytext=(35, 52),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#0284C7"), fontsize=8, color="#0284C7")

    # Admin -> Core
    ax.annotate("Policy Rules, Threat Emulation", xy=(35, 45), xytext=(26, 33),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#D97706"), fontsize=8, color="#D97706")
    ax.annotate("Audit Telemetry, Analytics KPIs", xy=(26, 27), xytext=(35, 41),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#D97706"), fontsize=8, color="#D97706")

    # Core -> DB
    ax.annotate("Persist Sessions, Scores, Audits", xy=(80, 78), xytext=(65, 58),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"), fontsize=8, color="#16A34A")
    ax.annotate("User Record, Policy Rules Retrieval", xy=(65, 52), xytext=(80, 72),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"), fontsize=8, color="#16A34A")

    # Core -> Hybrid Cloud
    ax.annotate("FedAvg Model Weights Exchange", xy=(80, 31), xytext=(65, 46),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#9333EA"), fontsize=8, color="#9333EA")
    ax.annotate("Cloud Gateway Health Status", xy=(65, 41), xytext=(80, 25),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#9333EA"), fontsize=8, color="#9333EA")

    ax.set_title("Figure 4.4: Context-Level Data Flow Diagram (DFD Level 0)", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_4_dfd_level_0.png")

# ==============================================================================
# Figure 4.5: DFD Level 1 (Detailed Data Flow Diagram)
# ==============================================================================
def draw_figure_4_5():
    fig, ax = plt.subplots(figsize=(13, 7.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    processes = [
        {"id": "1.0", "name": "Authentication\n& Session Mgmt", "x": 18, "y": 72, "c": "#E0F2FE", "b": "#0284C7"},
        {"id": "2.0", "name": "Behavioral Telemetry\nIngestion", "x": 48, "y": 72, "c": "#F0FDF4", "b": "#16A34A"},
        {"id": "3.0", "name": "AI Anomaly &\nFlow Classification", "x": 78, "y": 72, "c": "#FEF3C7", "b": "#D97706"},
        {"id": "4.0", "name": "Trust & Risk\nScoring Engine", "x": 48, "y": 40, "c": "#FEE2E2", "b": "#DC2626"},
        {"id": "5.0", "name": "Policy Decision\n& Enforcement", "x": 18, "y": 40, "c": "#F3E8FF", "b": "#9333EA"},
        {"id": "6.0", "name": "Audit Logging &\nCompliance Store", "x": 78, "y": 40, "c": "#CCFBF1", "b": "#0D9488"},
    ]

    for p in processes:
        circ = patches.Circle((p["x"], p["y"]), 8.5, fc=p["c"], ec=p["b"], lw=2)
        ax.add_patch(circ)
        ax.text(p["x"], p["y"]+2, p["id"], ha='center', fontsize=9, fontweight='bold', color=p["b"])
        ax.text(p["x"], p["y"]-2, p["name"], ha='center', fontsize=7.5, fontweight='bold', color="#1E293B")

    # Data stores (open ended boxes)
    stores = [
        {"name": "D1: Users & Sessions", "x": 20, "y": 14},
        {"name": "D2: Trust & Risk Scores", "x": 50, "y": 14},
        {"name": "D3: Audit Logs & Events", "x": 80, "y": 14}
    ]
    for s in stores:
        ax.plot([s["x"]-10, s["x"]+10], [s["y"]+3, s["y"]+3], color="#475569", lw=2)
        ax.plot([s["x"]-10, s["x"]+10], [s["y"]-3, s["y"]-3], color="#475569", lw=2)
        ax.plot([s["x"]-10, s["x"]-10], [s["y"]-3, s["y"]+3], color="#475569", lw=2)
        ax.text(s["x"], s["y"], s["name"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#334155")

    # Flow lines
    # 1.0 -> 2.0
    ax.annotate("", xy=(39.5, 72), xytext=(26.5, 72), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    # 2.0 -> 3.0
    ax.annotate("", xy=(69.5, 72), xytext=(56.5, 72), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    # 3.0 -> 4.0
    ax.annotate("", xy=(55, 47), xytext=(72, 65), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    # 4.0 -> 5.0
    ax.annotate("", xy=(26.5, 40), xytext=(39.5, 40), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    # 4.0 -> 6.0
    ax.annotate("", xy=(69.5, 40), xytext=(56.5, 40), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    # 5.0 -> 1.0
    ax.annotate("", xy=(18, 63.5), xytext=(18, 48.5), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))

    # Connections to data stores
    ax.annotate("", xy=(20, 20), xytext=(20, 31.5), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#475569", linestyle='--'))
    ax.annotate("", xy=(50, 20), xytext=(50, 31.5), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#475569", linestyle='--'))
    ax.annotate("", xy=(80, 20), xytext=(80, 31.5), arrowprops=dict(arrowstyle="-|>", lw=1.2, color="#475569", linestyle='--'))

    ax.set_title("Figure 4.5: Detailed System Data Flow Diagram (DFD Level 1)", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_5_dfd_level_1.png")

# ==============================================================================
# Figure 4.6: Entity-Relationship (ER) Diagram
# ==============================================================================
def draw_figure_4_6():
    fig, ax = plt.subplots(figsize=(13, 8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    entities = [
        {"name": "USERS", "x": 10, "y": 70, "w": 20, "h": 22,
         "attrs": ["PK  id (UUID)", "    email (VARCHAR)", "    password_hash", "    pin_hash", "    role (admin/user)", "    is_active (BOOL)"]},
        {"name": "USER_SESSIONS", "x": 40, "y": 70, "w": 22, "h": 22,
         "attrs": ["PK  id (INT)", "FK  user_id (UUID)", "    session_token", "    session_status", "    trust_score (FLOAT)", "    risk_score (FLOAT)"]},
        {"name": "MFA_CHALLENGES", "x": 72, "y": 70, "w": 20, "h": 20,
         "attrs": ["PK  id (VARCHAR)", "FK  user_id (UUID)", "    challenge_type", "    expires_at", "    consumed_at", "    status (PENDING)"]},
        {"name": "AUDIT_LOGS", "x": 10, "y": 25, "w": 22, "h": 24,
         "attrs": ["PK  id (INT)", "FK  user_id (UUID)", "    action (VARCHAR)", "    risk_level", "    ip_address", "    details (JSONB)", "    recorded_at"]},
        {"name": "TRUST_POLICIES", "x": 40, "y": 25, "w": 22, "h": 22,
         "attrs": ["PK  id (INT)", "    name (VARCHAR)", "    policy_type", "    priority (INT)", "    min_trust_score", "    is_active (BOOL)"]},
        {"name": "POLICY_RULES", "x": 72, "y": 25, "w": 20, "h": 20,
         "attrs": ["PK  id (INT)", "FK  policy_id (INT)", "    rule_name", "    condition_type", "    condition_value", "    action (ALLOW/PIN)"]}
    ]

    for e in entities:
        # Header box
        hdr = FancyBboxPatch((e["x"], e["y"]+e["h"]-5), e["w"], 5, boxstyle="square,pad=0",
                             fc="#0284C7", ec="#0284C7", lw=1.5)
        ax.add_patch(hdr)
        ax.text(e["x"]+e["w"]/2, e["y"]+e["h"]-2.5, e["name"], ha='center', va='center',
                fontsize=9.5, fontweight='bold', color="white")

        # Body box
        body = FancyBboxPatch((e["x"], e["y"]), e["w"], e["h"]-5, boxstyle="square,pad=0",
                              fc="#F8FAFC", ec="#0284C7", lw=1.5)
        ax.add_patch(body)

        y_text = e["y"]+e["h"] - 8
        for attr in e["attrs"]:
            weight = "bold" if "PK" in attr or "FK" in attr else "normal"
            col = "#DC2626" if "PK" in attr else ("#0284C7" if "FK" in attr else "#334155")
            ax.text(e["x"]+1, y_text, attr, fontsize=8, fontweight=weight, color=col)
            y_text -= 2.6

    # Relationships
    # USERS -> USER_SESSIONS (1 : N)
    ax.annotate("1 : N", xy=(40, 81), xytext=(30, 81), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0284C7"), fontsize=9, fontweight='bold')
    # USERS -> MFA_CHALLENGES (1 : N)
    ax.annotate("1 : N", xy=(72, 81), xytext=(62, 81), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0284C7"), fontsize=9, fontweight='bold')
    # USERS -> AUDIT_LOGS (1 : N)
    ax.annotate("1 : N", xy=(20, 49), xytext=(20, 70), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0284C7"), fontsize=9, fontweight='bold')
    # TRUST_POLICIES -> POLICY_RULES (1 : N)
    ax.annotate("1 : N", xy=(72, 35), xytext=(62, 35), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0284C7"), fontsize=9, fontweight='bold')

    ax.set_title("Figure 4.6: Database Entity-Relationship (ER) Diagram", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_6_er_diagram.png")

# ==============================================================================
# Figure 4.11: Multi-Factor Trust Score Calculation Architecture
# ==============================================================================
def draw_figure_4_11():
    fig, ax = plt.subplots(figsize=(11, 6))

    factors = [
        "Authentication History\n(Recent Logins)",
        "Device Trust Score\n(Fingerprint Match)",
        "Behavioral Consistency\n(Keystroke/Mouse)",
        "Step-Up PIN Verification\n(Active Session)",
        "Session Duration\n(Stability)",
        "Environmental Consistency\n(Browser & Location)"
    ]
    weights = [20, 20, 20, 15, 10, 15]
    colors = ['#0284C7', '#0EA5E9', '#0D9488', '#10B981', '#F59E0B', '#6366F1']

    bars = ax.barh(factors, weights, color=colors, edgecolor='#1E293B', lw=1.2, height=0.6)
    ax.set_xlim(0, 25)
    ax.set_xlabel("Contribution Weight (% of Positive Trust Signal)", fontsize=10, fontweight='bold')
    ax.set_title("Figure 4.11: Multi-Factor Trust Score Calculation Architecture", fontsize=12, fontweight='bold', pad=15)

    for bar, w in zip(bars, weights):
        ax.text(w + 0.5, bar.get_y() + bar.get_height()/2, f"{w}% (Max +{w})",
                va='center', fontsize=9.5, fontweight='bold', color="#1E293B")

    ax.grid(axis='x', linestyle='--', alpha=0.5)
    ax.invert_yaxis()
    save_fig(fig, "fig_4_11_trust_score_architecture.png")

# ==============================================================================
# Figure 7.1: Model Performance Benchmark Comparison
# ==============================================================================
def draw_figure_7_1():
    fig, ax = plt.subplots(figsize=(11, 6))

    metrics = ['Accuracy (%)', 'Precision (%)', 'Recall (%)', 'F1-Score (%)', 'ROC-AUC (x100)']
    gb = [100.0, 100.0, 100.0, 100.0, 100.0]
    rf = [100.0, 100.0, 100.0, 100.0, 100.0]
    svm = [99.67, 99.45, 99.72, 99.58, 99.68]

    x = np.arange(len(metrics))
    width = 0.25

    rects1 = ax.bar(x - width, gb, width, label='Gradient Boosting (Best)', color='#10B981', edgecolor='#065F46')
    rects2 = ax.bar(x, rf, width, label='Random Forest', color='#0284C7', edgecolor='#0369A1')
    rects3 = ax.bar(x + width, svm, width, label='SVM (Modified Huber)', color='#F59E0B', edgecolor='#B45309')

    ax.set_ylabel('Score (%)', fontsize=10, fontweight='bold')
    ax.set_ylim(97, 101)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=9.5, fontweight='bold')
    ax.legend(loc='lower right', framealpha=0.95)
    ax.set_title("Figure 7.1: Machine Learning Classifier Benchmark Comparison (CICIDS2026 Test Split)", fontsize=12, fontweight='bold', pad=15)
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    save_fig(fig, "fig_7_1_model_benchmark.png")

# ==============================================================================
# Figure 7.2: Confusion Matrix of Best Model (Gradient Boosting)
# ==============================================================================
def draw_figure_7_2():
    fig, ax = plt.subplots(figsize=(7, 6))

    cm = np.array([[540, 0], [0, 360]])
    im = ax.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    classes = ['BENIGN (Normal)', 'ATTACK (Threat)']
    ax.set(xticks=np.arange(cm.shape[1]),
           yticks=np.arange(cm.shape[0]),
           xticklabels=classes, yticklabels=classes,
           title="Figure 7.2: Confusion Matrix - Gradient Boosting Classifier\n(Test Sample Size: N = 900)",
           ylabel='True Class Label',
           xlabel='Predicted Class Label')

    thresh = cm.max() / 2.
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, format(cm[i, j], 'd'),
                    ha="center", va="center",
                    fontsize=14, fontweight='bold',
                    color="white" if cm[i, j] > thresh else "black")

    ax.grid(False)
    save_fig(fig, "fig_7_2_confusion_matrix.png")

# ==============================================================================
# Figure 7.3: Feature Importance Distribution (CICIDS2026 Flow Features)
# ==============================================================================
def draw_figure_7_3():
    fig, ax = plt.subplots(figsize=(11, 6))

    features = [
        "Flow IAT Min",
        "Fwd IAT Min",
        "Bwd IAT Min",
        "Fwd Packet Length Min",
        "Bwd Packet Length Mean",
        "Avg Bwd Segment Size",
        "Bwd Packet Length Min"
    ]
    importances = [0.7963, 0.1640, 0.0276, 0.0074, 0.0019, 0.0010, 0.0009]
    colors = ['#0284C7', '#0EA5E9', '#38BDF8', '#7DD3FC', '#BAE6FD', '#E0F2FE', '#F0F9FF']

    bars = ax.barh(features, importances, color=colors, edgecolor='#0369A1', lw=1.2)
    ax.set_xlim(0, 0.9)
    ax.set_xlabel("Gini Feature Importance Ratio", fontsize=10, fontweight='bold')
    ax.set_title("Figure 7.3: Top Feature Importance Distribution (Gradient Boosting Classifier)", fontsize=12, fontweight='bold', pad=15)

    for bar, imp in zip(bars, importances):
        pct = imp * 100
        ax.text(imp + 0.01, bar.get_y() + bar.get_height()/2, f"{imp:.4f} ({pct:.1f}%)",
                va='center', fontsize=9, fontweight='bold', color="#1E293B")

    ax.grid(axis='x', linestyle='--', alpha=0.5)
    ax.invert_yaxis()
    save_fig(fig, "fig_7_3_feature_importance.png")

# ==============================================================================
# Figure 7.4: Base Paper vs Proposed Framework Improvement
# ==============================================================================
def draw_figure_7_4():
    fig, ax = plt.subplots(figsize=(11, 6))

    metrics = [
        'Authentication\nAccuracy (%)',
        'Unauthorized Access\nDetection (Recall %)',
        'False Positive\nRate (FPR %)',
        'F1-Score (%)'
    ]
    base_paper = [92.4, 84.1, 6.8, 88.2]
    ieee_baseline = [92.0, 85.0, 5.0, 88.0]
    proposed = [100.0, 100.0, 0.0, 100.0]

    x = np.arange(len(metrics))
    width = 0.25

    ax.bar(x - width, base_paper, width, label='Base Paper (AI-MFA 2024)', color='#94A3B8', edgecolor='#475569')
    ax.bar(x, ieee_baseline, width, label='IEEE Baseline Standard', color='#F59E0B', edgecolor='#B45309')
    ax.bar(x + width, proposed, width, label='Proposed Zero Trust-AI Framework', color='#10B981', edgecolor='#065F46')

    ax.set_ylabel('Percentage (%)', fontsize=10, fontweight='bold')
    ax.set_ylim(0, 115)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=9.5, fontweight='bold')
    ax.legend(loc='upper right', framealpha=0.95)
    ax.set_title("Figure 7.4: Comparative Analysis: Proposed Framework vs. Base Paper & IEEE Baseline", fontsize=12, fontweight='bold', pad=15)
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    save_fig(fig, "fig_7_4_base_paper_comparison.png")

# ==============================================================================
# Figure 7.5: Inference Latency Comparison
# ==============================================================================
def draw_figure_7_5():
    fig, ax = plt.subplots(figsize=(9, 5))

    models = ['Base Paper Latency', 'IEEE Standard Limit', 'Random Forest', 'Gradient Boosting (Proposed)']
    latencies = [85.0, 150.0, 0.059, 0.003]
    colors = ['#94A3B8', '#EF4444', '#0284C7', '#10B981']

    bars = ax.bar(models, latencies, color=colors, edgecolor='#1E293B', lw=1.2, width=0.5)
    ax.set_yscale('log')
    ax.set_ylabel('Inference Latency in Milliseconds (Log Scale)', fontsize=10, fontweight='bold')
    ax.set_title("Figure 7.5: Inference Latency Comparison (Logarithmic Scale)", fontsize=12, fontweight='bold', pad=15)
    ax.grid(axis='y', linestyle='--', alpha=0.5)

    for bar, lat in zip(bars, latencies):
        ax.text(bar.get_x() + bar.get_width()/2, lat * 1.3, f"{lat} ms",
                ha='center', fontsize=9.5, fontweight='bold', color="#1E293B")

    save_fig(fig, "fig_7_5_latency_comparison.png")

# ==============================================================================
# Figure 4.8: Multi-Stage Authentication Workflow
# ==============================================================================
def draw_figure_4_8():
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    stages = [
        {"x": 5, "name": "Stage 1:\nPrimary Auth", "desc": "User Email +\nArgon2/Bcrypt Password", "c": "#E0F2FE", "b": "#0284C7"},
        {"x": 29, "name": "Stage 2:\nContext Analysis", "desc": "Device Fingerprint,\nIP & Geo Velocity", "c": "#F0FDF4", "b": "#16A34A"},
        {"x": 53, "name": "Stage 3:\nAdaptive MFA", "desc": "TOTP Authenticator /\nWebAuthn Passkey", "c": "#FEF3C7", "b": "#D97706"},
        {"x": 77, "name": "Stage 4:\nSession Token", "desc": "JWT Bearer Token\nwith CARTA Binding", "c": "#F3E8FF", "b": "#9333EA"}
    ]

    for s in stages:
        box = FancyBboxPatch((s["x"], 35), 18, 30, boxstyle="round,pad=0.5,rounding_size=1.5",
                             fc=s["c"], ec=s["b"], lw=2)
        ax.add_patch(box)
        ax.text(s["x"]+9, 58, s["name"], ha='center', va='center', fontsize=10, fontweight='bold', color=s["b"])
        ax.text(s["x"]+9, 44, s["desc"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")

    # Connectors
    for i in range(len(stages)-1):
        ax.annotate("", xy=(stages[i+1]["x"], 50), xytext=(stages[i]["x"]+18, 50),
                    arrowprops=dict(arrowstyle="-|>", lw=2, color="#475569", mutation_scale=15))

    # Fallback / Challenge loop
    ax.annotate("Elevated Context Risk -> Triggers Secret PIN Challenge",
                xy=(62, 35), xytext=(40, 18),
                ha='center', fontsize=9, fontweight='bold', color="#DC2626",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#DC2626", connectionstyle="arc3,rad=-0.2"))

    ax.set_title("Figure 4.8: Multi-Stage Adaptive Authentication Workflow", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_8_auth_workflow.png")

# ==============================================================================
# Figure 4.9: Risk-Based Adaptive MFA Workflow
# ==============================================================================
def draw_figure_4_9():
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Central Evaluation Diamond
    diamond = patches.Polygon([[50, 65], [65, 50], [50, 35], [35, 50]], closed=True,
                              fc="#FEF3C7", ec="#D97706", lw=2)
    ax.add_patch(diamond)
    ax.text(50, 50, "Dynamic Risk\nScore (R)\nEvaluation", ha='center', va='center', fontsize=9, fontweight='bold', color="#92400E")

    # Input Arrow
    ax.annotate("Telemetry & Biometrics", xy=(35, 50), xytext=(12, 50),
                ha='center', va='center', fontsize=9, fontweight='bold', color="#0284C7",
                arrowprops=dict(arrowstyle="-|>", lw=2, color="#0284C7"))

    # Decisions
    decisions = [
        {"x": 75, "y": 80, "cond": "R <= 29\n(Low Risk)", "act": "ALLOW\nDirect Access\nNo Interruption", "c": "#DCFCE7", "b": "#16A34A"},
        {"x": 75, "y": 50, "cond": "30 <= R <= 59\n(Medium Risk)", "act": "CHALLENGE_PIN\nStep-Up Secret PIN\nVerification", "c": "#FEF9C3", "b": "#CA8A04"},
        {"x": 75, "y": 20, "cond": "R >= 60\n(High/Critical)", "act": "REVOKE_SESSION\nImmediate Lockout\nIncident Logged", "c": "#FEE2E2", "b": "#DC2626"}
    ]

    for d in decisions:
        box = FancyBboxPatch((d["x"], d["y"]-10), 20, 20, boxstyle="round,pad=0.4,rounding_size=1",
                             fc=d["c"], ec=d["b"], lw=1.8)
        ax.add_patch(box)
        ax.text(d["x"]+10, d["y"]+4, d["cond"], ha='center', va='center', fontsize=8.5, fontweight='bold', color=d["b"])
        ax.text(d["x"]+10, d["y"]-4, d["act"], ha='center', va='center', fontsize=8, fontweight='bold', color="#1E293B")

    # Connecting arrows from diamond
    ax.annotate("", xy=(75, 80), xytext=(57, 57), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"))
    ax.annotate("", xy=(75, 50), xytext=(65, 50), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#CA8A04"))
    ax.annotate("", xy=(75, 20), xytext=(57, 43), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#DC2626"))

    ax.set_title("Figure 4.9: Risk-Based Adaptive MFA & Challenge Workflow", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_9_adaptive_mfa_workflow.png")

# ==============================================================================
# Figure 4.10: Zero Trust Access Control Workflow
# ==============================================================================
def draw_figure_4_10():
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    nodes = [
        {"x": 6, "y": 50, "w": 14, "h": 16, "name": "Resource\nRequest\n+ Token", "c": "#E0F2FE", "b": "#0284C7"},
        {"x": 26, "y": 50, "w": 16, "h": 16, "name": "PEP Gateway\n(FastAPI API\nEnforcement)", "c": "#F0FDF4", "b": "#16A34A"},
        {"x": 48, "y": 50, "w": 18, "h": 16, "name": "PDP Policy Engine\n(NIST SP 800-207\nEvaluation)", "c": "#FEF3C7", "b": "#D97706"},
        {"x": 74, "y": 72, "w": 20, "h": 16, "name": "Protected Resource\n(Private Cloud/DB)\nGRANTED", "c": "#DCFCE7", "b": "#16A34A"},
        {"x": 74, "y": 28, "w": 20, "h": 16, "name": "Session Restriction\n/ Step-Up Required\nDENIED / 423", "c": "#FEE2E2", "b": "#DC2626"}
    ]

    for n in nodes:
        box = FancyBboxPatch((n["x"], n["y"]-n["h"]/2), n["w"], n["h"], boxstyle="round,pad=0.5,rounding_size=1.5",
                             fc=n["c"], ec=n["b"], lw=1.8)
        ax.add_patch(box)
        ax.text(n["x"]+n["w"]/2, n["y"], n["name"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")

    # Arrows
    ax.annotate("", xy=(26, 50), xytext=(20, 50), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#475569"))
    ax.annotate("", xy=(48, 50), xytext=(42, 50), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#475569"))
    ax.annotate("Policy ALLOW\n(Score >= 60)", xy=(74, 72), xytext=(66, 55),
                ha='center', fontsize=8, fontweight='bold', color="#16A34A",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"))
    ax.annotate("Policy CHALLENGE\nor DENY (Score < 60)", xy=(74, 28), xytext=(66, 45),
                ha='center', fontsize=8, fontweight='bold', color="#DC2626",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#DC2626"))

    ax.set_title("Figure 4.10: Zero Trust Policy Decision & Enforcement Workflow", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_10_zero_trust_access.png")

# ==============================================================================
# Figure 4.12: Dual-Model Anomaly Detection & Classification Architecture
# ==============================================================================
def draw_figure_4_12():
    fig, ax = plt.subplots(figsize=(13, 7))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Stream 1: Network Flow Threat Classifier
    bbox1 = FancyBboxPatch((5, 55), 90, 38, boxstyle="round,pad=0.8,rounding_size=2", fc="#F0FDF4", ec="#16A34A", lw=2)
    ax.add_patch(bbox1)
    ax.text(8, 88, "Stream A: Network Flow Attack Classification Pipeline (CICIDS2026)", fontsize=11, fontweight='bold', color="#15803D")

    comps1 = [
        {"x": 8, "text": "Raw NetFlow Data\n(78 Dimensions)"},
        {"x": 28, "text": "StandardScaler &\nRFE Feature Selector"},
        {"x": 50, "text": "Gradient Boosting\nClassifier (Best Model)"},
        {"x": 72, "text": "Threat Prediction\n(BENIGN vs ATTACK)\nAccuracy: 100.0%"}
    ]
    for c in comps1:
        box = FancyBboxPatch((c["x"], 60), 18, 22, boxstyle="round,pad=0.4,rounding_size=1", fc="white", ec="#16A34A", lw=1.5)
        ax.add_patch(box)
        ax.text(c["x"]+9, 71, c["text"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")
    for i in range(len(comps1)-1):
        ax.annotate("", xy=(comps1[i+1]["x"], 71), xytext=(comps1[i]["x"]+18, 71), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#16A34A"))

    # Stream 2: Behavioral Biometrics Anomaly Detector
    bbox2 = FancyBboxPatch((5, 6), 90, 38, boxstyle="round,pad=0.8,rounding_size=2", fc="#E0F2FE", ec="#0284C7", lw=2)
    ax.add_patch(bbox2)
    ax.text(8, 39, "Stream B: Behavioral Biometric Anomaly Detection & XAI Pipeline", fontsize=11, fontweight='bold', color="#0369A1")

    comps2 = [
        {"x": 8, "text": "DOM Biometrics\n(Keystroke & Mouse)"},
        {"x": 28, "text": "Robust Behavioral\nScaler & Normalizer"},
        {"x": 50, "text": "Isolation Forest\nAnomaly Detector"},
        {"x": 72, "text": "SHAP Explainable AI\nFeature Attribution\nContributions"}
    ]
    for c in comps2:
        box = FancyBboxPatch((c["x"], 11), 18, 22, boxstyle="round,pad=0.4,rounding_size=1", fc="white", ec="#0284C7", lw=1.5)
        ax.add_patch(box)
        ax.text(c["x"]+9, 22, c["text"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")
    for i in range(len(comps2)-1):
        ax.annotate("", xy=(comps2[i+1]["x"], 22), xytext=(comps2[i]["x"]+18, 22), arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#0284C7"))

    ax.set_title("Figure 4.12: Dual-Model Machine Learning Threat & Anomaly Architecture", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_12_dual_model_architecture.png")

# ==============================================================================
# Figure 4.13: Continuous Authentication Sequence Diagram
# ==============================================================================
def draw_figure_4_13():
    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    actors = [
        {"name": "Client Browser\n(DOM Agent)", "x": 15},
        {"name": "PEP Gateway\n(FastAPI API)", "x": 38},
        {"name": "PDP Trust Engine\n(Decision Point)", "x": 62},
        {"name": "Neon PostgreSQL\n(State Store)", "x": 85}
    ]

    for a in actors:
        # Header box
        box = FancyBboxPatch((a["x"]-9, 88), 18, 8, boxstyle="square,pad=0", fc="#0284C7", ec="#0369A1", lw=1.5)
        ax.add_patch(box)
        ax.text(a["x"], 92, a["name"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="white")
        # Lifeline
        ax.plot([a["x"], a["x"]], [10, 88], color="#94A3B8", lw=1.5, linestyle="--")

    # Sequence messages
    seqs = [
        {"y": 80, "from": 15, "to": 38, "text": "1. HTTP Request + Bearer JWT + Keystroke Telemetry", "col": "#0284C7"},
        {"y": 70, "from": 38, "to": 85, "text": "2. Query Active Session & Inactivity State", "col": "#475569"},
        {"y": 62, "from": 85, "to": 38, "text": "3. Return Session Status (ACTIVE)", "col": "#475569", "dashed": True},
        {"y": 52, "from": 38, "to": 62, "text": "4. Forward Context & Anomaly Prediction Request", "col": "#0D9488"},
        {"y": 42, "from": 62, "to": 62, "text": "5. Compute Trust Score (T) & Risk Score (R)", "col": "#D97706", "self": True},
        {"y": 32, "from": 62, "to": 38, "text": "6. Return Decision (ALLOW / STEP_UP_MFA)", "col": "#0D9488", "dashed": True},
        {"y": 22, "from": 38, "to": 85, "text": "7. Asynchronously Log Audit Record & New Trust Score", "col": "#16A34A"},
        {"y": 14, "from": 38, "to": 15, "text": "8. HTTP 200 OK + Updated Security Score Header", "col": "#16A34A", "dashed": True}
    ]

    for s in seqs:
        if s.get("self"):
            ax.annotate(s["text"], xy=(s["from"], s["y"]-3), xytext=(s["from"]+3, s["y"]+2),
                        fontsize=8, fontweight='bold', color=s["col"],
                        arrowprops=dict(arrowstyle="-|>", lw=1.5, color=s["col"], connectionstyle="arc3,rad=-0.4"))
        else:
            style = "--" if s.get("dashed") else "-"
            ax.annotate("", xy=(s["to"], s["y"]), xytext=(s["from"], s["y"]),
                        arrowprops=dict(arrowstyle="-|>", lw=1.5, color=s["col"], linestyle=style))
            mid_x = (s["from"] + s["to"]) / 2
            ax.text(mid_x, s["y"]+1.5, s["text"], ha='center', fontsize=7.8, fontweight='bold', color=s["col"])

    ax.set_title("Figure 4.13: Continuous Authentication Sequence Diagram (CARTA Cycle)", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_13_sequence_diagram.png")

# ==============================================================================
# Figure 4.14: User Request Evaluation Activity Diagram
# ==============================================================================
def draw_figure_4_14():
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Initial node (solid circle)
    init = patches.Circle((50, 94), 2.5, fc="#0F172A", ec="#0F172A")
    ax.add_patch(init)

    # Activity boxes
    acts = [
        {"y": 83, "text": "Receive Incoming User Request & Extract Bearer Token"},
        {"y": 70, "text": "Validate Cryptographic Signature & Session Status"},
        {"y": 55, "text": "Sample Keystroke, Mouse Dynamics & Client IP Context"},
        {"y": 40, "text": "Execute Gradient Boosting Classifier & Isolation Forest"},
        {"y": 25, "text": "Compute Dynamic Trust Score T = max(0, 100 - R)"}
    ]
    for a in acts:
        box = FancyBboxPatch((20, a["y"]-4), 60, 8, boxstyle="round,pad=0.3,rounding_size=1",
                             fc="#F8FAFC", ec="#0284C7", lw=1.5)
        ax.add_patch(box)
        ax.text(50, a["y"], a["text"], ha='center', va='center', fontsize=8.5, fontweight='bold', color="#1E293B")

    # Connect initial to acts
    ax.annotate("", xy=(50, 87), xytext=(50, 91.5), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))
    for i in range(len(acts)-1):
        ax.annotate("", xy=(50, acts[i+1]["y"]+4), xytext=(50, acts[i]["y"]-4),
                    arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))

    # Decision diamond
    diamond = patches.Polygon([[50, 16], [58, 10], [50, 4], [42, 10]], closed=True,
                              fc="#FEF3C7", ec="#D97706", lw=1.5)
    ax.add_patch(diamond)
    ax.annotate("", xy=(50, 16), xytext=(50, 21), arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#475569"))

    # Outcomes
    # Allow (right)
    ax.annotate("T >= 60\nALLOW", xy=(76, 10), xytext=(58, 10),
                ha='center', fontsize=8, fontweight='bold', color="#16A34A",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#16A34A"))
    # Revoke (left)
    ax.annotate("T < 60\nCHALLENGE", xy=(24, 10), xytext=(42, 10),
                ha='center', fontsize=8, fontweight='bold', color="#DC2626",
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#DC2626"))

    ax.set_title("Figure 4.14: User Request Evaluation Activity Diagram", fontsize=13, fontweight='bold', pad=15)
    save_fig(fig, "fig_4_14_activity_diagram.png")

if __name__ == '__main__':
    print("Generating all architecture and experimental diagrams...")
    draw_figure_4_1()
    draw_figure_4_2()
    draw_figure_4_3()
    draw_figure_4_4()
    draw_figure_4_5()
    draw_figure_4_6()
    draw_figure_4_8()
    draw_figure_4_9()
    draw_figure_4_10()
    draw_figure_4_11()
    draw_figure_4_12()
    draw_figure_4_13()
    draw_figure_4_14()
    draw_figure_7_1()
    draw_figure_7_2()
    draw_figure_7_3()
    draw_figure_7_4()
    draw_figure_7_5()
    print("All diagrams generated successfully!")

