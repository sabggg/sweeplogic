from src.plugins import BasePlugin
from src.core.similarity import find_best_duplicate
class DuplicatePlugin(BasePlugin):
    name = "duplicate"
    def __init__(self, threshold=0.8):
        self.threshold = threshold
    def analyze(self, items, scorer, **kwargs):
        closed_items = kwargs.get("closed_items", [])
        candidates = []
        for ci in closed_items:
            title = ci.get("title", "")
            body = (ci.get("body", "") or "")[:500]
            text = f"{title} {body}".strip()
            if text:
                candidates.append({"number": ci.get("number"), "title": title, "text": text})
        open_candidates = []
        for item in items:
            title = item.get("title", "")
            body = (item.get("body", "") or "")[:500]
            text = f"{title} {body}".strip()
            if text:
                open_candidates.append({"number": item.get("number"), "title": title, "text": text})
        if not candidates and len(open_candidates) < 2:
            return
        for item in items:
            title = item.get("title", "")
            body = (item.get("body", "") or "")[:500]
            item_text = f"{title} {body}".strip()
            if not item_text:
                continue
            if candidates:
                dup = find_best_duplicate(item_text, candidates, self.threshold)
                if dup:
                    scorer.add_plugin_score(
                        item, points=30,
                        reason=f"与已关闭的 #{dup['number']} 高度相似（相似度 {dup['similarity']}）",
                        category="duplicate",
                    )
                    continue
            other = [c for c in open_candidates if c["number"] != item.get("number")]
            if other:
                dup = find_best_duplicate(item_text, other, self.threshold)
                if dup:
                    scorer.add_plugin_score(
                        item, points=21,
                        reason=f"与开放中的 #{dup['number']} 高度相似（相似度 {dup['similarity']}）",
                        category="duplicate",
                    )
