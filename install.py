"""Install the local Codex plugin and point the desktop shortcut at its cache."""

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

from tibo_reset_pet.codex_cli import NO_WINDOW, find_cli

ROOT = Path(__file__).resolve().parent
PLUGIN = "tibo-desk@tibo-local"
PYTHON = Path(sys.executable).with_name("python.exe")
PYTHONW = PYTHON.with_name("pythonw.exe")


def run(args, **kwargs):
    result = subprocess.run(
        args,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        creationflags=NO_WINDOW,
        timeout=180,
        **kwargs,
    )
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip()[-500:] or "安装命令失败")
    return result.stdout


def install_plugin(cli):
    manifest = ROOT / "tibo_reset_pet" / ".codex-plugin" / "plugin.json"
    version = json.loads(manifest.read_text("utf8"))["version"]
    run([cli, "plugin", "marketplace", "add", ".", "--json"])
    info = json.loads(run([cli, "plugin", "add", PLUGIN, "--json"]))
    folder = Path(info["installedPath"])
    if (
        info["pluginId"] != PLUGIN
        or info["version"] != version
        or not (folder / "desk.pyw").is_file()
        or not (folder / "skills/tibo/SKILL.md").is_file()
    ):
        raise RuntimeError("Codex 返回的插件版本或目录不正确，请检查 tibo-local 来源。")
    return folder, version


# Pass paths as data. The shell resolves redirected and OneDrive desktops.
SHORTCUT = r"""
$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (-not $desktop) { throw 'Desktop directory unavailable' }
$path = Join-Path $desktop 'Tibo Reset Pet.lnk'
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
$link.TargetPath = $env:TIBO_PYTHONW
$link.Arguments = '-B "' + (Join-Path $env:TIBO_PLUGIN 'desk.pyw') + '"'
$link.WorkingDirectory = $env:TIBO_PLUGIN
$link.IconLocation = $env:TIBO_ICON + ',0'
$link.Description = 'Tibo Reset Pet'
$link.Save()
$saved = $shell.CreateShortcut($path)
if ($saved.TargetPath -ne $link.TargetPath -or $saved.Arguments -ne $link.Arguments) {
    throw 'Desktop shortcut verification failed'
}
"""


def create_shortcut(folder):
    from PIL import Image

    icon = Path(os.environ["LOCALAPPDATA"]) / "TiboDesk" / "tibo.ico"
    icon.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(folder / "assets/tibo.png") as image:
        image.save(icon, format="ICO")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    run(
        [str(shell), "-NoProfile", "-NonInteractive", "-Command", SHORTCUT],
        env=dict(os.environ, TIBO_PYTHONW=str(PYTHONW), TIBO_PLUGIN=str(folder), TIBO_ICON=str(icon)),
    )


def install(report):
    report("正在查找 Codex…")
    cli = find_cli()
    if not PYTHONW.is_file():
        raise RuntimeError("找不到 pythonw.exe，请安装带 Tk 的 Windows Python。")
    report("正在检查桌宠依赖…")
    run([str(PYTHON), "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt"])
    report("正在安装 Codex 插件…")
    folder, version = install_plugin(cli)
    report("正在创建桌面快捷方式…")
    create_shortcut(folder)
    return f"已安装 Tibo Reset Pet {version}。请退出旧版桌宠，双击桌面上的「Tibo Reset Pet」打开新版。"


def window():
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Tibo Reset Pet · 插件安装")
    root.resizable(False, False)
    root.configure(bg="#fffdf6", padx=26, pady=24)
    root.option_add("*Font", ("Microsoft YaHei UI", 10))
    logo = tk.PhotoImage(file=str(ROOT / "tibo_reset_pet/assets/tibo.png")).subsample(18)
    root.iconphoto(True, logo)
    tk.Label(
        root, image=logo, compound="left", text="  Tibo Reset Pet",
        font=("Microsoft YaHei UI", 18, "bold"), bg="#fffdf6", fg="#192e31",
    ).pack(anchor="w")
    status = tk.Label(
        root, bg="#fffdf6", fg="#08765c", wraplength=420, justify="left", anchor="w",
    )
    status.pack(fill="x", pady=14)
    progress = ttk.Progressbar(root, length=420, mode="indeterminate")
    progress.pack()
    progress.start()
    events = queue.SimpleQueue()

    def work():
        try:
            result = install(lambda text: events.put(("progress", text)))
            events.put(("done", result))
        except Exception as exc:
            events.put(("error", str(exc)))

    def poll():
        while not events.empty():
            kind, text = events.get()
            status.configure(text=text)
            if kind != "progress":
                progress.stop()
                progress.destroy()
                if kind == "error":
                    status.configure(fg="#a32a25")
                root.protocol("WM_DELETE_WINDOW", root.destroy)
                ttk.Button(root, text="关闭", command=root.destroy).pack(anchor="e")
                return
        root.after(100, poll)

    root.protocol("WM_DELETE_WINDOW", root.bell)
    threading.Thread(target=work, daemon=True).start()
    poll()
    root.mainloop()


if __name__ == "__main__":
    if sys.argv[1:] == ["--install"]:
        print(install(print))
    else:
        window()
