#!/usr/bin/env python3
"""
System Health Monitor
=====================
A lightweight system monitoring tool for IT support professionals.
Checks CPU, memory, disk, network, and system info, then generates
reports in terminal, JSON, and HTML formats.

Author: Stephen Smith
License: MIT
"""

import platform
import socket
import datetime
import json
import os
import sys
import argparse
import subprocess
import shutil


# ──────────────────────────────────────────────
# Optional dependency handling
# ──────────────────────────────────────────────

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False


def get_uptime():
    """Get system uptime as a human-readable string."""
    if HAS_PSUTIL:
        boot = datetime.datetime.fromtimestamp(psutil.boot_time())
        delta = datetime.datetime.now() - boot
        days = delta.days
        hours, rem = divmod(delta.seconds, 3600)
        minutes = rem // 60
        return f"{days}d {hours}h {minutes}m"
    # Fallback: Linux only
    try:
        with open("/proc/uptime", "r") as f:
            secs = float(f.read().split()[0])
        days = int(secs // 86400)
        hours = int((secs % 86400) // 3600)
        minutes = int((secs % 3600) // 60)
        return f"{days}d {hours}h {minutes}m"
    except Exception:
        return "N/A"


def get_system_info():
    """Collect basic system information."""
    info = {
        "hostname": socket.gethostname(),
        "os": f"{platform.system()} {platform.release()}",
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "processor": platform.processor() or "N/A",
        "python_version": platform.python_version(),
        "uptime": get_uptime(),
        "timestamp": datetime.datetime.now().isoformat(),
    }
    try:
        info["ip_address"] = socket.gethostbyname(socket.gethostname())
    except Exception:
        info["ip_address"] = "N/A"
    return info


def get_cpu_info():
    """Collect CPU usage metrics."""
    if not HAS_PSUTIL:
        return _cpu_fallback()

    cpu = {
        "physical_cores": psutil.cpu_count(logical=False) or "N/A",
        "logical_cores": psutil.cpu_count(logical=True),
        "usage_percent": psutil.cpu_percent(interval=1),
        "per_core_usage": psutil.cpu_percent(interval=0.5, percpu=True),
        "load_avg_1m": None,
        "load_avg_5m": None,
        "load_avg_15m": None,
    }
    try:
        load = os.getloadavg()
        cpu["load_avg_1m"] = round(load[0], 2)
        cpu["load_avg_5m"] = round(load[1], 2)
        cpu["load_avg_15m"] = round(load[2], 2)
    except (OSError, AttributeError):
        pass

    # Health status
    usage = cpu["usage_percent"]
    if usage >= 90:
        cpu["status"] = "CRITICAL"
    elif usage >= 70:
        cpu["status"] = "WARNING"
    else:
        cpu["status"] = "OK"
    return cpu


def _cpu_fallback():
    """Fallback CPU info without psutil."""
    cpu = {
        "physical_cores": os.cpu_count() or "N/A",
        "logical_cores": os.cpu_count() or "N/A",
        "usage_percent": None,
        "per_core_usage": [],
        "status": "N/A (install psutil for live metrics)",
    }
    try:
        load = os.getloadavg()
        cpu["load_avg_1m"] = round(load[0], 2)
        cpu["load_avg_5m"] = round(load[1], 2)
        cpu["load_avg_15m"] = round(load[2], 2)
    except (OSError, AttributeError):
        cpu["load_avg_1m"] = None
        cpu["load_avg_5m"] = None
        cpu["load_avg_15m"] = None
    return cpu


def get_memory_info():
    """Collect memory usage metrics."""
    if not HAS_PSUTIL:
        return _memory_fallback()

    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    result = {
        "total_gb": round(mem.total / (1024 ** 3), 2),
        "used_gb": round(mem.used / (1024 ** 3), 2),
        "available_gb": round(mem.available / (1024 ** 3), 2),
        "usage_percent": mem.percent,
        "swap_total_gb": round(swap.total / (1024 ** 3), 2),
        "swap_used_gb": round(swap.used / (1024 ** 3), 2),
        "swap_percent": swap.percent,
    }
    if mem.percent >= 90:
        result["status"] = "CRITICAL"
    elif mem.percent >= 75:
        result["status"] = "WARNING"
    else:
        result["status"] = "OK"
    return result


def _memory_fallback():
    """Fallback memory info via /proc/meminfo."""
    result = {
        "total_gb": None, "used_gb": None, "available_gb": None,
        "usage_percent": None, "swap_total_gb": None, "swap_used_gb": None,
        "swap_percent": None, "status": "N/A",
    }
    try:
        with open("/proc/meminfo", "r") as f:
            lines = f.readlines()
        info = {}
        for line in lines:
            parts = line.split(":")
            if len(parts) == 2:
                key = parts[0].strip()
                val = parts[1].strip().split()[0]
                info[key] = int(val)
        total = info.get("MemTotal", 0) / (1024 ** 2)
        available = info.get("MemAvailable", 0) / (1024 ** 2)
        used = total - available
        pct = round((used / total) * 100, 1) if total > 0 else 0
        result["total_gb"] = round(total, 2)
        result["used_gb"] = round(used, 2)
        result["available_gb"] = round(available, 2)
        result["usage_percent"] = pct
        if pct >= 90:
            result["status"] = "CRITICAL"
        elif pct >= 75:
            result["status"] = "WARNING"
        else:
            result["status"] = "OK"
    except Exception:
        pass
    return result


def get_disk_info():
    """Collect disk usage for all mounted partitions."""
    if not HAS_PSUTIL:
        return _disk_fallback()

    disks = []
    for part in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(part.mountpoint)
            status = "CRITICAL" if usage.percent >= 90 else ("WARNING" if usage.percent >= 75 else "OK")
            disks.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "filesystem": part.fstype,
                "total_gb": round(usage.total / (1024 ** 3), 2),
                "used_gb": round(usage.used / (1024 ** 3), 2),
                "free_gb": round(usage.free / (1024 ** 3), 2),
                "usage_percent": usage.percent,
                "status": status,
            })
        except PermissionError:
            continue
    return disks


def _disk_fallback():
    """Fallback disk info using shutil."""
    disks = []
    try:
        total, used, free = shutil.disk_usage("/")
        pct = round((used / total) * 100, 1)
        status = "CRITICAL" if pct >= 90 else ("WARNING" if pct >= 75 else "OK")
        disks.append({
            "device": "/",
            "mountpoint": "/",
            "filesystem": "N/A",
            "total_gb": round(total / (1024 ** 3), 2),
            "used_gb": round(used / (1024 ** 3), 2),
            "free_gb": round(free / (1024 ** 3), 2),
            "usage_percent": pct,
            "status": status,
        })
    except Exception:
        pass
    return disks


def get_network_info():
    """Collect network interface information."""
    if not HAS_PSUTIL:
        return {"interfaces": [], "connections": None}

    interfaces = []
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    io = psutil.net_io_counters(pernic=True)

    for name, addr_list in addrs.items():
        iface = {"name": name, "is_up": False, "speed_mbps": None, "ipv4": None, "mac": None}
        if name in stats:
            iface["is_up"] = stats[name].isup
            iface["speed_mbps"] = stats[name].speed if stats[name].speed > 0 else None
        for addr in addr_list:
            if addr.family == socket.AF_INET:
                iface["ipv4"] = addr.address
            elif addr.family == psutil.AF_LINK:
                iface["mac"] = addr.address
        if name in io:
            iface["bytes_sent_mb"] = round(io[name].bytes_sent / (1024 ** 2), 2)
            iface["bytes_recv_mb"] = round(io[name].bytes_recv / (1024 ** 2), 2)
        interfaces.append(iface)

    try:
        connections = len(psutil.net_connections(kind="inet"))
    except (psutil.AccessDenied, PermissionError):
        connections = "N/A (requires elevated permissions)"

    return {
        "interfaces": interfaces,
        "connections": connections,
    }


def get_top_processes(n=5):
    """Get top N processes by CPU usage."""
    if not HAS_PSUTIL:
        return []

    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = p.info
            procs.append({
                "pid": info["pid"],
                "name": info["name"],
                "cpu_percent": info["cpu_percent"] or 0,
                "memory_percent": round(info["memory_percent"] or 0, 1),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda x: x["cpu_percent"], reverse=True)
    return procs[:n]


# ──────────────────────────────────────────────
# Report Generation
# ──────────────────────────────────────────────

STATUS_ICONS = {"OK": "✅", "WARNING": "⚠️", "CRITICAL": "🔴", "N/A": "❓"}


def overall_status(report):
    """Determine overall system health."""
    statuses = []
    statuses.append(report["cpu"].get("status", "OK"))
    statuses.append(report["memory"].get("status", "OK"))
    for d in report["disks"]:
        statuses.append(d.get("status", "OK"))
    if "CRITICAL" in statuses:
        return "CRITICAL"
    if "WARNING" in statuses:
        return "WARNING"
    return "OK"


def collect_report():
    """Run all checks and return a full report dict."""
    report = {
        "system": get_system_info(),
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disks": get_disk_info(),
        "network": get_network_info(),
        "top_processes": get_top_processes(),
    }
    report["overall_status"] = overall_status(report)
    return report


def print_terminal_report(report):
    """Print a formatted report to the terminal."""
    ov = report["overall_status"]
    icon = STATUS_ICONS.get(ov, "")
    print("\n" + "=" * 60)
    print(f"  SYSTEM HEALTH REPORT  {icon} {ov}")
    print("=" * 60)
    print(f"  Generated: {report['system']['timestamp']}")
    print(f"  Host:      {report['system']['hostname']}")
    print(f"  OS:        {report['system']['os']}")
    print(f"  Uptime:    {report['system']['uptime']}")
    print(f"  IP:        {report['system']['ip_address']}")
    print("-" * 60)

    # CPU
    cpu = report["cpu"]
    ci = STATUS_ICONS.get(cpu.get("status", "N/A"), "")
    print(f"\n  CPU  {ci} {cpu.get('status', 'N/A')}")
    print(f"    Cores: {cpu['physical_cores']} physical / {cpu['logical_cores']} logical")
    if cpu.get("usage_percent") is not None:
        print(f"    Usage: {cpu['usage_percent']}%")
        bar = _bar(cpu["usage_percent"])
        print(f"    [{bar}]")
    if cpu.get("load_avg_1m") is not None:
        print(f"    Load Avg: {cpu['load_avg_1m']} / {cpu['load_avg_5m']} / {cpu['load_avg_15m']}")

    # Memory
    mem = report["memory"]
    mi = STATUS_ICONS.get(mem.get("status", "N/A"), "")
    print(f"\n  MEMORY  {mi} {mem.get('status', 'N/A')}")
    if mem.get("total_gb") is not None:
        print(f"    Total:     {mem['total_gb']} GB")
        print(f"    Used:      {mem['used_gb']} GB ({mem['usage_percent']}%)")
        print(f"    Available: {mem['available_gb']} GB")
        bar = _bar(mem["usage_percent"])
        print(f"    [{bar}]")
    if mem.get("swap_total_gb") and mem["swap_total_gb"] > 0:
        print(f"    Swap:      {mem['swap_used_gb']}/{mem['swap_total_gb']} GB ({mem['swap_percent']}%)")

    # Disks
    print(f"\n  DISKS")
    for d in report["disks"]:
        di = STATUS_ICONS.get(d.get("status", "N/A"), "")
        print(f"    {d['mountpoint']}  {di} {d['status']}")
        print(f"      {d['used_gb']}/{d['total_gb']} GB ({d['usage_percent']}%) — {d['free_gb']} GB free")
        bar = _bar(d["usage_percent"])
        print(f"      [{bar}]")

    # Network
    net = report["network"]
    if net["interfaces"]:
        print(f"\n  NETWORK")
        for iface in net["interfaces"]:
            up = "UP" if iface["is_up"] else "DOWN"
            print(f"    {iface['name']}: {up}", end="")
            if iface.get("ipv4"):
                print(f"  IP: {iface['ipv4']}", end="")
            if iface.get("speed_mbps"):
                print(f"  Speed: {iface['speed_mbps']} Mbps", end="")
            print()
        if net.get("connections") is not None:
            print(f"    Active connections: {net['connections']}")

    # Top processes
    procs = report.get("top_processes", [])
    if procs:
        print(f"\n  TOP PROCESSES (by CPU)")
        print(f"    {'PID':<8} {'NAME':<25} {'CPU%':<8} {'MEM%':<8}")
        for p in procs:
            print(f"    {p['pid']:<8} {p['name'][:24]:<25} {p['cpu_percent']:<8} {p['memory_percent']:<8}")

    print("\n" + "=" * 60 + "\n")


def _bar(pct, width=30):
    """Create a simple ASCII progress bar."""
    if pct is None:
        return " " * width
    filled = int(width * pct / 100)
    return "█" * filled + "░" * (width - filled)


def save_json_report(report, filepath):
    """Save report as JSON."""
    with open(filepath, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"  JSON report saved: {filepath}")


def save_html_report(report, filepath):
    """Save report as a styled HTML file."""
    ov = report["overall_status"]
    ov_color = {"OK": "#10b981", "WARNING": "#f59e0b", "CRITICAL": "#ef4444"}.get(ov, "#6b7280")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>System Health Report — {report['system']['hostname']}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: 'Segoe UI', -apple-system, sans-serif; background: #0f172a; color: #e2e8f0; padding: 40px 20px; }}
  .container {{ max-width: 900px; margin: 0 auto; }}
  .header {{ text-align: center; margin-bottom: 32px; }}
  .header h1 {{ font-size: 28px; font-weight: 700; margin-bottom: 8px; }}
  .header .status {{ display: inline-block; padding: 6px 20px; border-radius: 999px; font-weight: 700; font-size: 14px; background: {ov_color}22; color: {ov_color}; border: 2px solid {ov_color}; }}
  .header .meta {{ color: #94a3b8; font-size: 13px; margin-top: 12px; }}
  .card {{ background: #1e293b; border-radius: 12px; padding: 24px; margin-bottom: 20px; border: 1px solid #334155; }}
  .card h2 {{ font-size: 16px; font-weight: 700; margin-bottom: 16px; color: #f8fafc; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }}
  .metric {{ background: #0f172a; padding: 16px; border-radius: 8px; }}
  .metric .label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: #64748b; font-weight: 600; }}
  .metric .value {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
  .bar-bg {{ height: 8px; background: #334155; border-radius: 4px; margin-top: 8px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 4px; }}
  .ok {{ color: #10b981; }} .warn {{ color: #f59e0b; }} .crit {{ color: #ef4444; }}
  .bar-ok {{ background: #10b981; }} .bar-warn {{ background: #f59e0b; }} .bar-crit {{ background: #ef4444; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; padding: 10px; color: #94a3b8; font-weight: 600; border-bottom: 1px solid #334155; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; }}
  td {{ padding: 10px; border-bottom: 1px solid #1e293b; }}
  .footer {{ text-align: center; margin-top: 32px; color: #475569; font-size: 12px; }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>System Health Report</h1>
    <div class="status">{ov}</div>
    <div class="meta">{report['system']['hostname']} &middot; {report['system']['os']} &middot; {report['system']['timestamp'][:19]}</div>
    <div class="meta">Uptime: {report['system']['uptime']} &middot; IP: {report['system']['ip_address']}</div>
  </div>
"""
    # CPU card
    cpu = report["cpu"]
    cpu_pct = cpu.get("usage_percent")
    cpu_cls = "ok" if cpu.get("status") == "OK" else ("warn" if cpu.get("status") == "WARNING" else "crit")
    html += f"""
  <div class="card">
    <h2>CPU</h2>
    <div class="grid">
      <div class="metric">
        <div class="label">Usage</div>
        <div class="value {cpu_cls}">{cpu_pct if cpu_pct is not None else 'N/A'}{'%' if cpu_pct is not None else ''}</div>
        {'<div class="bar-bg"><div class="bar-fill bar-' + cpu_cls + '" style="width:' + str(cpu_pct) + '%"></div></div>' if cpu_pct is not None else ''}
      </div>
      <div class="metric">
        <div class="label">Cores</div>
        <div class="value">{cpu['physical_cores']} / {cpu['logical_cores']}</div>
      </div>
      <div class="metric">
        <div class="label">Load Avg (1/5/15m)</div>
        <div class="value" style="font-size:18px">{cpu.get('load_avg_1m','—')} / {cpu.get('load_avg_5m','—')} / {cpu.get('load_avg_15m','—')}</div>
      </div>
    </div>
  </div>
"""
    # Memory card
    mem = report["memory"]
    mem_pct = mem.get("usage_percent")
    mem_cls = "ok" if mem.get("status") == "OK" else ("warn" if mem.get("status") == "WARNING" else "crit")
    html += f"""
  <div class="card">
    <h2>Memory</h2>
    <div class="grid">
      <div class="metric">
        <div class="label">Usage</div>
        <div class="value {mem_cls}">{mem_pct if mem_pct is not None else 'N/A'}{'%' if mem_pct is not None else ''}</div>
        {'<div class="bar-bg"><div class="bar-fill bar-' + mem_cls + '" style="width:' + str(mem_pct) + '%"></div></div>' if mem_pct is not None else ''}
      </div>
      <div class="metric">
        <div class="label">Used / Total</div>
        <div class="value" style="font-size:18px">{mem.get('used_gb','—')} / {mem.get('total_gb','—')} GB</div>
      </div>
      <div class="metric">
        <div class="label">Available</div>
        <div class="value" style="font-size:18px">{mem.get('available_gb','—')} GB</div>
      </div>
    </div>
  </div>
"""
    # Disks card
    html += '  <div class="card"><h2>Disk Usage</h2><table><tr><th>Mount</th><th>Used / Total</th><th>Free</th><th>Usage</th><th>Status</th></tr>'
    for d in report["disks"]:
        dcls = "ok" if d["status"] == "OK" else ("warn" if d["status"] == "WARNING" else "crit")
        html += f'<tr><td>{d["mountpoint"]}</td><td>{d["used_gb"]} / {d["total_gb"]} GB</td><td>{d["free_gb"]} GB</td><td><span class="{dcls}">{d["usage_percent"]}%</span></td><td class="{dcls}">{d["status"]}</td></tr>'
    html += "</table></div>"

    # Network card
    net = report["network"]
    if net["interfaces"]:
        html += '  <div class="card"><h2>Network Interfaces</h2><table><tr><th>Interface</th><th>Status</th><th>IP</th><th>Speed</th><th>Sent</th><th>Received</th></tr>'
        for iface in net["interfaces"]:
            up_str = '<span class="ok">UP</span>' if iface["is_up"] else '<span class="crit">DOWN</span>'
            html += f'<tr><td>{iface["name"]}</td><td>{up_str}</td><td>{iface.get("ipv4","—")}</td><td>{iface.get("speed_mbps","—")} Mbps</td><td>{iface.get("bytes_sent_mb","—")} MB</td><td>{iface.get("bytes_recv_mb","—")} MB</td></tr>'
        html += "</table></div>"

    # Top processes
    procs = report.get("top_processes", [])
    if procs:
        html += '  <div class="card"><h2>Top Processes (by CPU)</h2><table><tr><th>PID</th><th>Name</th><th>CPU %</th><th>Memory %</th></tr>'
        for p in procs:
            html += f'<tr><td>{p["pid"]}</td><td>{p["name"]}</td><td>{p["cpu_percent"]}%</td><td>{p["memory_percent"]}%</td></tr>'
        html += "</table></div>"

    html += f"""
  <div class="footer">Generated by System Health Monitor &middot; Stephen Smith</div>
</div>
</body>
</html>"""

    with open(filepath, "w") as f:
        f.write(html)
    print(f"  HTML report saved: {filepath}")


# ──────────────────────────────────────────────
# CLI Entry Point
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="System Health Monitor — Check CPU, memory, disk, and network status.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python monitor.py                    # Terminal report only
  python monitor.py --json             # Also save JSON report
  python monitor.py --html             # Also save HTML report
  python monitor.py --json --html      # Save both JSON and HTML
  python monitor.py -o ./my-reports    # Custom output directory
        """,
    )
    parser.add_argument("--json", action="store_true", help="Save report as JSON file")
    parser.add_argument("--html", action="store_true", help="Save report as HTML file")
    parser.add_argument("-o", "--output", default="reports", help="Output directory for reports (default: reports/)")
    parser.add_argument("--quiet", action="store_true", help="Suppress terminal output (only save files)")

    args = parser.parse_args()

    if not HAS_PSUTIL:
        print("  ⚠️  psutil not installed — some metrics will be limited.")
        print("  Install it with: pip install psutil\n")

    report = collect_report()

    if not args.quiet:
        print_terminal_report(report)

    if args.json or args.html:
        os.makedirs(args.output, exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        hostname = report["system"]["hostname"]

    if args.json:
        path = os.path.join(args.output, f"health_{hostname}_{ts}.json")
        save_json_report(report, path)

    if args.html:
        path = os.path.join(args.output, f"health_{hostname}_{ts}.html")
        save_html_report(report, path)


if __name__ == "__main__":
    main()
