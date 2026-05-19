# 💰 AgentCost

**Lightweight AI Coding Agent Session Analysis & Cost Tracking Engine**
**轻量级AI编码代理会话分析与成本追踪引擎**

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

---

<a href="https://github.com/gitstq/agentcost/releases/latest"><img src="https://img.shields.io/badge/Release-v1.0.0-blue" alt="Release"></a>
<a href="https://github.com/gitstq/agentcost/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-green" alt="License"></a>
<img src="https://img.shields.io/badge/Python-3.8+-blue" alt="Python">
<img src="https://img.shields.io/badge/Dependencies-Zero-success" alt="Zero Dependencies">
<img src="https://img.shields.io/badge/Agents-6-orange" alt="6 Agents">
<img src="https://img.shields.io/badge/Models-24-purple" alt="24 Models">

---

## English

### 🎉 About

**AgentCost** is a zero-dependency CLI engine that automatically discovers, parses, and analyzes your AI coding agent session data. It provides comprehensive cost tracking, budget alerts, usage forecasting, and multi-format report generation — all without requiring any external packages.

**Why AgentCost?** As AI coding agents (Claude Code, Cursor, Copilot, etc.) become essential developer tools, tracking token usage and costs across multiple agents has become a critical need. AgentCost solves this by providing a unified, lightweight solution.

**✨ Key Differentiators:**
- 🔒 **Zero Dependencies** — Pure Python 3.8+ standard library, no pip install needed
- 🤖 **6 Agent Support** — Claude Code, Cursor, Copilot, Aider, Windsurf, Continue
- 💰 **24 Model Pricing** — Claude, GPT, Gemini, DeepSeek, o1/o3, Codex
- 📊 **Cost Forecasting** — Linear regression-based 7-day cost prediction
- 🚨 **Budget Alerts** — Daily/monthly budget with warning/critical/exceeded levels
- 📝 **Multi-Format Reports** — Markdown, JSON, CSV export
- 🎯 **Session Quality Scoring** — Multi-dimensional session quality assessment

### ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Auto Discovery** | Automatically finds session data from 6 AI coding agents |
| 📊 **Cost Analytics** | Token usage, cost breakdown by agent/model/project |
| 🔮 **Cost Forecasting** | Linear regression with R² confidence scoring |
| 🚨 **Budget Alerts** | Configurable daily/monthly budgets with 3-tier alerts |
| 📝 **Report Export** | Markdown, JSON, CSV formats with visual charts |
| 🎯 **Quality Scoring** | Efficiency, cost, interactivity, depth, token utilization |
| ⏰ **Hourly Analysis** | Usage distribution by hour of day |
| 📈 **Trend Analysis** | Daily/weekly cost trends with visual bar charts |
| 🔎 **Session Search** | Full-text search across session content |
| 💾 **SQLite Storage** | Local database with FTS5 full-text search |

### 🚀 Quick Start

```bash
# Clone the repository
git clone https://github.com/gitstq/agentcost.git
cd agentcost

# Run directly (no installation needed)
python -m agentcost.cli scan

# Or install as a CLI tool
pip install .
agentcost scan
```

### 📖 Usage Guide

```bash
# Scan and index all agent sessions
agentcost scan

# Scan only specific agent
agentcost scan --agent claude-code

# Show cost statistics (default: last 30 days)
agentcost stats
agentcost stats --days 7

# Generate Markdown report
agentcost report

# Export JSON report to file
agentcost report --format json -o report.json

# Export CSV report
agentcost report --format csv -o cost_report.csv

# Forecast next 7 days cost
agentcost forecast

# Set budget alerts
agentcost budget set claude-code --daily 5.0 --monthly 50.0
agentcost budget set cursor --daily 10.0

# Check budget alerts
agentcost budget check
agentcost budget check --agent claude-code

# List all configured budgets
agentcost budget list

# Show supported model pricing
agentcost pricing

# List supported agents
agentcost agents
```

### 💡 Design Philosophy

- **Zero Dependency**: Built entirely with Python standard library — no pip install required
- **Privacy First**: All data stays local, no cloud services or telemetry
- **Extensible**: Easy to add new agent parsers and model pricing
- **Fast**: SQLite with WAL mode for concurrent read performance

### 📦 Installation

