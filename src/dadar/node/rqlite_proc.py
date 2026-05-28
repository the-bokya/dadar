import os
import subprocess
import time
from pathlib import Path

import httpx

from dadar.config import NodeConfig


def binary_path() -> Path:
    """Locate the rqlited binary.

    Search order:
      1. $DADAR_RQLITED env var (explicit override)
      2. <cwd>/bin/rqlited
      3. walk up from cwd for the nearest bin/rqlited (downstream repo root)
      4. <dadar package>/../../../bin/rqlited (dadar's own editable checkout)
      5. $PATH
    """
    override = os.environ.get("DADAR_RQLITED")
    if override:
        p = Path(override)
        if p.exists():
            return p
        raise FileNotFoundError(f"DADAR_RQLITED points to missing file: {p}")
    cwd = Path.cwd()
    for d in [cwd, *cwd.parents]:
        candidate = d / "bin" / "rqlited"
        if candidate.exists():
            return candidate
    dadar_repo_bin = Path(__file__).resolve().parents[3] / "bin" / "rqlited"
    if dadar_repo_bin.exists():
        return dadar_repo_bin
    for p in os.environ.get("PATH", "").split(":"):
        candidate = Path(p) / "rqlited"
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "rqlited not found. Set $DADAR_RQLITED, run scripts/install_rqlite.sh, "
        "or install rqlite system-wide."
    )


def start(cfg: NodeConfig, node_id: str) -> subprocess.Popen:
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    args = _build_args(cfg, node_id)
    log = (cfg.logs_dir / "rqlited.log").open("a")
    return subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)


def _build_args(cfg: NodeConfig, node_id: str) -> list[str]:
    bind = "0.0.0.0" if cfg.is_routable else "127.0.0.1"
    args = [
        str(binary_path()),
        "-node-id", node_id,
        "-http-addr", f"{bind}:{cfg.rqlite_http_port}",
        "-raft-addr", f"{bind}:{cfg.rqlite_raft_port}",
        *_advertise(cfg),
    ]
    if cfg.join:
        args += ["-join", _normalize_join(cfg.join)]
    args.append(str(cfg.data_dir))
    return args


def _advertise(cfg: NodeConfig) -> list[str]:
    """On bare metal, bind 0.0.0.0 but advertise the private IP so peers across
    the network reach raft/http at a routable address, not loopback."""
    if not cfg.is_routable:
        return []
    return [
        "-http-adv-addr", f"{cfg.host}:{cfg.rqlite_http_port}",
        "-raft-adv-addr", f"{cfg.host}:{cfg.rqlite_raft_port}",
    ]


def _normalize_join(addr: str) -> str:
    """rqlited -join wants host:port, not a URL. Accept either form from callers."""
    for prefix in ("http://", "https://"):
        if addr.startswith(prefix):
            return addr[len(prefix):].rstrip("/")
    return addr


def wait_for_ready(cfg: NodeConfig, timeout: float = 30.0) -> None:
    """Poll /readyz until rqlite is leader-elected and ready to accept queries."""
    deadline = time.monotonic() + timeout
    url = f"{cfg.rqlite_url}/readyz"
    while time.monotonic() < deadline:
        try:
            if httpx.get(url, timeout=1.0).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.2)
    raise TimeoutError(f"rqlite did not become ready within {timeout}s at {url}")


def stop(proc: subprocess.Popen, timeout: float = 5.0) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
