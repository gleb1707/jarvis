import os, sys, json, time, shutil, subprocess

R = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama")


def run(*a):
    print("\n>", " ".join(a))
    return subprocess.run(a).returncode == 0


def stop(msg):
    print("\n" + msg)
    input("Press Enter to close.")
    sys.exit()


print("===== Jarvis setup =====")
if not run(sys.executable, "-m", "pip", "install", "-r", os.path.join(R, "requirements.txt")):
    stop("Installing Python packages failed. Screenshot this and send it to Claude.")

ol = shutil.which("ollama") or os.path.join(LOCAL, "ollama.exe")
if not os.path.exists(ol) and not shutil.which("ollama"):
    print("\nInstalling Ollama...")
    run("winget", "install", "-e", "--id", "Ollama.Ollama", "--accept-source-agreements", "--accept-package-agreements")
    ol = os.path.join(LOCAL, "ollama.exe")
    if not os.path.exists(ol):
        stop("Couldn't install Ollama. Get it from ollama.com, then run install.bat again.")

subprocess.run(["setx", "OLLAMA_VULKAN", "1"], capture_output=True)
app = os.path.join(LOCAL, "ollama app.exe")
try:
    os.startfile(app) if os.path.exists(app) else subprocess.Popen([ol, "serve"])
except Exception:
    pass
time.sleep(6)

cp = os.path.join(R, "config.json")
with open(cp, encoding="utf-8") as f:
    cfg = json.load(f)
print("\nDownloading the brain (~6 GB, only once)...")
if not run(ol, "pull", cfg["model"]):
    cfg["model"] = "qwen3-vl:8b"
    if not run(ol, "pull", cfg["model"]):
        stop("Model download failed. Check your internet and run install.bat again.")
    with open(cp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

if input("\nUse Claude (your Pro plan) as the smart brain? (y/n): ").strip().lower().startswith("y"):
    subprocess.run([sys.executable, os.path.join(R, "setup_claude.py")])

boot = input("\nStart Jarvis automatically when Windows starts? (y/n): ").strip().lower().startswith("y")
pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
dirs = "[Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs')"
if boot:
    dirs += ",[Environment]::GetFolderPath('Startup')"
ps = (f"$w=New-Object -ComObject WScript.Shell; foreach($d in @({dirs})){{"
      f"$s=$w.CreateShortcut((Join-Path $d 'Jarvis.lnk')); $s.TargetPath='{pyw}'; "
      f"$s.Arguments='\"{os.path.join(R, 'jarvis.py')}\"'; $s.WorkingDirectory='{R}'; "
      f"$s.IconLocation='{os.path.join(R, 'jarvis.ico')}'; $s.Description='Jarvis'; $s.Save()}}")
run("powershell", "-NoProfile", "-Command", ps)

print("\nDone! Jarvis is on your Desktop and in the Start menu. Starting it now...")
subprocess.Popen([pyw, os.path.join(R, "jarvis.py")], cwd=R)
time.sleep(3)