```bash
# Method 1: Direct run (recommended for quick start)
git clone https://github.com/gitstq/agentcost.git
cd agentcost
PYTHONPATH=src python -m agentcost.cli --help

# Method 2: pip install
pip install .

# Method 3: pip install from GitHub
pip install git+https://github.com/gitstq/agentcost.git
```

### 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feat/amazing-feature`)
5. Open a Pull Request

### 📄 License

[MIT License](LICENSE) © 2026 gitstq

---

## 简体中文

### 🎉 项目介绍

**AgentCost** 是一款零依赖的命令行工具，能够自动发现、解析和分析你的AI编码代理会话数据。它提供全面的成本追踪、预算告警、使用量预测和多格式报告生成——所有功能均无需安装任何外部包。

**为什么需要AgentCost？** 随着AI编码代理（Claude Code、Cursor、Copilot等）成为开发者必备工具，跨多个代理追踪Token用量和成本已成为关键需求。AgentCost通过提供统一、轻量级的解决方案来解决这一问题。

**✨ 差异化亮点：**
- 🔒 **零依赖** — 纯Python 3.8+标准库，无需pip安装
- 🤖 **6大代理支持** — Claude Code、Cursor、Copilot、Aider、Windsurf、Continue
- 💰 **24款模型定价** — Claude、GPT、Gemini、DeepSeek、o1/o3、Codex
- 📊 **成本预测** — 基于线性回归的7天成本预测
- 🚨 **预算告警** — 支持日/月预算，三级告警（警告/严重/超限）
- 📝 **多格式报告** — Markdown、JSON、CSV导出
- 🎯 **会话质量评分** — 多维度会话质量评估

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔍 **自动发现** | 自动从6种AI编码代理中发现会话数据 |
| 📊 **成本分析** | Token用量、按代理/模型/项目的成本分解 |
| 🔮 **成本预测** | 基于线性回归，含R²置信度评分 |
| 🚨 **预算告警** | 可配置日/月预算，三级告警机制 |
| 📝 **报告导出** | Markdown、JSON、CSV格式，含可视化图表 |
| 🎯 **质量评分** | 效率、成本、交互性、深度、Token利用率 |
| ⏰ **时段分析** | 按小时的使用分布 |
| 📈 **趋势分析** | 日/周成本趋势，含可视化柱状图 |
| 🔎 **会话搜索** | 跨会话内容全文搜索 |
| 💾 **SQLite存储** | 本地数据库，支持FTS5全文搜索 |

### 🚀 快速开始

```bash
# 克隆仓库
git clone https://github.com/gitstq/agentcost.git
cd agentcost

# 直接运行（无需安装）
python -m agentcost.cli scan

# 或安装为命令行工具
pip install .
agentcost scan
```

### 📖 使用指南

```bash
# 扫描并索引所有代理会话
agentcost scan

# 仅扫描指定代理
agentcost scan --agent claude-code

# 查看成本统计（默认：最近30天）
agentcost stats
agentcost stats --days 7

# 生成Markdown报告
agentcost report

# 导出JSON报告到文件
agentcost report --format json -o report.json

# 导出CSV报告
agentcost report --format csv -o cost_report.csv

# 预测未来7天成本
agentcost forecast

# 设置预算告警
agentcost budget set claude-code --daily 5.0 --monthly 50.0
agentcost budget set cursor --daily 10.0

# 检查预算告警
agentcost budget check
agentcost budget check --agent claude-code

# 列出所有已配置预算
agentcost budget list

# 查看支持的模型定价
agentcost pricing

# 列出支持的代理
agentcost agents
```

### 💡 设计思路

- **零依赖**：完全使用Python标准库构建，无需pip安装
- **隐私优先**：所有数据本地存储，无云服务或遥测
- **可扩展**：轻松添加新的代理解析器和模型定价
- **高性能**：SQLite WAL模式，支持并发读取

### 📦 安装方式

```bash
# 方式一：直接运行（推荐快速体验）
git clone https://github.com/gitstq/agentcost.git
cd agentcost
PYTHONPATH=src python -m agentcost.cli --help

# 方式二：pip安装
pip install .

# 方式三：从GitHub直接安装
pip install git+https://github.com/gitstq/agentcost.git
```

### 🤝 贡献指南

1. Fork本仓库
2. 创建功能分支（`git checkout -b feat/amazing-feature`）
3. 提交更改（`git commit -m 'feat: add amazing feature'`）
4. 推送分支（`git push origin feat/amazing-feature`）
5. 发起Pull Request

