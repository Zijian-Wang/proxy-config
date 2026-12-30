#!/usr/bin/env python3
"""Exercise the generated classical providers with a local Linux Mihomo binary."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import socket
from socketserver import StreamRequestHandler, ThreadingTCPServer
import subprocess
import sys
import tempfile
import threading
import time


RULES = Path(__file__).resolve().parents[1] / "clash" / "rules"
LOCAL = "127.0.0.1"
DOMAIN = "unlisted.invalid"


class Probe(StreamRequestHandler):
    """Act as a local origin or a mock HTTP proxy. Never forward traffic."""

    def handle(self):
        self.connection.settimeout(5)
        line = self.rfile.readline()
        if line.startswith(b"CONNECT "):
            while self.rfile.readline() not in (b"\r\n", b""):
                pass
            self.wfile.write(b"HTTP/1.1 200 OK\r\n\r\n")
            if self.rfile.readline() == b"probe\n":
                self.wfile.write(b"fallback\n")
        elif line == b"probe\n":
            self.wfile.write(b"direct\n")


def client(proxy_port: int, host: str, port: int) -> None:
    with socket.create_connection((LOCAL, proxy_port), timeout=5) as conn:
        with conn.makefile("rb") as reply:
            addr = f"{host}:{port}"
            conn.sendall(f"CONNECT {addr} HTTP/1.1\r\nHost: {addr}\r\n\r\n".encode())
            if b" 200 " not in reply.readline():
                raise RuntimeError("Mihomo rejected CONNECT")
            while reply.readline() not in (b"\r\n", b""):
                pass
            conn.sendall(b"probe\n")
            print(reply.readline().decode().strip())


def profile(home: Path, port: int, origin: int) -> None:
    providers = {}
    for path in sorted(RULES.glob("*.yaml")):
        shutil.copyfile(path, home / path.name)
        providers[path.stem] = {"type": "file", "behavior": "classical", "path": path.name}
    direct = (home / "shadowrocket-direct.yaml").read_text()
    if "IP-CIDR,101.32.104.4/32,no-resolve" not in direct:
        raise RuntimeError("Missing WeChat IP rule or no-resolve flag")

    # Omit normal LAN exceptions so the process rule must decide the IP case.
    config = {
        "port": port, "allow-lan": False, "mode": "rule", "find-process-mode": "strict",
        "hosts": {DOMAIN: LOCAL},
        "proxies": [{"name": "fallback", "type": "http", "server": LOCAL, "port": origin}],
        "rule-providers": providers,
        "rules": ["RULE-SET,shadowrocket-direct,DIRECT", "MATCH,fallback"],
    }
    (home / "config.yaml").write_text(json.dumps(config))


def check(core: Path, home: Path, origin: int) -> None:
    with socket.socket() as sock:
        sock.bind((LOCAL, 0))
        port = sock.getsockname()[1]
    profile(home, port, origin)

    # Linux resolves /proc/<pid>/exe, so changing argv[0] alone isn't enough.
    wechat = shutil.copy(sys.executable, home / "WeChat")
    env = dict(os.environ, PYTHONHOME=sys.base_prefix)
    env["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, [
        f"{sys.base_prefix}/lib", env.get("LD_LIBRARY_PATH")
    ]))
    log = home / "mihomo.log"
    with log.open("wb") as output:
        proc = subprocess.Popen([core, "-d", home], stdout=output, stderr=subprocess.STDOUT)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Mihomo exited on startup")
                try:
                    with socket.create_connection((LOCAL, port), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.05)
            else:
                raise RuntimeError("Mihomo listener did not start")
            for exe, host, expected in [
                (wechat, LOCAL, "direct"),
                (sys.executable, LOCAL, "fallback"),
                (wechat, DOMAIN, "fallback"),
            ]:
                result = subprocess.check_output(
                    [exe, "-B", "-S", __file__, "--client", str(port), host, str(origin)],
                    env=env, text=True, timeout=10,
                ).strip()
                if result != expected:
                    raise RuntimeError(f"{Path(exe).name} -> {host}: expected {expected}, got {result!r}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            logs = log.read_text(errors="replace")
            print(logs)
    # Invalid rows only produce a warning in Mihomo's classical provider.
    if "parse classical rule" in logs.lower() or "level=error" in logs.lower():
        raise RuntimeError("Mihomo rejected provider data")
    print("Mihomo passed local WeChat IP, ordinary IP and domain fallback probes.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--client"]:
        client(int(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("mihomo", type=Path)
        binary = parser.parse_args().mihomo.resolve(strict=True)
        with tempfile.TemporaryDirectory() as directory, ThreadingTCPServer((LOCAL, 0), Probe) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                check(binary, Path(directory), server.server_address[1])
            finally:
                server.shutdown()
