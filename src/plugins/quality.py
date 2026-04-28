from src.plugins import BasePlugin
class QualityPlugin(BasePlugin):
    name = "quality"
    def analyze(self, items, scorer, **kwargs):
        for item in items:
            if item.get("is_pr") or item.get("pull_request"):
                continue
            body = (item.get("body", "") or "").strip()
            title = (item.get("title", "") or "").strip()
            score = 0
            reasons = []
            if len(body) == 0:
                score += 7
                reasons.append("Issue 没有任何描述内容")
            elif len(body) < 30:
                score += 5
                reasons.append(f"Issue 描述仅有 {len(body)} 个字符")
            if len(title) < 10:
                score += 3
                reasons.append(f"标题仅有 {len(title)} 个字符")
            score = min(score, 10)
            if score > 0 and reasons:
                scorer.add_plugin_score(
                    item, points=score,
                    reason="; ".join(reasons),
                    category="quality",
                )
