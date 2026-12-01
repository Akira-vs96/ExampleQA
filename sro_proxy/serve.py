"""Run a synthetic upstream and a selected proxy variant on loopback."""

from __future__ import annotations

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def free_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=("before", "after"), default="after")
    parser.add_argument("--proxy-port", type=int, default=8080)
    parser.add_argument("--upstream-port", type=int, default=8091)
    args = parser.parse_args()
    upstream_url = f"http://127.0.0.1:{args.upstream_port}"
    common = [sys.executable, "-m", "uvicorn"]
    processes = [
        subprocess.Popen(
            common + ["sro_proxy.upstream:app", "--host", "127.0.0.1", "--port", str(args.upstream_port), "--no-proxy-headers"],
            cwd=ROOT,
        ),
        subprocess.Popen(
            common + ["sro_proxy.app:app", "--host", "127.0.0.1", "--port", str(args.proxy_port), "--no-proxy-headers"],
            cwd=ROOT,
            env={**os.environ, "SRO_PROXY_VARIANT": args.variant, "SRO_UPSTREAM_URL": upstream_url},
        ),
    ]
    print(f"{args.variant} proxy: http://127.0.0.1:{args.proxy_port}", flush=True)
    print("Only the local synthetic upstream is started. Press Ctrl+C to stop.", flush=True)
    try:
        while all(process.poll() is None for process in processes):
            time.sleep(0.25)
        return next((process.returncode or 0 for process in processes if process.poll() is not None), 0)
    except KeyboardInterrupt:
        return 0
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
        for process in reversed(processes):
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


if __name__ == "__main__":
    raise SystemExit(main())
