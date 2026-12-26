# Project Overview

## 1. Purpose & Motivation

The **Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security** addresses post-login identity vulnerabilities present in traditional perimeter security and static $t=0$ MFA systems. Once an attacker replays a session token, hijacks an unlocked workstation, or launches multi-stage network reconnaissance, static login verification provides zero ongoing protection.

Aligned with **NIST SP 800-207 (Zero Trust Architecture)** and **Gartner CARTA (Continuous Adaptive Risk and Trust Assessment)**, this project replaces implicit post-login trust with continuous multi-signal verification across behavioral telemetry, device posture, hybrid-cloud zone policies, and AI network flow classification.

---

## 2. Actual Technology Stack (Verified From Manifests)

| Layer | Technology / Package | Purpose in Project |
|---|---|---|
| **Frontend UI** | Next.js (`^14.0.0`), React (`^18.2.0`), TypeScript, Tailwind CSS (`^3.3.6`), Recharts, Lucide Icons | 37-route App Router UI, User & Admin SOC Consoles, `behaviorTracker.ts`, Same-Origin BFF proxies |
| **Identity Provider** | Neon Auth (`@neondatabase/neon-js` / Neon Auth endpoints), JWKS (`RS256` / `EdDSA`) | Account provisioning email verification, Forgot Password OTP, and Sign-In OTP for Secure PIN reset |
| **Backend API / PEP** | Python 3.11+, FastAPI `0.115.6`, Uvicorn `0.34.0`, Pydantic `v2` | REST APIs, Security Headers, Origin/Referer CSRF, SQL Rate Limiting, HTTP 423 Lock Guard |
| **Persistence** | Neon Cloud PostgreSQL (`psycopg 3.2.3` + `psycopg-pool 3.2.6`), SQLite (`aiosqlite >=0.20.0`) | Primary managed PostgreSQL store with automatic `backend/zero_trust.db` local SQLite fallback (34 tables) |
| **Security Crypto** | `PyJWT 2.13.0`, `python-jose 3.5.0`, `bcrypt 4.0.1`, `passlib 1.7.4`, `cryptography` | Session JWTs (`HS256`), JWKS token validation, bcrypt password & 6-digit PIN hashing |
| **AI / ML Stack** | `scikit-learn 1.6.1`, `xgboost 3.5.0`, `lightgbm 4.7.0`, `catboost 1.2.10`, `optuna 5.1.0` | Isolation Forest anomaly detection, dual-phase 17-class CICIDS2017 ensemble, FedAvg prototype |
| **Reporting & Visuals** | `reportlab >=4.0.0`, `python-docx 1.2.0`, `matplotlib`, `seaborn` | PDF User Activity Statements (`pdf_report.py`), research benchmark plots, documentation exports |

---

## 3. Feature Implementation Status Matrix (Strict Honesty Audit)

To maintain academic and engineering transparency, every subsystem is categorized strictly by its verified runtime behavior in source code:

| Subsystem | Status | Actual Implementation Scope |
|---|---|---|
| **User Registration, Login & Two-Stage MFA** | **Production Implemented** | 5-rule strong password validation, email verification gating, `mfa_challenges` atomic single-use 6-digit PIN challenge |
| **Neon Auth OTP Recovery & Self-Service PIN Reset** | **Production Implemented** | Uses existing Neon Auth Sign-In OTP + `HttpOnly` `pin_reset_session` cookie + single-use `pin_reset_tokens` without external SMTP |
| **Continuous DOM Behavioral Auth & HTTP 423 Lock** | **Production Implemented** | `behaviorTracker.ts` -> `/api/continuous/events` & `/api/session/heartbeat`; 120-tree `IsolationForest` + DB `LOCKED` -> HTTP 423 modal unlock |
| **Zero Trust Risk Scoring & Policy Engine** | **Production Implemented** | Deterministic Trust/Risk formulas (`backend/trust_risk_engine.py`), DB-driven policy CRUD (`trust_policies`), `ALLOW`/`CHALLENGE`/`DENY` enforcement |
| **17-Class CICIDS2017 Network Intrusion Classifier** | **Production Implemented** | Leak-free Phase I (`92.36%`) & Phase II (`96.72%` Optuna Soft-Voting) trained & evaluated on `500,000` flows (`data/raw/CICIDS2017/CICIDS2017.csv`) |
| **SHAP-Aligned XAI & PDF User Statements** | **Production Implemented** | 9-factor feature attribution + plain-English narratives in `xai_decision_records`; IST-formatted PDF statement downloads (`pdf_report.py`) |
| **Admin SOC Console (Audit, Sessions, Users, Threats)** | **Production Implemented** | Role-isolated signed admin cookie/JWT auth, search, suspend/block/revoke controls, IST formatting |
| **Hybrid Cloud Gateway & Threat Simulation** | **Scoped Local Simulation** | Executes zone routing (`Tier 1 Private` vs `Tier 3 Public`) & adversarial scoring locally; records explicitly flagged `is_simulation=true` |
| **Federated Learning (`FederatedLearningService`)** | **Local 4-Node Prototype** | Runs `RBFSampler` + `SGDClassifier` FedAvg across 4 local stratified partitions (`30%/28%/22%/20%`); `differential_privacy_enabled=False` |
| **AI Image Security Classifier** | **Interface + Honest Gap** | Validates uploads and extracts Pillow dimensions + Shannon entropy; explicitly reports `Evaluation dataset unavailable` (no fake classifier) |
| **FIDO2 / WebAuthn Schema** | **Schema Scaffolding** | `webauthn_credentials` & `webauthn_challenges` tables + `webauthn` dependency present; primary MFA uses Neon Auth OTP + 6-digit Secure PIN |
