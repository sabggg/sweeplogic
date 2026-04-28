import os
import sys

# 确保项目根目录在 Python 路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import json
import uuid
import threading
from datetime import datetime, timezone

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, jsonify, session
)

from config import Config
from src.adapters.github_adapter import GitHubAdapter, GitHubAPIError
from src.core.analyzer import Analyzer
from src.reporters.json_reporter import JSONReporter
from src.reporters.markdown_reporter import MarkdownReporter

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# ====== 扫描上限配置 ======
MAX_ISSUES = 200      # 最多获取200个Issues
MAX_PRS = 100         # 最多获取100个PRs
MAX_PR_DETAILS = 50   # 最多获取50个PR的详情
SCAN_TIMEOUT = 300    # 扫描总超时 5 分钟
# ==========================


def _ensure_data_dir():
    os.makedirs(Config.DATA_DIR, exist_ok=True)


def _load_scans():
    _ensure_data_dir()
    if os.path.exists(Config.SCANS_FILE):
        try:
            with open(Config.SCANS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    return []


def _save_scans(scans):
    _ensure_data_dir()
    with open(Config.SCANS_FILE, "w", encoding="utf-8") as f:
        json.dump(scans, f, ensure_ascii=False, indent=2)


def _get_scan_by_id(scan_id):
    scans = _load_scans()
    for scan in scans:
        if scan.get("id") == scan_id:
            return scan
    return None


scan_tasks = {}


def _run_scan_task(scan_id, params, token):
    task = scan_tasks[scan_id]
    try:
        task["steps"]["connect"] = "active"
        task["message"] = "正在连接 GitHub API..."
        task["progress"] = 10

        github = GitHubAdapter(token=token)
        owner, repo = params["repo"].split("/")
        repo_info = github.get_repo_info(owner, repo)
        task["steps"]["connect"] = "done"
        task["progress"] = 20

        # ====== 获取 Issues（带上限）======
        task["steps"]["issues"] = "active"
        task["message"] = "正在获取 Issues..."
        issues = []
        if params.get("analyze_issues", True):
            issues = github.get_open_issues(owner, repo, include_prs=False)
            if len(issues) > MAX_ISSUES:
                task["message"] = f"Issues 过多({len(issues)}个)，只分析前 {MAX_ISSUES} 个"
                issues = issues[:MAX_ISSUES]
        task["steps"]["issues"] = "done"
        task["progress"] = 40
        task["message"] = f"获取到 {len(issues)} 个 Issues"

        # ====== 获取 PRs（带上限）======
        task["steps"]["prs"] = "active"
        task["message"] = "正在获取 Pull Requests..."
        prs = []
        if params.get("analyze_prs", True):
            prs = github.get_open_pull_requests(owner, repo)
            total_prs = len(prs)
            if total_prs > MAX_PRS:
                task["message"] = f"PRs 过多({total_prs}个)，只分析前 {MAX_PRS} 个"
                prs = prs[:MAX_PRS]

            # 只获取前 MAX_PR_DETAILS 个PR的详情
            detail_count = min(len(prs), MAX_PR_DETAILS)
            for i, pr in enumerate(prs[:detail_count]):
                try:
                    task["message"] = f"正在获取 PR 详情 ({i+1}/{detail_count})..."
                    detail = github.get_pr_detail(owner, repo, pr["number"])
                    pr["mergeable"] = detail.get("mergeable")
                    pr["mergeable_state"] = detail.get("mergeable_state", "")
                    pr["draft"] = detail.get("draft", False)
                except GitHubAPIError:
                    pass
        task["steps"]["prs"] = "done"
        task["progress"] = 60
        task["message"] = f"获取到 {len(prs)} 个 PRs"

        # ====== 获取已关闭项（带上限）======
        closed_items = []
        try:
            closed_items = github.get_closed_issues(owner, repo, limit=200)
        except GitHubAPIError:
            pass

        # ====== 运行分析 ======
        task["steps"]["analyze"] = "active"
        task["message"] = "正在运行分析引擎..."
        task["progress"] = 75

        analyzer = Analyzer(config={
            "repo": params["repo"],
            "staleDays": params.get("stale_days", Config.DEFAULT_STALE_DAYS),
            "similarityThreshold": params.get("similarity_threshold", Config.DEFAULT_SIMILARITY_THRESHOLD),
            "minScore": params.get("min_score", 0),
            "ignoreLabels": params.get("ignore_labels", Config.DEFAULT_IGNORE_LABELS),
            "ignoreNumbers": params.get("ignore_numbers", []),
            "analyzeIssues": params.get("analyze_issues", True),
            "analyzePRs": params.get("analyze_prs", True),
        })
        result = analyzer.analyze(issues, prs, closed_items=closed_items)
        task["steps"]["analyze"] = "done"
        task["progress"] = 90

        # ====== 生成报告 ======
        task["steps"]["report"] = "active"
        task["message"] = "正在生成报告..."
        result["repoInfo"] = {
            "fullName": repo_info.get("full_name", params["repo"]),
            "description": repo_info.get("description", ""),
            "stars": repo_info.get("stargazers_count", 0),
            "openIssues": repo_info.get("open_issues_count", 0),
        }
        result["id"] = scan_id

        # ====== 补上历史页面需要的字段 ======
        result["repo"] = params["repo"]
        result["status"] = "completed"
        result["issues_count"] = len(issues)
        result["prs_count"] = len(prs)
        result["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # ====================================

        scans = _load_scans()
        scans.insert(0, result)
        scans = scans[:50]
        _save_scans(scans)

        task["steps"]["report"] = "done"
        task["progress"] = 100
        task["message"] = "扫描完成！"
        task["status"] = "completed"
        task["result"] = result

    except GitHubAPIError as e:
        task["status"] = "error"
        task["error"] = str(e)
        task["message"] = f"GitHub API 错误: {e}"
        for key, val in task["steps"].items():
            if val == "active":
                task["steps"][key] = "error"
                break

        # ====== 保存失败记录 ======
        scans = _load_scans()
        scans.insert(0, {
            "id": scan_id,
            "repo": params["repo"],
            "status": "failed",
            "error": str(e),
            "issues_count": 0,
            "prs_count": 0,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        scans = scans[:50]
        _save_scans(scans)
        # ==========================

    except Exception as e:
        task["status"] = "error"
        task["error"] = str(e)
        task["message"] = f"扫描失败: {e}"
        for key, val in task["steps"].items():
            if val == "active":
                task["steps"][key] = "error"
                break

        # ====== 保存失败记录 ======
        scans = _load_scans()
        scans.insert(0, {
            "id": scan_id,
            "repo": params["repo"],
            "status": "failed",
            "error": str(e),
            "issues_count": 0,
            "prs_count": 0,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        scans = scans[:50]
        _save_scans(scans)
        # ==========================


@app.route("/")
def index():
    return render_template("index.html", config=Config)


@app.route("/scan", methods=["POST"])
def start_scan():
    repo = request.form.get("repo", "").strip()
    if not repo or "/" not in repo or len(repo.split("/")) != 2:
        flash("请输入正确的仓库地址，格式: owner/repo", "error")
        return redirect(url_for("index"))

    params = {
        "repo": repo,
        "stale_days": int(request.form.get("stale_days", Config.DEFAULT_STALE_DAYS)),
        "similarity_threshold": float(request.form.get("similarity_threshold", Config.DEFAULT_SIMILARITY_THRESHOLD)),
        "min_score": int(request.form.get("min_score", Config.DEFAULT_MIN_SCORE)),
        "analyze_issues": "analyze_issues" in request.form,
        "analyze_prs": "analyze_prs" in request.form,
        "ignore_labels": [l.strip() for l in request.form.get("ignore_labels", "").split(",") if l.strip()],
    }

    scan_id = str(uuid.uuid4())[:8]
    scan_tasks[scan_id] = {
        "status": "running",
        "progress": 0,
        "message": "初始化中...",
        "steps": {
            "connect": "pending",
            "issues": "pending",
            "prs": "pending",
            "analyze": "pending",
            "report": "pending",
        },
        "error": None,
        "result": None,
    }

    token = session.get("github_token", "") or Config.GITHUB_TOKEN
    thread = threading.Thread(target=_run_scan_task, args=(scan_id, params, token))
    thread.daemon = True
    thread.start()

    return render_template("scanning.html", repo=repo, scan_id=scan_id)


@app.route("/api/scan/<scan_id>/status")
def scan_status(scan_id):
    task = scan_tasks.get(scan_id)
    if not task:
        return jsonify({"status": "not_found", "error": "扫描任务不存在"}), 404
    return jsonify({
        "status": task["status"],
        "progress": task["progress"],
        "message": task["message"],
        "steps": task["steps"],
        "error": task.get("error"),
    })


@app.route("/report/<scan_id>")
def report(scan_id):
    task = scan_tasks.get(scan_id)
    if task and task.get("result"):
        result = task["result"]
    else:
        result = _get_scan_by_id(scan_id)
    if not result:
        flash("报告不存在或已过期", "error")
        return redirect(url_for("index"))
    result_json = json.dumps(result, ensure_ascii=False)
    return render_template("report.html", result=result, result_json=result_json, scan_id=scan_id)


@app.route("/api/scan/<scan_id>/export/markdown")
def export_markdown(scan_id):
    result = _get_scan_by_id(scan_id)
    if not result:
        task = scan_tasks.get(scan_id)
        if task and task.get("result"):
            result = task["result"]
    if not result:
        return "报告不存在", 404
    md = MarkdownReporter.generate(result)
    return md, 200, {"Content-Type": "text/markdown; charset=utf-8"}


@app.route("/history")
def history():
    scans = _load_scans()
    return render_template("history.html", scans=scans)


@app.route("/history/<scan_id>/delete", methods=["POST"])
def delete_scan(scan_id):
    scans = _load_scans()
    scans = [s for s in scans if s.get("id") != scan_id]
    _save_scans(scans)
    flash("扫描记录已删除", "success")
    return redirect(url_for("history"))


@app.route("/settings")
def settings():
    token = session.get("github_token", "") or Config.GITHUB_TOKEN
    token_info = None
    current_token_masked = ""
    if token:
        current_token_masked = token[:4] + "..." + token[-4:] if len(token) > 8 else "***"
        github = GitHubAdapter(token=token)
        token_info = github.validate_token()
    return render_template("settings.html", config=Config, token_info=token_info, current_token_masked=current_token_masked)


@app.route("/settings/save", methods=["POST"])
def save_settings():
    token = request.form.get("github_token", "").strip()
    if token and "..." not in token:
        session["github_token"] = token
        Config.GITHUB_TOKEN = token
        flash("GitHub Token 已保存", "success")
    elif not token:
        session.pop("github_token", None)
        Config.GITHUB_TOKEN = ""
        flash("GitHub Token 已清除", "info")
    return redirect(url_for("settings"))


@app.errorhandler(404)
def not_found(e):
    flash("页面不存在", "error")
    return redirect(url_for("index"))


@app.errorhandler(500)
def server_error(e):
    flash(f"服务器错误: {e}", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    _ensure_data_dir()
    print("\n" + "=" * 50)
    print("  🧹 SweepLogic v0.1.0")
    print("  Sweep the noise. Keep the signal.")
    print("=" * 50)
    print(f"\n  🌐 http://localhost:{Config.PORT}")
    print(f"  📊 GitHub Token: {'已配置' if Config.GITHUB_TOKEN else '未配置 (限制 60 次/小时)'}")
    print(f"  📁 数据目录: {Config.DATA_DIR}")
    print("\n" + "=" * 50 + "\n")
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
