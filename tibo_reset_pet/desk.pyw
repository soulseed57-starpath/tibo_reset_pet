"""Load the plugin by location, including in version-numbered Codex cache folders."""

import importlib.util
import json
import os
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

        message = "启动失败，请检查 config.json 和 Python 依赖。"
        try:
            from tibo_reset_pet.i18n import translate_ui
            from tibo_reset_pet.settings import CONFIG, TRANSLATION

            storage = CONFIG["storage"]
            directory = Path(os.environ["LOCALAPPDATA"]) / storage["directory"]
            path = directory / storage["filename"]
            state = json.loads(path.read_text("utf-8-sig")) if path.exists() else {}
            message = translate_ui(state.get("lang", TRANSLATION["language"]), message)
        except Exception:
            pass  # Configuration or dependencies may be the cause of startup failure.
        messagebox.showerror("Tibo Reset Pet", f"{message}\n{exc}")
        raise SystemExit(1)
