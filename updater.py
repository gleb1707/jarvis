import os, io, sys, json, zipfile, subprocess
import requests

ROOT = os.path.dirname(os.path.abspath(__file__))
KEEP = ("config.json", "jarvis.log")
VER = os.path.join(ROOT, "data", "version.txt")


def cfg():
    with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def merge(mine, new):
    for k, v in new.items():
        if k not in mine:
            mine[k] = v
        elif isinstance(v, dict) and isinstance(mine[k], dict):
            merge(mine[k], v)
    return mine


def latest(repo):
    # git's own endpoint: no API rate limit, works through shared VPN addresses
    try:
        r = requests.get(f"https://github.com/{repo}.git/info/refs?service=git-upload-pack", timeout=8,
                         headers={"User-Agent": "git/2.40"})
        for line in r.content.split(b"\n"):
            if line.rstrip().endswith(b"refs/heads/main"):
                return line.split(b" ")[0][-40:].decode()
    except Exception as e:
        print("update check (git) failed:", e)
    try:
        return requests.get(f"https://api.github.com/repos/{repo}/commits/main", timeout=6).json()["sha"]
    except Exception as e:
        print("update check (api) failed:", e)
    return None


def update():
    repo = cfg().get("update_repo")
    if not repo:
        return False
    sha = latest(repo)
    if not sha:
        return False
    old = open(VER).read().strip() if os.path.exists(VER) else ""
    if sha == old:
        return False
    print("new version found:", sha[:7], "(had", (old or "none")[:7] + ")")
    print("updating to", sha[:7])
    z = zipfile.ZipFile(io.BytesIO(requests.get(f"https://codeload.github.com/{repo}/zip/{sha}", timeout=60).content))
    top = z.namelist()[0].split("/")[0] + "/"
    oldreq = open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read() \
        if os.path.exists(os.path.join(ROOT, "requirements.txt")) else ""
    for n in z.namelist():
        rel = n[len(top):]
        if not rel or n.endswith("/") or rel in KEEP or rel.startswith(("data/", ".git")):
            continue
        p = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(z.read(n))
    try:
        c = merge(cfg(), json.loads(z.read(top + "config.json")))
        with open(os.path.join(ROOT, "config.json"), "w", encoding="utf-8") as f:
            json.dump(c, f, indent=2, ensure_ascii=False)
    except KeyError:
        pass
    if open(os.path.join(ROOT, "requirements.txt"), encoding="utf-8").read() != oldreq:
        py = sys.executable.replace("pythonw.exe", "python.exe")
        subprocess.run([py, "-m", "pip", "install", "-q", "-r", os.path.join(ROOT, "requirements.txt")],
                       creationflags=0x08000000 if os.name == "nt" else 0)
    os.makedirs(os.path.dirname(VER), exist_ok=True)
    with open(VER, "w") as f:
        f.write(sha)
    return True


def restart():
    subprocess.Popen([sys.executable, os.path.join(ROOT, "jarvis.py"), "--restarted"], cwd=ROOT)
    os._exit(0)
