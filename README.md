# Jarvis

Everything runs on your PC. Brain = Ollama, ears = Whisper, wake word = "Hey Jarvis".
No API keys, no VPN, no bill.

## Install (once)

1. Unzip this folder somewhere it'll stay, e.g. `C:\Jarvis`.
2. Double-click **install.bat**. It installs Python packages, Ollama, downloads the brain (~6 GB),
   turns on iGPU speed-up and puts **Jarvis** on your Desktop + Start menu (and startup if you say y).
   No Python? It opens the download page: install 3.12, tick **Add to PATH**, run install.bat again.
3. First launch downloads the voice models, give it a minute.

## Open it

Double-click **Jarvis** on the Desktop / Start menu (or pin it to the taskbar).
It starts Ollama by itself. Tray icon (bottom-right, by the clock): click = show/hide orb,
right-click = Talk, Mute, Today's plan, Settings, Log, Quit.
Something broken? Tray → Log, send it to Claude.
Testing without voice: `python jarvis.py --text` in a terminal.

## Brain

- Simple commands (open, volume, media, lock...) run instantly with no AI.
- Everything else goes to **Claude** through your Pro plan (needs VPN; uses your Pro limits).
  Set it up once: double-click **setup_claude.bat** and log in.
- If Claude fails (VPN off, limits hit, not set up) Jarvis falls back to the local Ollama model.
- Want local only? config.json → `"brain": "local"`. Faster Claude? `"claude_model": "haiku"`.

## Email (Gmail)

1. Turn on 2-Step Verification on your Google account.
2. Go to myaccount.google.com/apppasswords, make one called "Jarvis", copy the 16 letters.
3. Tray → Settings → fill in `"email": {"address": "you@gmail.com", "app_password": "xxxx xxxx xxxx xxxx"}` → save → restart Jarvis.
Jarvis only reads (never sends or deletes). Your password stays in your local config.json, never on GitHub.

## When your PC starts

Jarvis opens your startup list, then tells you homework/tasks due, today's schedule and plan, reminders,
important emails, weather and any Codeforces round coming up (at most once every 3 hours).
- "Open the Purdue portal on startup" / "open github.com/... on startup" / "stop opening Discord on startup"
- "What opens on startup?"
- Any time: "brief me" / "what's my day look like".
- Homework: "add physics homework, questions 1 to 12, due Friday".

## On your phone

Tray → **Phone link (QR)** → scan with your iPhone camera (same Wi-Fi) → Share → **Add to Home Screen**.
Type or use keyboard dictation; tick "say it out loud on the PC" if you want. Keep the link private.

## Memory

Jarvis remembers facts you tell it (with dates) and logs every chat. Ask "what did I ask yesterday?" or
"what did you say about Purdue?". "Forget X" removes a fact.

## PC powers

"Switch to Chrome", "minimize Discord", "snap VS Code left", "show desktop", "what's open",
"find my Purdue essay" → "open the first one", "run my code" (runs your newest .py/.cpp with the test input
on your clipboard; set `"cp_folder"` in Settings to point it at your CP folder).

## Updates

Jarvis updates itself from github.com/gleb1707/jarvis every time it starts.
Also: tray → **Check for updates**, or say "Hey Jarvis, update yourself".
Your config.json and data folder (tasks, memory, plans) are never overwritten.

## Using it

- Say **"Hey Jarvis"** → beep → talk. After it answers you have 5 s to keep talking without the wake word.
- **Click the orb** = talk without the wake word. **Drag** to move it. **Right-click** = mute mic / quit.
- The HUD fades to just the orb when idle.
- Instant commands (no AI wait): open X, close X, pause, next, volume up/down/to 30, mute, lock, screenshot, what time is it, contest mode.
- Everything else goes to the brain: questions, "what's this error on my screen?", "remember I have a German exam on Jan 9", tasks, planning, alarms, timers, routines.

## Day planner

- Tell it tasks: "add physics past paper, 2 hours, due tuesday". Then: "plan my day tomorrow".
- It fits tasks around school, German, lunch, baseball and one-off events ("add dentist monday at 4"), most urgent first,
  mixing subjects, with Physics getting longer sessions than Maths. After dinner is free time only.
- Tell it progress: "I did an hour of the physics paper" / "maths homework done".
- At 22:30 it drafts tomorrow's plan by itself if you haven't. It announces each block when it starts.
- Your schedule lives in `config.json` → `schedule`. Edit it there.

## Phone (iPhone)

PC and phone must be on the same Wi-Fi. Find your PC's IP: `ipconfig` → IPv4 (e.g. 192.168.1.50).
When Windows Firewall asks the first time, allow **Private networks**.

**Calendar:** Settings → Calendar → Accounts → Add Account → Other → Add Subscribed Calendar →
`http://192.168.1.50:8765/plan.ics`

**Alarm:** Shortcuts → Automation → New → Time of Day → 23:00, Daily, Run Immediately. Actions:
1. Get Contents of URL → `http://192.168.1.50:8765/alarm`
2. If *Contents of URL* has any value →
3. Create Alarm → time = *Contents of URL*, label "Jarvis"

Default alarm is your wake time (08:30 weekdays, 09:30 weekends). "Set my alarm for 7:15 tomorrow" or "no alarm saturday" changes it.

## Tuning (config.json)

- Doesn't hear "Hey Jarvis" → `wake_sensitivity` 0.35. Random triggers → 0.65.
- Cuts you off → `silence_seconds` 1.3. Never stops listening → raise `mic_threshold` to 0.02.
- Slow speech recognition → `whisper_model`: `base`. Speaking Russian → `language`: `""`.
- Too slow overall → `model`: `qwen3-vl:4b-instruct` (dumber, about 2x faster).
- No internet → voice switches to the offline Windows voice automatically.
- Add routines/sites/app aliases in config. Apps are found automatically from the Start menu.
- Your data (tasks, memory, plans) is in the `data` folder.
