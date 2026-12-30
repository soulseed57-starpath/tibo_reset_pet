"""Load the plugin by location, including in version-numbered Codex cache folders."""

import importlib.util
import sys
from pathlib import Path


def launch():
    spec = importlib.util.spec_from_file_location(
        "tibo_reset_pet", Path(__file__).with_name("__init__.py")
    )
    package = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    from tibo_reset_pet.main import main

    main()


if __name__ == "__main__":
    try:
        launch()
    except Exception as exc:
        if sys.stderr is not None:
            raise
        from tkinter import messagebox

        messagebox.showerror(
            "Tibo Reset Pet", f"启动失败，请检查 config.json 和 Python 依赖。\n{exc}"
        )
        raise SystemExit(1)
