"""
Zero Trust Policy Engine for Adaptive Zero Trust AI Framework
Enforces continuous, fine-grained access policies following 'Never Trust, Always Verify'.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


class ZeroTrustPolicyEngine:
    """Evaluates and enforces dynamic Zero Trust policies and rules"""

    def __init__(self, db_connect_func):
        self.db_connect = db_connect_func

    async def get_active_policies(self, include_disabled: bool = False) -> List[Dict[str, Any]]:
        """Get configured policies with their associated rules"""
        async with self.db_connect() as conn:
            where_sql = "" if include_disabled else "WHERE enabled = TRUE"
            res = await conn.execute(
                f"""SELECT id, name, description, policy_type, priority, enabled, created_at,
                           min_trust_score, max_risk_score
                   FROM trust_policies 
                   {where_sql}
                   ORDER BY priority ASC, id ASC"""
            )
            policies = await res.fetchall()

            result = []
            for p in policies:
                p_id = int(p[0])
                # Fetch rules
                r_res = await conn.execute(
                    """SELECT id, rule_name, condition_type, condition_value, action, severity 
                       FROM policy_rules 
                       WHERE policy_id = %s""",
                    (p_id,)
                )
                rules = await r_res.fetchall()

                min_trust = None
                max_risk = None
                try:
                    if len(p) > 7 and p[7] is not None:
                        min_trust = float(p[7])
                except (TypeError, ValueError):
                    min_trust = None
                try:
                    if len(p) > 8 and p[8] is not None:
                        max_risk = float(p[8])
                except (TypeError, ValueError):
                    max_risk = None

                result.append({
                    "id": p_id,
                    "policy_id": p_id,
                    "name": str(p[1] or f"Policy #{p_id}"),
                    "description": str(p[2] or ""),
                    "policy_type": str(p[3] or "adaptive_mfa"),
                    "priority": int(p[4]) if p[4] is not None else 10,
                    "enabled": bool(p[5]) if p[5] is not None else True,
                    "created_at": str(p[6]) if p[6] is not None else None,
                    "min_trust_score": min_trust,
                    "max_risk_score": max_risk,
                    "rules": [
                        {
                            "rule_id": int(r[0]),
                            "rule_name": str(r[1] or "Rule"),
                            "condition_type": str(r[2] or "risk_score_threshold"),
                            "condition_value": str(r[3] or ""),
                            "action": str(r[4] or "ALLOW"),
                            "severity": str(r[5] or "low")
                        }
                        for r in (rules or [])
                    ]
                })

            return result

    async def evaluate_policy(
        self,
        user_id: str,
        policy_id: int,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Evaluate a specific policy against contextual security signals"""
        async with self.db_connect() as conn:
            res = await conn.execute(
                "SELECT id, rule_name, condition_type, condition_value, action, severity FROM policy_rules WHERE policy_id = %s",
                (policy_id,)
            )
            rules = await res.fetchall()

            triggered_rules = []
            risk_score = float(context.get("risk_score", 30.0))
            trust_score = float(context.get("trust_score", 70.0))
            behavior_score = float(context.get("behavior_score", 70.0))
            is_new_device = bool(context.get("is_new_device", False))

            for r in rules:
                rule_id, rule_name, cond_type, cond_val, action, severity = r

                triggered = False
                if cond_type == "risk_score_threshold":
                    thresh = float(cond_val)
                    if risk_score >= thresh:
                        triggered = True
                elif cond_type == "behavioral" and behavior_score < float(cond_val or 50.0):
                    triggered = True
                elif cond_type == "device_mismatch" and is_new_device:
                    triggered = True

                if triggered:
                    triggered_rules.append({
                        "rule_id": int(rule_id),
                        "rule_name": str(rule_name),
                        "condition_type": str(cond_type),
                        "action": str(action),
                        "severity": str(severity)
                    })

            # Determine decision
            if any(r["severity"] == "critical" for r in triggered_rules):
                decision = "RESTRICT"
            elif any(r["severity"] == "high" for r in triggered_rules):
                decision = "STEP_UP_MFA"
            elif any(r["severity"] == "medium" for r in triggered_rules):
                decision = "ALLOW_WITH_MONITORING"
            else:
                decision = "ALLOW"

            # Record evaluation
            await conn.execute(
                """INSERT INTO policy_evaluations 
                   (user_id, policy_id, trust_score, decision, evaluated_at, reason)
                   VALUES (%s, %s, %s, %s, NOW(), %s)""",
                (user_id, policy_id, trust_score, decision, f"Triggered {len(triggered_rules)} policy rules")
            )
            await conn.commit()

            return {
                "policy_id": policy_id,
                "decision": decision,
                "trust_score": trust_score,
                "risk_score": risk_score,
                "triggered_rules": triggered_rules,
                "evaluated_at": datetime.now(timezone.utc).isoformat()
            }
