from typing import List, Dict


class AnalyticsSignalEngine:
    @staticmethod
    def generate_from_summary(summary: Dict) -> List[Dict]:
        signals = []

        marketing = summary.get("marketing", {})
        delta = summary.get("delta", {})

        generated = marketing.get("generated", 0)
        approval_rate = marketing.get("approval_rate_pct", 0)
        generated_change = delta.get("generated_change_pct", 0)

        # Growth spike
        if generated_change > 50:
            signals.append({
                "type": "content_growth_spike",
                "strength": round(min(generated_change / 100, 1.0), 2),
                "reason": f"Generated content porastao za {generated_change}%."
            })

        # Approval bottleneck
        if generated > 0 and approval_rate < 60:
            signals.append({
                "type": "approval_bottleneck",
                "strength": round((60 - approval_rate) / 60, 2),
                "reason": f"Approval rate je nizak ({approval_rate}%)."
            })

        # AI suggestion underuse
        if marketing.get("generated_from_suggestion", 0) == 0 and generated > 3:
            signals.append({
                "type": "ai_suggestions_unused",
                "strength": 0.7,
                "reason": "AI suggestion sustav se ne koristi."
            })

        return signals
