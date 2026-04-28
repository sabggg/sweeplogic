import os
import sys
import time
from datetime import datetime, timezone

# 将项目根目录加入路径
_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from src.core.scorer import Scorer
from src.plugins.stale_time import StaleTimePlugin
from src.plugins.duplicate import DuplicatePlugin
from src.plugins.conflict import ConflictPlugin
from src.plugins.quality import QualityPlugin


class Analyzer:
    def __init__(self, config=None):
        self.config = config or {}
        self.scorer = Scorer()
        self.plugins = [
            StaleTimePlugin(stale_days=self.config.get("staleDays", 90)),
            DuplicatePlugin(threshold=self.config.get("similarityThreshold", 0.8)),
            ConflictPlugin(),
            QualityPlugin(),
        ]

    def analyze(self, issues, pull_requests, closed_items=None):
        start_time = time.time()
        ignore_labels = set(self.config.get("ignoreLabels", []))
        ignore_numbers = set(self.config.get("ignoreNumbers", []))

        items_to_analyze = []
        if self.config.get("analyzeIssues", True):
            for issue in issues:
                if issue.get("pull_request"):
                    continue
                items_to_analyze.append(issue)

        if self.config.get("analyzePRs", True):
            for pr in pull_requests:
                pr["is_pr"] = True
                items_to_analyze.append(pr)

        filtered_items = []
        for item in items_to_analyze:
            number = item.get("number")
            labels = [l.get("name", "") if isinstance(l, dict) else l for l in item.get("labels", [])]
            if number in ignore_numbers:
                continue
            if any(l in ignore_labels for l in labels):
                continue
            filtered_items.append(item)

        for plugin in self.plugins:
            plugin.analyze(filtered_items, self.scorer, closed_items=closed_items or [])

        min_score = self.config.get("minScore", 0)
        elapsed = round(time.time() - start_time, 2)

        return {
            "repo": self.config.get("repo", "unknown"),
            "scannedAt": datetime.now(timezone.utc).isoformat(),
            "elapsedSeconds": elapsed,
            "summary": self.scorer.get_summary(),
            "items": self.scorer.get_results(min_score=min_score),
        }
