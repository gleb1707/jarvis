import os, shutil, subprocess

exe = shutil.which("claude") or os.path.expanduser(r"~\.local\bin\claude.exe")
if not os.path.exists(exe) and not shutil.which("claude"):
    print("Installing Claude Code (keep your VPN on)...")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                    "irm https://claude.ai/install.ps1 | iex"])
    exe = shutil.which("claude") or os.path.expanduser(r"~\.local\bin\claude.exe")
if not os.path.exists(exe) and not shutil.which("claude"):
    input("Couldn't install Claude Code. Screenshot this for Claude. Press Enter.")
    raise SystemExit
print("\nClaude will open now. Log in with your Claude Pro account (it opens the browser).")
print("When you see the chat prompt, type /exit and press Enter.\n")
input("Press Enter to continue...")
subprocess.run([exe], cwd=os.path.expanduser("~"))
r = subprocess.run([exe, "-p", "--output-format", "json"], input="Reply with just: ok",
                   capture_output=True, text=True, encoding="utf-8", timeout=120)
print("\nWorks! Jarvis now uses Claude." if '"is_error":false' in r.stdout.replace(" ", "")
      else "\nSomething's off:\n" + (r.stdout or r.stderr)[:400])
input("Press Enter to close.")
