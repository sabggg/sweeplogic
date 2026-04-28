from src.plugins import BasePlugin
class ConflictPlugin(BasePlugin):
    name = "conflict"
    def analyze(self, items, scorer, **kwargs):
        for item in items:
            if not item.get("is_pr") and not item.get("pull_request"):
                continue
            mergeable = item.get("mergeable")
            mergeable_state = item.get("mergeable_state", "")
            if mergeable is False or mergeable_state in ("dirty", "CONFLICTING"):
                scorer.add_plugin_score(
                    item, points=20,
                    reason=f"存在未解决的代码冲突",
                    category="conflict",
                )
            if item.get("draft", False):
                scorer.add_plugin_score(
                    item, points=5,
                    reason="PR 仍处于 Draft 草稿状态",
                    category="draft",
                )
