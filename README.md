# 🧹 SweepLogic

> Sweep the noise. Keep the signal.

GitHub 仓库健康度扫描工具 — 自动检测过期 Issues、重复问题、僵尸 PR，帮你保持仓库整洁。

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Flask](https://img.shields.io/badge/Flask-2.3+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## ✨ 功能

- 🔍 扫描 GitHub 仓库的 Issues 和 Pull Requests
- 🕸️ 检测过期（Stale）Issues / PRs
- 🔁 检测重复 / 相似的 Issues
- 💀 识别可关闭的僵尸条目
- 📊 生成可视化分析报告
- 📝 支持 Markdown 导出
- 📜 扫描历史记录管理

## 🚀 快速开始

### 本地运行

    # 克隆项目
    git clone https://github.com/你的用户名/sweeplogic.git
    cd sweeplogic

    # 创建虚拟环境
    python3 -m venv venv
    source venv/bin/activate

    # 安装依赖
    pip install -r requirements.txt

    # 启动
    python3 app.py

浏览器打开 http://localhost:8089

### 配置 GitHub Token（推荐）

不配置 Token 限速 60 次/小时，配置后 5000 次/小时。

    export GITHUB_TOKEN="ghp_xxxxxxxxxxxxxxxxxxxx"
    python3 app.py

或在页面「设置」中填入 Token。

## 🏗️ 项目结构
sweeplogic/
├── app.py                     # Flask 主应用
├── config.py                  # 配置文件
├── requirements.txt           # Python 依赖
├── templates/                 # HTML 模板
│   ├── base.html
│   ├── index.html
│   ├── scanning.html
│   ├── report.html
│   ├── history.html
│   └── settings.html
├── static/                    # 静态资源
├── src/
│   ├── adapters/
│   │   └── github_adapter.py  # GitHub API 适配器
│   ├── core/
│   │   └── analyzer.py        # 分析引擎
│   └── reporters/
│       ├── json_reporter.py   # JSON 报告
│       └── markdown_reporter.py # Markdown 报告
└── data/                      # 运行时数据（git忽略）


## ⚙️ 配置项

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| GITHUB_TOKEN | 空 | GitHub Personal Access Token |
| SECRET_KEY | 内置默认值 | Flask Session 密钥 |
| HOST | 0.0.0.0 | 监听地址 |
| PORT | 8090 | 监听端口 |
| DEBUG | false | 调试模式 |

## 📄 License

MIT License
