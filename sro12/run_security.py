"""Exercise the deliberately weak and corrected proxy on loopback only."""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REQUIRED_HEADERS = (
    "x-content-type-options",
    "x-frame-options",
    "referrer-policy",
    "content-security-policy",
    "permissions-policy",
    "cross-origin-embedder-policy",
    "cross-origin-opener-policy",
    "cross-origin-resource-policy",
    "cache-control",
)


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def wait_ready(url: str, process: subprocess.Popen, log_path: Path) -> None:
    with httpx.Client(trust_env=False, timeout=0.5) as client:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError(f"Server stopped early; inspect {log_path}")
            try:
                if client.get(url).status_code == 200:
                    return
            except httpx.TransportError:
                pass
            time.sleep(0.1)
    raise RuntimeError(f"Server did not become ready: {url}; inspect {log_path}")


def stop(process: subprocess.Popen) -> None:
    process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def scan_variant(variant: str, base_url: str, upstream_url: str) -> dict:
    with httpx.Client(trust_env=False, timeout=3) as client:
        internal = client.get(
            f"{base_url}/proxy/internal/secret",
            params={"target": f"{upstream_url}/internal/secret"},
        )
        inspect_before = client.get(
            f"{base_url}/proxy/api/inspect",
            params={"target": f"{upstream_url}/api/inspect"},
            headers={
                "Authorization": "Bearer sro-training-only",
                "Cookie": "session=sro-training-only",
                "X-Forwarded-For": "203.0.113.77",
            },
        )
        inspect_fixed = client.get(
            f"{base_url}/proxy/api/inspect",
            headers={
                "Authorization": "Bearer sro-training-only",
                "Cookie": "session=sro-training-only",
                "X-Forwarded-For": "203.0.113.77",
            },
        )
        index = client.get(base_url + "/")

    internal_body = internal.json() if internal.headers.get("content-type", "").startswith("application/json") else {}
    leaked = inspect_before.json() if inspect_before.status_code == 200 else {}
    sanitized = inspect_fixed.json() if inspect_fixed.status_code == 200 else {}
    return {
        "variant": variant,
        "internal_status": internal.status_code,
        "internal_secret_exposed": internal_body.get("training_secret") == "SRO_DEMO_ONLY_INTERNAL_VALUE",
        "arbitrary_target_status": inspect_before.status_code,
        "authorization_forwarded_in_before_probe": leaked.get("authorization"),
        "cookie_forwarded_in_before_probe": leaked.get("cookie"),
        "spoofed_xff_seen_in_before_probe": leaked.get("x_forwarded_for"),
        "fixed_probe_status": inspect_fixed.status_code,
        "authorization_seen_in_fixed_probe": sanitized.get("authorization"),
        "cookie_seen_in_fixed_probe": sanitized.get("cookie"),
        "xff_seen_in_fixed_probe": sanitized.get("x_forwarded_for"),
        "security_headers_present": [header for header in REQUIRED_HEADERS if header in index.headers],
    }


def evaluate(before: dict, after: dict) -> list[dict]:
    checks = [
        {
            "id": "SEC-01",
            "name": "Доступ к внутреннему endpoint блокируется",
            "before": "VULNERABLE" if before["internal_secret_exposed"] else "not reproduced",
            "after": "FIXED" if after["internal_status"] == 403 and not after["internal_secret_exposed"] else "FAIL",
            "pass": before["internal_secret_exposed"] and after["internal_status"] == 403 and not after["internal_secret_exposed"],
        },
        {
            "id": "SEC-02",
            "name": "Клиент не может выбрать upstream destination",
            "before": "VULNERABLE" if before["arbitrary_target_status"] == 200 else "not reproduced",
            "after": "FIXED" if after["arbitrary_target_status"] == 400 else "FAIL",
            "pass": before["arbitrary_target_status"] == 200 and after["arbitrary_target_status"] == 400,
        },
        {
            "id": "SEC-03",
            "name": "Authorization и Cookie не передаются upstream",
            "before": "VULNERABLE" if before["authorization_forwarded_in_before_probe"] else "not reproduced",
            "after": "FIXED" if after["authorization_seen_in_fixed_probe"] is None and after["cookie_seen_in_fixed_probe"] is None else "FAIL",
            "pass": bool(before["authorization_forwarded_in_before_probe"] and before["cookie_forwarded_in_before_probe"])
            and after["authorization_seen_in_fixed_probe"] is None and after["cookie_seen_in_fixed_probe"] is None,
        },
        {
            "id": "SEC-04",
            "name": "X-Forwarded-For назначает proxy",
            "before": "VULNERABLE" if before["spoofed_xff_seen_in_before_probe"] == "203.0.113.77" else "not reproduced",
            "after": "FIXED" if after["xff_seen_in_fixed_probe"] == "127.0.0.1" else "FAIL",
            "pass": before["spoofed_xff_seen_in_before_probe"] == "203.0.113.77"
            and after["xff_seen_in_fixed_probe"] == "127.0.0.1",
        },
        {
            "id": "SEC-05",
            "name": "Защитные HTTP headers установлены",
            "before": f"{len(before['security_headers_present'])}/{len(REQUIRED_HEADERS)} present",
            "after": f"{len(after['security_headers_present'])}/{len(REQUIRED_HEADERS)} present",
            "pass": len(before["security_headers_present"]) == 0 and len(after["security_headers_present"]) == len(REQUIRED_HEADERS),
        },
    ]
    return checks


