class ScorerResult:
    def __init__(self, item_number, item_type, item_title, item_url):
        self.number = item_number
        self.type = item_type
        self.title = item_title
        self.url = item_url
        self.score = 0
        self.reasons = []
        self.details = {}
        self.recommendation = "KEEP"

    def add_score(self, points, reason, category="general"):
        self.score += points
        self.reasons.append(reason)
        self.details[category] = {"points": points, "reason": reason}
        if self.score >= 60:
            self.recommendation = "CLOSE"
        else:
            self.recommendation = "KEEP"

    def to_dict(self):
        return {
            "number": self.number,
            "type": self.type,
            "title": self.title,
            "url": self.url,
            "score": min(self.score, 100),
            "recommendation": self.recommendation,
            "reasons": self.reasons,
            "details": self.details,
        }


class Scorer:
    def __init__(self):
        self.results = {}

    def get_or_create(self, item):
        number = item["number"]
        if number not in self.results:
            item_type = "pr" if item.get("pull_request") or item.get("is_pr") else "issue"
            self.results[number] = ScorerResult(
                item_number=number,
                item_type=item_type,
                item_title=item.get("title", ""),
                item_url=item.get("html_url", ""),
            )
        return self.results[number]

    def add_plugin_score(self, item, points, reason, category="general"):
        result = self.get_or_create(item)
        result.add_score(points, reason, category)

    def get_results(self, min_score=0, sort_by_score=True):
        results = [r.to_dict() for r in self.results.values() if r.score >= min_score]
        if sort_by_score:
            results.sort(key=lambda x: x["score"], reverse=True)
        return results

    def get_summary(self, min_score=60):
        all_results = list(self.results.values())
        suggested_close = [r for r in all_results if r.score >= min_score]
        total_issues = sum(1 for r in all_results if r.type == "issue")
        total_prs = sum(1 for r in all_results if r.type == "pr")
        return {
            "totalIssues": total_issues,
            "totalPRs": total_prs,
            "totalScanned": len(all_results),
            "suggestedToClose": len(suggested_close),
            "breakdown": {
                "staleByTime": sum(1 for r in suggested_close if "stale_time" in r.details),
                "duplicate": sum(1 for r in suggested_close if "duplicate" in r.details),
                "conflictingPR": sum(1 for r in suggested_close if "conflict" in r.details),
                "lowQuality": sum(1 for r in suggested_close if "quality" in r.details),
            },
        }
