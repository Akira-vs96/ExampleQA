"""Run the same localhost Locust profiles against the proxy before and after fix."""

from __future__ import annotations

import csv
import json
import os
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent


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


def run_locust(base_url: str, variant: str, users: int, result_dir: Path) -> dict:
    label = f"{variant}-{users}vu"
    prefix = result_dir / label
    command = [
        sys.executable, "-m", "locust", "-f", str(HERE / "locustfile.py"),
        "--headless", "--host", base_url, "--users", str(users),
        "--spawn-rate", str(users), "--run-time", "6s", "--csv", str(prefix),
        "--only-summary", "--exit-code-on-error", "1",
    ]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=35)
    (result_dir / f"{label}.log").write_text(
        f"$ {' '.join(command)}\n{completed.stdout}{completed.stderr}\nExit code: {completed.returncode}\n",
        encoding="utf-8",
    )
    stats_path = Path(f"{prefix}_stats.csv")
    if not stats_path.is_file():
        raise RuntimeError(f"Locust did not produce {stats_path}; see {label}.log")
    with stats_path.open(encoding="utf-8", newline="") as file:
        row = next(row for row in csv.DictReader(file) if row["Name"] == "Aggregated")
    count = int(row["Request Count"])
    failures = int(row["Failure Count"])
    return {
        "variant": variant,
        "users": users,
        "requests": count,
        "failures": failures,
        "error_rate_percent": round(100 * failures / count, 3) if count else 100.0,
        "average_ms": round(float(row["Average Response Time"]), 2),
        "p95_ms": round(float(row["95%"]), 2),
        "throughput_rps": round(float(row["Requests/s"]), 2),
        "runner_exit_code": completed.returncode,
    }


def render_summary(summary: dict) -> str:
    rows = [
        "# СРО 11 — нагрузочный тест прокси",
        "",
        "Измерения выполнены локально на loopback. Короткие профили предназначены для учебного сравнения, а не для оценки production capacity.",
        "",
        "| Вариант | Пользователи | Запросы | Ошибки | Среднее, мс | p95, мс | RPS |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary["profiles"]:
        rows.append(
            f"| {row['variant']} | {row['users']} | {row['requests']} | {row['error_rate_percent']}% "
            f"| {row['average_ms']} | {row['p95_ms']} | {row['throughput_rps']} |"
        )
    rows += [
        "",
        "Приемочный профиль — 50 VU: error rate ≤ 1%, p95 ≤ 300 мс. Профили 100/200 VU используются для поиска предела, а не как обещанный SLA.",
        f"Результат профиля 50 VU: {summary.get('target_profile_result', 'NOT RUN')}.",
        "",
    ]
    return "\n".join(rows)


def main() -> int:
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    upstream_port = free_port()
    upstream_url = f"http://127.0.0.1:{upstream_port}"
    profiles = []
    with (results / "upstream.log").open("w", encoding="utf-8") as upstream_log:
        upstream = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "sro_proxy.upstream:app", "--host", "127.0.0.1", "--port", str(upstream_port), "--no-access-log", "--no-proxy-headers"],
            cwd=ROOT, stdout=upstream_log, stderr=subprocess.STDOUT,
        )
        try:
            wait_ready(upstream_url + "/health", upstream, results / "upstream.log")
            for variant in ("before", "after"):
                proxy_port = free_port()
                base_url = f"http://127.0.0.1:{proxy_port}"
                log_path = results / f"{variant}-proxy-server.log"
                with log_path.open("w", encoding="utf-8") as proxy_log:
                    proxy = subprocess.Popen(
                        [sys.executable, "-m", "uvicorn", "sro_proxy.app:app", "--host", "127.0.0.1", "--port", str(proxy_port), "--no-access-log", "--no-proxy-headers"],
                        cwd=ROOT,
                        env={**os.environ, "SRO_PROXY_VARIANT": variant, "SRO_UPSTREAM_URL": upstream_url},
                        stdout=proxy_log, stderr=subprocess.STDOUT,
                    )
                    try:
                        wait_ready(base_url + "/health", proxy, log_path)
                        for users in (10, 50, 100, 200):
                            row = run_locust(base_url, variant, users, results)
                            profiles.append(row)
                            print(json.dumps(row), flush=True)
                    finally:
                        stop(proxy)
        finally:
            stop(upstream)

    summary = {
        "recorded_at": datetime.now(UTC).isoformat(),
        "target": "local reverse proxy and synthetic upstream on 127.0.0.1",
        "duration_per_profile_seconds": 6,
        "workload": "read-only /proxy/api/items and /proxy/api/inspect; 20–50 ms client wait; synthetic upstream adds 10 ms",
        "acceptance": {"target_users": 50, "p95_ms_max": 300, "error_rate_percent_max": 1},
        "profiles": profiles,
    }
    fixed = [row for row in profiles if row["variant"] == "after"]
    target = next((row for row in fixed if row["users"] == 50), None)
    target_pass = bool(
        target
        and target["p95_ms"] <= summary["acceptance"]["p95_ms_max"]
        and target["error_rate_percent"] <= summary["acceptance"]["error_rate_percent_max"]
    )
    summary["target_profile_result"] = "PASS" if target_pass else "FAIL"
    (results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (results / "SUMMARY.md").write_text(render_summary(summary), encoding="utf-8")
    from sro_proxy.docx_report import markdown_to_docx

    markdown_to_docx(
        [HERE / "REPORT.md", results / "SUMMARY.md"],
        ROOT / "word_reports" / "Абинсериков Нурасыл АЖ-41 QA СРО-11.docx",
    )
    return int(any(row["runner_exit_code"] != 0 or row["requests"] == 0 for row in profiles) or not target_pass)


if __name__ == "__main__":
    raise SystemExit(main())