def read_zap_summary(results: Path) -> dict | None:
    report_path = results / "zap-after.json"
    log_path = results / "zap-docker.log"
    if not report_path.is_file():
        return None
    report = json.loads(report_path.read_text(encoding="utf-8"))
    sites = report.get("site", [])
    alerts = [alert for site in sites for alert in site.get("alerts", [])]
    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    counts = re.search(
        r"FAIL-NEW:\s*(\d+).*?WARN-NEW:\s*(\d+).*?PASS:\s*(\d+)", log, re.DOTALL
    )
    return {
        "scanner": "OWASP ZAP Baseline (passive scan)",
        "target": sites[0].get("@name") if sites else "http://proxy-after:8080",
        "scope": "Docker Compose network; only local proxy-after and synthetic upstream",
        "pass_rules": int(counts.group(3)) if counts else None,
        "fail_new": int(counts.group(1)) if counts else None,
        "warn_new": int(counts.group(2)) if counts else None,
        "alert_records": len(alerts),
        "alert_instances": sum(int(alert.get("count", 0)) for alert in alerts),
        "alerts": [
            {
                "risk": alert.get("riskdesc"),
                "name": alert.get("name"),
                "count": int(alert.get("count", 0)),
            }
            for alert in alerts
        ],
        "json_report": "zap-after.json",
        "console_log": "zap-docker.log",
    }


def main() -> int:
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    upstream_port = free_port()
    upstream_url = f"http://127.0.0.1:{upstream_port}"
    processes: list[subprocess.Popen] = []
    variants: dict[str, dict] = {}
    with (results / "upstream.log").open("w", encoding="utf-8") as upstream_log:
        upstream = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "sro_proxy.upstream:app", "--host", "127.0.0.1", "--port", str(upstream_port), "--no-access-log", "--no-proxy-headers"],
            cwd=ROOT, stdout=upstream_log, stderr=subprocess.STDOUT,
        )
        processes.append(upstream)
        try:
            wait_ready(upstream_url + "/health", upstream, results / "upstream.log")
            for variant in ("before", "after"):
                port = free_port()
                base = f"http://127.0.0.1:{port}"
                log_path = results / f"{variant}-server.log"
                with log_path.open("w", encoding="utf-8") as server_log:
                    process = subprocess.Popen(
                        [sys.executable, "-m", "uvicorn", "sro_proxy.app:app", "--host", "127.0.0.1", "--port", str(port), "--no-access-log", "--no-proxy-headers"],
                        cwd=ROOT,
                        env={**os.environ, "SRO_PROXY_VARIANT": variant, "SRO_UPSTREAM_URL": upstream_url},
                        stdout=server_log, stderr=subprocess.STDOUT,
                    )
                    processes.append(process)
                    wait_ready(base + "/health", process, log_path)
                    variants[variant] = scan_variant(variant, base, upstream_url)
                    print(json.dumps(variants[variant]), flush=True)
        finally:
            for process in reversed(processes):
                stop(process)

    checks = evaluate(variants["before"], variants["after"])
    summary = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "scope": "synthetic services bound to 127.0.0.1; no external hosts or real credentials",
        "scanner": "local HTTP security checks; active external scanning not run",
        "variants": variants,
        "checks": checks,
        "passed": sum(check["pass"] for check in checks),
        "failed": sum(not check["pass"] for check in checks),
    }
    zap_summary = read_zap_summary(results)
    if zap_summary:
        summary["zap_baseline"] = zap_summary
        (results / "zap-summary.json").write_text(
            json.dumps(zap_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    (results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    report = [
        "# СРО 12 — проверка безопасности прокси",
        "",
        "Цель — исключительно синтетические сервисы на 127.0.0.1. Секрет и учётные данные в проверке демонстрационные.",
        "",
        "| ID | Проверка | Ошибочный вариант | Исправленный вариант | Результат сравнения |",
        "|---|---|---|---|---|",
    ]
    for check in checks:
        report.append(
            f"| {check['id']} | {check['name']} | {check['before']} | {check['after']} | {'PASS' if check['pass'] else 'FAIL'} |"
        )
    report += ["", f"Итого: {summary['passed']}/{len(checks)} сравнительных проверок выполнено.", ""]
    if zap_summary:
        report += [
            "## OWASP ZAP Baseline",
            "",
            f"Target: `{zap_summary['target']}`. PASS rules: {zap_summary['pass_rules']}; "
            f"FAIL-NEW: {zap_summary['fail_new']}; WARN-NEW: {zap_summary['warn_new']}; "
            f"alert instances: {zap_summary['alert_instances']}.",
            "",
            "Сканирование пассивное и ограничено Docker Compose сетью. См. [raw JSON](zap-after.json) и [log](zap-docker.log).",
            "",
        ]
    (results / "SUMMARY.md").write_text("\n".join(report), encoding="utf-8")
    from sro_proxy.docx_report import markdown_to_docx

    markdown_to_docx(
        [HERE / "REPORT.md", results / "SUMMARY.md"],
        ROOT / "word_reports" / "Абинсериков Нурасыл АЖ-41 QA СРО-12.docx",
    )
    print(json.dumps({"passed": summary["passed"], "failed": summary["failed"]}), flush=True)
    return int(summary["failed"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
