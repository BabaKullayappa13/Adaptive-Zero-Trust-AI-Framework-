# Limitations & Future Enhancements

## 1. Documented Project Limitations

1. **Scoped Hybrid-Cloud & Threat Simulation Prototypes:** `HybridCloudService` zone routing and the Admin Threat Simulation engine execute within the local FastAPI PEP/PDP and mark records with `is_simulation=true` in `gateway_requests`. They do not orchestrate live AWS/Azure/GCP VPC routers or Kubernetes sidecars.
2. **Local 4-Partition Federated Learning Without Differential Privacy:** `FederatedLearningService` simulates 4 clients (`30%/28%/22%/20%` local CICIDS2017 slices) via `RBFSampler` + `SGDClassifier` `FedAvg` inside one host process with `differential_privacy_enabled=False`.
3. **Unconfigured Image Security Corpus:** `ImageClassifierService` handles multipart uploads and reports valid Pillow image dimensions and Shannon entropy, honestly displaying `Evaluation dataset unavailable` until a labeled cybersecurity image corpus is provisioned.
4. **Unsupervised Live Behavioral Modeling:** DOM mouse/keystroke events collected at runtime lack labeled impostor ground truth; unsupervised `IsolationForest` is used and labeled behavioral precision/recall are transparently omitted.
5. **Port-Shift Generalization & Extended-2026 Class Overlap:** Under Port-Bucket `GroupKFold` (`82.83% ± 13.13%`), withholding whole common service ports lowers transfer accuracy, and `WebAttack-AI-PromptInjection-2026` reaches `67.93%` F1 due to flow-statistical overlap with `DDoS-Adaptive-AI-2026`.
6. **External DNS & Managed Neon Auth Dependency:** Self-service email verification and Sign-In OTP require outbound connectivity to Neon Auth (`DoH` fallback in `neon_network.py` mitigates local DNS resolver issues).

---

## 2. Roadmap for Future Work

1. **Cross-Silo Federated Training with DP-SGD:** Replace in-process partitioning with gRPC/TLS federated workers employing Differential Privacy (`epsilon`-bounded gradient clipping/noise) and secure aggregation.
2. **Live Envoy `ext_authz` / Kubernetes Sidecar Enforcement:** Connect FastAPI PDP decisions directly to service-mesh sidecars with SPIFFE/mTLS workload identities.
3. **Curated Image Threat Dataset Integration:** Train and benchmark an audited visual threat model inside `ImageClassifierService` before exposing accuracy metrics.
4. **Full WebAuthn / FIDO2 Ceremony Wiring:** Wire the existing `webauthn_credentials` and `webauthn_challenges` database tables into frontend hardware passkey prompts alongside the 6-digit Secure PIN.
5. **L7 Sequence / Payload Embedding for Web & AI Attacks:** Combine flow-level features with application-layer request structure embeddings to boost prompt-injection separation above `67.93%` F1.
6. **Opt-In Consented User Behavioral Dataset Collection:** Establish an anonymized, multi-session labeled user cohort to quantify live FAR/FRR biometrics.
