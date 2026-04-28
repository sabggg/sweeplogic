from datetime import datetime, timezone
from src.plugins import BasePlugin
class StaleTimePlugin(BasePlugin):
    name = "stale_time"
    def __init__(self, stale_days=90):
        self.stale_days = stale_days
    def analyze(self, items, scorer, **kwargs):
        now = datetime.now(timezone.utc)
        for item in items:
            last_activity = item.get("updated_at") or item.get("created_at")
            if not last_activity:
                continue
            try:
                last_dt = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
                inactive_days = (now - last_dt).days
            except (ValueError, TypeError):
                continue
            if inactive_days > self.stale_days:
                ratio = min(inactive_days / self.stale_days, 2.0)
                points = min(int(ratio * 20), 40)
                scorer.add_plugin_score(
                    item,
                    points=points,
                    reason=f"已 {inactive_days} 天无任何活动（阈值: {self.stale_days} 天）",
                    category="stale_time",
                )
