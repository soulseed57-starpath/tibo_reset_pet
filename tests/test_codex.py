import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import install
from tibo_reset_pet import codex_cli, translation
from tibo_reset_pet.i18n import MESSAGES


class CodexTests(unittest.TestCase):
    def test_desktop_fallback(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, LOCALAPPDATA=tmp),
            patch("shutil.which", return_value=None) as which,
        ):
            with self.assertRaises(codex_cli.CodexError):
                codex_cli.find_cli()
            for i in range(2):
                exe = Path(tmp) / f"OpenAI/Codex/bin/build{i}/codex.exe"
                exe.parent.mkdir(parents=True)
                exe.touch()
                os.utime(exe, (1000 + i, 1000 + i))
            self.assertEqual(codex_cli.find_cli(), str(exe))
            which.return_value = "path/codex.exe"
            self.assertEqual(codex_cli.find_cli(), "path/codex.exe")

    @patch("tibo_reset_pet.codex_cli.find_cli", return_value="codex.exe")
    def test_login_only_when_signed_out(self, _):
        status = ["codex.exe", "login", "status"]
        login = ["codex.exe", "login"]
        ok = subprocess.CompletedProcess(status, 0, b"", b"Logged in using ChatGPT")
        out = subprocess.CompletedProcess(status, 1, b"", b"Not logged in")
        failed = subprocess.CompletedProcess(status, 1, b"", b"config error")
        for responses, commands, success in (
            ([ok], [status], True),
            ([out, ok, ok], [status, login, status], True),
            ([out, ok, out], [status, login, status], False),
            ([out, failed], [status, login], False),
            ([failed], [status], False),
        ):
            with self.subTest(commands=commands), patch(
                "subprocess.run", side_effect=responses
            ) as run:
                browser = Mock()
                if success:
                    codex_cli.ensure_login(browser)
                else:
                    with self.assertRaises(codex_cli.CodexError) as exc:
                        codex_cli.ensure_login(browser)
                    self.assertIn(str(exc.exception), MESSAGES)
                self.assertEqual([c.args[0] for c in run.call_args_list], commands)
                self.assertEqual(browser.call_count, int(login in commands))

    def test_diagnostics_do_not_echo_posts_or_credentials(self):
        for diagnostic, expected in (
            (b'ERROR: 401 Unauthorized', "登录"),
            (b'ERROR: usage limit reached', "额度"),
            (b'Error: error sending request', "网络"),
            (b'"usage limit"\nERROR: other', "重试"),
        ):
            message = translation.translation_error(diagnostic + b" SECRET")
            self.assertIn(expected, message)
            self.assertIn(message, MESSAGES)
            self.assertNotIn("SECRET", message)

    def test_installer_uses_installed_path_and_checks_version(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / "缓存 副本"
            (folder / "skills/tibo").mkdir(parents=True)
            (folder / "skills/tibo/SKILL.md").touch()
            (folder / "desk.pyw").touch()
            manifest = install.ROOT / "tibo_reset_pet/.codex-plugin/plugin.json"
            version = json.loads(manifest.read_text("utf8"))["version"]
            result = dict(pluginId=install.PLUGIN, version=version, installedPath=str(folder))
            with patch("install.run", side_effect=["{}", json.dumps(result)]) as run:
                self.assertEqual(install.install_plugin("cli"), (folder, version))
                self.assertEqual(run.call_args_list[0].args[0][1:4], ["plugin", "marketplace", "add"])
                self.assertIn(install.PLUGIN, run.call_args.args[0])
            result["version"] = "old"
            with patch("install.run", side_effect=["{}", json.dumps(result)]):
                self.assertRaises(RuntimeError, install.install_plugin, "cli")
