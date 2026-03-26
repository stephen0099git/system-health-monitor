# 🖥️ System Health Monitor

A lightweight Python tool for IT support professionals to quickly assess system health. Checks CPU, memory, disk, and network status, flags issues by severity, and generates reports in terminal, JSON, and HTML formats.

![Terminal Output](screenshots/terminal-output.png)

---

## 🔍 Overview

System Health Monitor is a command-line diagnostic tool that gathers key system metrics and presents them in a clear, actionable format. It's designed for the kind of quick health checks IT support techs run daily — whether you're triaging a slow workstation, auditing a server, or documenting system state before and after changes.

The tool uses a **traffic-light status system** for every metric:

| Status | Meaning | Threshold |
|---|---|---|
| ✅ OK | Healthy | Below 70% utilization |
| ⚠️ WARNING | Needs attention | 70–89% utilization |
| 🔴 CRITICAL | Immediate action required | 90%+ utilization |

---

## ✨ Features

- **CPU Monitoring** — usage percentage, core count, per-core usage, and load averages
- **Memory Analysis** — RAM and swap usage with percentage breakdown
- **Disk Usage** — all mounted partitions with free space and status flags
- **Network Info** — interface status, IP addresses, link speed, and traffic stats
- **Top Processes** — top 5 CPU-consuming processes for quick troubleshooting
- **Multi-Format Reports** — terminal output, JSON (for automation), and styled HTML (for documentation)
- **Graceful Fallbacks** — works without `psutil` using `/proc` filesystem and stdlib (Linux), with reduced metrics
- **Zero Config** — runs immediately with sensible defaults

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- `psutil` (recommended, for full metrics)

### Installation

```bash
# Clone the repository
git clone https://github.com/stephen0099git/system-health-monitor.git
cd system-health-monitor

# Install dependencies
pip install -r requirements.txt
```

### Usage

```bash
# Basic terminal report
python monitor.py

# Save JSON report
python monitor.py --json

# Save styled HTML report
python monitor.py --html

# Save both to a custom directory
python monitor.py --json --html -o ./my-reports

# Quiet mode (save files only, no terminal output)
python monitor.py --json --html --quiet
```

### Example Terminal Output

```
============================================================
  SYSTEM HEALTH REPORT  ✅ OK
============================================================
  Generated: 2026-03-26T10:32:09
  Host:      WORKSTATION-PC
  OS:        Windows 10.0.22631
  Uptime:    3d 7h 42m
  IP:        192.168.1.105
------------------------------------------------------------

  CPU  ✅ OK
    Cores: 6 physical / 12 logical
    Usage: 23.5%
    [███████░░░░░░░░░░░░░░░░░░░░░░░]
    Load Avg: 1.2 / 1.5 / 1.3

  MEMORY  ⚠️ WARNING
    Total:     16.0 GB
    Used:      12.8 GB (80.0%)
    Available: 3.2 GB
    [████████████████████████░░░░░░]

  DISKS
    C:\  ✅ OK
      187.3/237.9 GB (78.7%) — 50.6 GB free
      [███████████████████████░░░░░░░]

  TOP PROCESSES (by CPU)
    PID      NAME                      CPU%     MEM%
    4812     chrome.exe                15.2     8.3
    1204     Teams.exe                 8.7      4.1
    ...
============================================================
```

---

## 📁 Project Structure

```
system-health-monitor/
├── monitor.py           # Main script — all monitoring and reporting logic
├── requirements.txt     # Python dependencies
├── reports/             # Generated reports (gitignored)
├── logs/                # Log files (gitignored)
├── screenshots/         # Screenshots for README
├── .gitignore
├── LICENSE
└── README.md
```

---

## 📊 Report Formats

| Format | Use Case | Command |
|---|---|---|
| **Terminal** | Quick visual check during troubleshooting | `python monitor.py` |
| **JSON** | Feed into monitoring dashboards, log aggregators, or automation scripts | `--json` |
| **HTML** | Attach to tickets, email to managers, or archive for audits | `--html` |

Reports are saved to the `reports/` directory by default, with filenames like `health_HOSTNAME_20260326_103200.json`.

---

## 💡 What This Demonstrates

| Skill Area | How It's Demonstrated |
|---|---|
| **System Administration** | Reading CPU, memory, disk, and network metrics programmatically |
| **Proactive Monitoring** | Traffic-light severity thresholds for quick triage |
| **Scripting & Automation** | CLI tool with arguments, multiple output formats, and scheduled-run capability |
| **Troubleshooting** | Top process identification to find resource hogs |
| **Documentation** | Auto-generated HTML reports for ticket attachments and audits |
| **Cross-Platform Awareness** | Works on Linux, macOS, and Windows via psutil |
| **Defensive Coding** | Graceful fallbacks when psutil is unavailable or permissions are restricted |

---

## 🗺️ Roadmap

- [ ] Email alerts when thresholds are exceeded
- [ ] Scheduled monitoring with cron/Task Scheduler integration
- [ ] Historical trending (store metrics over time, compare baselines)
- [ ] Service status checks (HTTP, DNS, SMTP)
- [ ] CSV export for spreadsheet analysis
- [ ] Config file for custom thresholds

---

## 📝 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**Stephen Smith**
- GitHub: [@stephen0099git](https://github.com/stephen0099git)
