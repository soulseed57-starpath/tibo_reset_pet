# Tibo Reset Pet

[简体中文](README.md)

**When does the Codex reset happen in my time zone?** Tibo Reset Pet follows [Thibault Sottiaux (@thsottiaux)](https://x.com/thsottiaux) on X (Twitter) and shows a local countdown when it recognizes a reset time in a post.

This Windows desktop pet taps a red RESET button to announce new posts. Click the speech bubble to search the post history, compare the original with a translation, or open the source on X.

![Tibo pressing RESET during a replay of a saved post at half speed](Demo.gif)

The pet checks a third-party RSS feed every five minutes by default. Posts can be delayed or missing. The countdown reflects the announcement. Only your account’s usage page can confirm your remaining quota. This unofficial project has no affiliation with OpenAI, X, or Tibo.

## Run on Windows

On Windows 10 or 11, install Python 3.10 or later with Tk and pip. Open PowerShell in the repository root and run

```powershell
python -m pip install -r requirements.txt
python -B tibo_reset_pet/desk.pyw
```

Right-click the pet and choose **翻译语言 → English** to switch from the default Chinese interface to English and read the original posts. The menu offers 12 languages. For later launches, double-click [Start.cmd](Start.cmd).

Reading posts works without Codex. To translate new posts, install the [Codex CLI](https://developers.openai.com/codex/cli/) and run `codex login`. Automatic translation is enabled by default and may use your Codex quota. Turn it off under **Auto-translate new posts**. Translation requests send the public post and target language to Codex. History and preferences are stored locally in plain text.

## Install the optional Codex plugin

With a plugin-enabled Codex CLI, run these commands from the repository root

```powershell
codex plugin marketplace add .
codex plugin add tibo-desk@tibo-local
```

Start a new Codex session and try asking

- “Open Tibo Reset Pet.”
- “Summarize Tibo’s latest posts about Codex usage limits and link to the originals.”
- “Did Tibo announce a quota reset? What time is that here?”

## License

Review the [Tibo Reset Pet License](LICENSE) before use. It restricts commercial use and prohibits access by Claude, Claude Code, ClaudeBot, and related services.
