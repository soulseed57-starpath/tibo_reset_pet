"""Shared Codex discovery for installation, sign-in and translation."""

import os
import shutil
import subprocess
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class CodexError(RuntimeError):
    """Contains only a local message key, never CLI output or account details."""


def find_cli():
    cli = shutil.which("codex.exe")
    if cli:
        return cli
    # Explorer launches do not inherit the Codex desktop app's private PATH.
    local = os.environ.get("LOCALAPPDATA")
    if local:
        folder = Path(local) / "OpenAI" / "Codex" / "bin"
        candidates = (p for p in folder.glob("*/codex.exe") if p.is_file())
        newest = max(candidates, key=lambda p: p.stat().st_mtime_ns, default=None)
        if newest:
            return str(newest)
    raise CodexError("找不到 Codex CLI，请安装或检查 PATH。")


def logged_in(cli):
    status = subprocess.run(
        [cli, "login", "status"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        creationflags=NO_WINDOW,
        timeout=15,
    )
    if status.returncode == 0:
        return True
    if b"not logged in" in (status.stdout + status.stderr).lower():
        return False
    raise CodexError("无法检查 Codex 登录状态")


def ensure_login(on_browser):
    cli = find_cli()
    try:
        if logged_in(cli):
            return
    except (OSError, subprocess.TimeoutExpired):
        raise CodexError("无法检查 Codex 登录状态") from None
    on_browser()
    # Codex opens the browser and stores credentials itself.
    login = subprocess.run(
        [cli, "login"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
        timeout=300,
    )
    if login.returncode or not logged_in(cli):
        raise CodexError("登录未完成，请重试或运行 codex login")
