# Tibo Reset Pet

[简体中文](README.md)

**When does the Codex reset happen in my time zone?** Tibo Reset Pet follows [Thibault Sottiaux (@thsottiaux)](https://x.com/thsottiaux) on X (Twitter) and shows a local countdown when it recognizes a reset time in a post.

This Windows desktop pet taps a red RESET button to announce new posts. Click the speech bubble to search the post history, compare the original with a translation, or open the source on X.

![Tibo pressing RESET during a replay of a saved post at half speed](Demo.gif)

The pet checks a [third-party RSS feed](https://www.nitter.cf/thsottiaux/rss) every five minutes by default. If the feed fails, has no usable posts or appears truncated, the pet also queries [codex-reset.com](https://codex-reset.com/api/feed). This service covers a subset of posts and may include replies. Set `feed.archive` to an empty string to disable the backup. When a full post replaces a truncated preview, the pet discards translations of the preview without repeating the alert. Open the post to scroll through the full text and translate it again.

Posts can be delayed or missing. The countdown reflects the announcement. Only your account’s usage page can confirm your remaining quota. This unofficial project has no affiliation with OpenAI, X, or Tibo.

## Install on Windows

On Windows 10 or 11, install Python 3.10 or later with Tk and pip and a plugin-capable Codex desktop app or CLI. Clone the repository or extract the full ZIP, then double-click [install.cmd](install.cmd). It finds Codex on PATH or in the desktop app’s installation folder, installs Python dependencies, registers the local marketplace and installs the plugin. Open **Tibo Reset Pet** on your desktop.

Right-click the pet and choose **翻译语言 → English** to switch from the default Chinese interface to English and read the original posts. The menu offers 12 languages.

Reading public posts requires no sign-in. Right-click the pet and choose **Sign in to Codex and sync** to check your session, sign in through the browser if needed, refresh once and retry the selected post’s missing translation. This manual action works even with **Auto-translate new posts** turned off. Translation sends the public post and target language to Codex and may use your quota. Automatic translation is on by default. Codex manages credentials. History and preferences are stored locally in plain text.

### Upgrading to v1.9.0

- The desktop shortcut replaces `Start.cmd`. Quit the old pet, update the repository in place and run `install.cmd` again. The installer updates the same shortcut and keeps your history, translations and preferences. Keep the repository folder for future updates.
- Check the top right of **Post history** for the sign-in result. Choose **Refresh now** to refresh the public feed without checking sign-in.
- A translation failure alone does not tell you whether you are signed in. The pet now reports a missing CLI, sign-in issues, connection failures, timeouts and usage limits separately when it can identify the cause. Choose **Translate this post** to retry.

## Use the plugin in Codex

Start a new Codex session and try asking

- “Open Tibo Reset Pet.”
- “Summarize Tibo’s latest posts about Codex usage limits and link to the originals.”
- “Did Tibo announce a quota reset? What time is that here?”

## License

Review the [Tibo Reset Pet License](LICENSE) before use. It restricts commercial use and prohibits access by Claude, Claude Code, ClaudeBot, and related services.