### 📄 开源协议

[MIT License](LICENSE) © 2026 gitstq

---

## 繁體中文

### 🎉 專案介紹

**AgentCost** 是一款零依賴的命令列工具，能夠自動發現、解析和分析你的AI編碼代理會話資料。它提供全面的成本追蹤、預算警報、使用量預測和多格式報告生成——所有功能均無需安裝任何外部套件。

**為什麼需要AgentCost？** 隨著AI編碼代理（Claude Code、Cursor、Copilot等）成為開發者必備工具，跨多個代理追蹤Token用量和成本已成為關鍵需求。AgentCost透過提供統一、輕量級的解決方案來解決這個問題。

**✨ 差異化亮點：**
- 🔒 **零依賴** — 純Python 3.8+標準函式庫，無需pip安裝
- 🤖 **6大代理支援** — Claude Code、Cursor、Copilot、Aider、Windsurf、Continue
- 💰 **24款模型定價** — Claude、GPT、Gemini、DeepSeek、o1/o3、Codex
- 📊 **成本預測** — 基於線性回歸的7天成本預測
- 🚨 **預算警報** — 支援日/月預算，三級警報（警告/嚴重/超限）
- 📝 **多格式報告** — Markdown、JSON、CSV匯出
- 🎯 **會話品質評分** — 多維度會話品質評估

### ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🔍 **自動發現** | 自動從6種AI編碼代理中發現會話資料 |
| 📊 **成本分析** | Token用量、按代理/模型/專案的成本分解 |
| 🔮 **成本預測** | 基於線性回歸，含R²置信度評分 |
| 🚨 **預算警報** | 可配置日/月預算，三級警報機制 |
| 📝 **報告匯出** | Markdown、JSON、CSV格式，含視覺化圖表 |
| 🎯 **品質評分** | 效率、成本、互動性、深度、Token利用率 |
| ⏰ **時段分析** | 按小時的使用分佈 |
| 📈 **趨勢分析** | 日/週成本趨勢，含視覺化柱狀圖 |
| 🔎 **會話搜尋** | 跨會話內容全文搜尋 |
| 💾 **SQLite儲存** | 本地資料庫，支援FTS5全文搜尋 |

### 🚀 快速開始

```bash
# 克隆倉庫
git clone https://github.com/gitstq/agentcost.git
cd agentcost

# 直接執行（無需安裝）
python -m agentcost.cli scan

# 或安裝為命令列工具
pip install .
agentcost scan
```

### 📖 使用指南

```bash
# 掃描並索引所有代理會話
agentcost scan

# 僅掃描指定代理
agentcost scan --agent claude-code

# 查看成本統計（預設：最近30天）
agentcost stats
agentcost stats --days 7

# 生成Markdown報告
agentcost report

# 匯出JSON報告到檔案
agentcost report --format json -o report.json

# 匯出CSV報告
agentcost report --format csv -o cost_report.csv

# 預測未來7天成本
agentcost forecast

# 設定預算警報
agentcost budget set claude-code --daily 5.0 --monthly 50.0
agentcost budget set cursor --daily 10.0

# 檢查預算警報
agentcost budget check
agentcost budget check --agent claude-code

# 列出所有已設定預算
agentcost budget list

# 查看支援的模型定價
agentcost pricing

# 列出支援的代理
agentcost agents
```

### 💡 設計理念

- **零依賴**：完全使用Python標準函式庫建構，無需pip安裝
- **隱私優先**：所有資料本地儲存，無雲端服務或遙測
- **可擴展**：輕鬆新增新的代理解析器和模型定價
- **高效能**：SQLite WAL模式，支援並行讀取

### 📦 安裝方式

```bash
# 方式一：直接執行（推薦快速體驗）
git clone https://github.com/gitstq/agentcost.git
cd agentcost
PYTHONPATH=src python -m agentcost.cli --help

# 方式二：pip安裝
pip install .

# 方式三：從GitHub直接安裝
pip install git+https://github.com/gitstq/agentcost.git
```

### 🤝 貢獻指南

1. Fork本倉庫
2. 建立功能分支（`git checkout -b feat/amazing-feature`）
3. 提交變更（`git commit -m 'feat: add amazing feature'`）
4. 推送分支（`git push origin feat/amazing-feature`）
5. 發起Pull Request

### 📄 開源協議

[MIT License](LICENSE) © 2026 gitstq
