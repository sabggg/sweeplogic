import time
import requests


class GitHubAPIError(Exception):
    def __init__(self, message, status_code=None, rate_limit_remaining=None):
        super().__init__(message)
        self.status_code = status_code
        self.rate_limit_remaining = rate_limit_remaining


class GitHubAdapter:
    BASE_URL = "https://api.github.com"

    def __init__(self, token=None):
        self.token = token
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "SweepLogic/0.1.0",
        })
        if token:
            self.session.headers["Authorization"] = f"token {token}"
        self.rate_limit_remaining = None
        self.rate_limit_reset = None

    def _request(self, method, endpoint, params=None, json_data=None):
        url = f"{self.BASE_URL}{endpoint}" if endpoint.startswith("/") else endpoint
        try:
            resp = self.session.request(method, url, params=params, json=json_data, timeout=30)
        except requests.exceptions.ConnectionError:
            raise GitHubAPIError("无法连接到 GitHub API，请检查网络连接")
        except requests.exceptions.Timeout:
            raise GitHubAPIError("GitHub API 请求超时")

        self.rate_limit_remaining = resp.headers.get("X-RateLimit-Remaining")
        self.rate_limit_reset = resp.headers.get("X-RateLimit-Reset")

        if resp.status_code == 401:
            raise GitHubAPIError("GitHub Token 无效或已过期", status_code=401)
        elif resp.status_code == 403:
            if self.rate_limit_remaining == "0":
                raise GitHubAPIError("GitHub API 速率限制已达上限", status_code=403, rate_limit_remaining=0)
            raise GitHubAPIError(f"GitHub API 访问被拒绝: {resp.text}", status_code=403)
        elif resp.status_code == 404:
            raise GitHubAPIError("仓库不存在或无权访问", status_code=404)
        elif resp.status_code >= 400:
            raise GitHubAPIError(f"GitHub API 错误 ({resp.status_code}): {resp.text}", status_code=resp.status_code)
        return resp

    def _paginate(self, endpoint, params=None, max_pages=50):
        if params is None:
            params = {}
        params.setdefault("per_page", 100)
        all_items = []
        page = 1
        while page <= max_pages:
            params["page"] = page
            resp = self._request("GET", endpoint, params=params)
            data = resp.json()
            if not data:
                break
            all_items.extend(data)
            if 'rel="next"' not in resp.headers.get("Link", ""):
                break
            page += 1
        return all_items

    def validate_token(self):
        if not self.token:
            return {"valid": False, "message": "未配置 GitHub Token", "rate_limit": 60}
        try:
            resp = self._request("GET", "/user")
            data = resp.json()
            return {
                "valid": True,
                "user": data.get("login", "unknown"),
                "rate_limit": int(resp.headers.get("X-RateLimit-Limit", 5000)),
                "rate_limit_remaining": int(resp.headers.get("X-RateLimit-Remaining", 0)),
            }
        except GitHubAPIError as e:
            return {"valid": False, "message": str(e), "rate_limit": 0}

    def get_repo_info(self, owner, repo):
        resp = self._request("GET", f"/repos/{owner}/{repo}")
        return resp.json()

    def get_open_issues(self, owner, repo, include_prs=False):
        params = {"state": "open", "sort": "updated", "direction": "asc"}
        items = self._paginate(f"/repos/{owner}/{repo}/issues", params=params)
        if not include_prs:
            items = [i for i in items if "pull_request" not in i]
        return items

    def get_open_pull_requests(self, owner, repo):
        params = {"state": "open", "sort": "updated", "direction": "asc"}
        return self._paginate(f"/repos/{owner}/{repo}/pulls", params=params)

    def get_closed_issues(self, owner, repo, limit=200):
        params = {"state": "closed", "sort": "updated", "direction": "desc", "per_page": min(limit, 100)}
        max_pages = max(1, limit // 100)
        items = self._paginate(f"/repos/{owner}/{repo}/issues", params=params, max_pages=max_pages)
        return [i for i in items if "pull_request" not in i][:limit]

    def get_pr_detail(self, owner, repo, pr_number):
        resp = self._request("GET", f"/repos/{owner}/{repo}/pulls/{pr_number}")
        return resp.json()

    def get_rate_limit(self):
        resp = self._request("GET", "/rate_limit")
        return resp.json()
