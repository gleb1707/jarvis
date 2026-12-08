import json, os, difflib, datetime as dt

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
os.makedirs(os.path.join(DATA, "plans"), exist_ok=True)
CFG = {}
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def init(cfg):
    global CFG
    CFG = cfg


def load(name, default):
    p = os.path.join(DATA, name)
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return default


def save(name, x):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(x, f, indent=1, ensure_ascii=False)


def tm(s):
    h, m = s.strip().split(":")
    return int(h) * 60 + int(m)


def hm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def nice(d):
    return d.strftime("%a %d %b").replace(" 0", " ")


def day(s="", today=None):
    today = today or dt.date.today()
    s = (s or "today").lower().strip().replace("next ", "").replace("this ", "").replace("on ", "")
    if s in ("today", "tonight", "now"):
        return today
    if s == "tomorrow":
        return today + dt.timedelta(1)
    if s == "day after tomorrow":
        return today + dt.timedelta(2)
    for i, n in enumerate(DAYS):
        if s.startswith(n):
            return today + dt.timedelta((i - today.weekday()) % 7)
    try:
        return dt.date.fromisoformat(s[:10])
    except ValueError:
        pass
    for f in ("%d %b", "%b %d", "%d %B", "%B %d", "%d.%m"):
        try:
            d = dt.datetime.strptime(s.replace(",", ""), f).date().replace(year=today.year)
            return d if d >= today else d.replace(year=today.year + 1)
        except ValueError:
            pass
    raise ValueError(f"can't understand the date '{s}'")


def num(x, default=0):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return default


def subject_of(title):
    t = title.lower()
    for k in sorted(CFG["schedule"]["session_max"], key=len, reverse=True):
        if k != "default" and k in t:
            return k
    return ""


def find(items, title):
    names = [x["title"].lower() for x in items]
    t = title.lower().strip()
    for i, n in enumerate(names):
        if n == t:
            return items[i]
    for i, n in enumerate(names):
        if t in n or n in t:
            return items[i]
    m = difflib.get_close_matches(t, names, 1, 0.5)
    return items[names.index(m[0])] if m else None


# ---------- tasks ----------

def add_task(title, minutes=60, due="", subject=""):
    tasks = load("tasks.json", [])
    mins = num(minutes, 60) or 60
    d = str(day(due)) if due else ""
    tasks.append({"title": title, "minutes": mins, "left": mins, "due": d,
                  "subject": (subject or subject_of(title)).lower(), "done": False})
    save("tasks.json", tasks)
    return f"Added {title}, {mins} minutes" + (f", due {nice(day(d))}." if d else ".")


def pending():
    return [t for t in load("tasks.json", []) if not t["done"]]


def list_tasks():
    p = sorted(pending(), key=lambda t: t["due"] or "9999")
    if not p:
        return "No tasks left."
    return f"{len(p)} tasks: " + "; ".join(
        f"{t['title']} ({t['left']} min" + (f", due {nice(day(t['due']))})" if t["due"] else ")") for t in p)


def done_task(title, minutes=0):
    tasks = load("tasks.json", [])
    t = find([x for x in tasks if not x["done"]], title)
    if not t:
        return f"No task like {title}."
    m = num(minutes)
    if 0 < m < t["left"]:
        t["left"] -= m
        msg = f"Logged {m} minutes on {t['title']}, {t['left']} left."
    else:
        t["done"] = True
        msg = f"Marked {t['title']} done."
    save("tasks.json", tasks)
    return msg


def remove_task(title):
    tasks = load("tasks.json", [])
    t = find(tasks, title)
    if not t:
        return f"No task like {title}."
    tasks.remove(t)
    save("tasks.json", tasks)
    return f"Removed {t['title']}."


# ---------- events & alarms ----------

def add_event(title, day_="today", start="", end=""):
    d = day(day_)
    a, b = tm(start), tm(end) if end else tm(start) + 60
    ev = load("events.json", [])
    ev.append({"title": title, "date": str(d), "start": hm(a), "end": hm(b)})
    save("events.json", ev)
    return f"Added {title} on {nice(d)}, {hm(a)} to {hm(b)}."


def remove_event(title, day_=""):
    ev = load("events.json", [])
    pool = [e for e in ev if not day_ or e["date"] == str(day(day_))]
    e = find(pool, title)
    if not e:
        return f"No event like {title}."
    ev.remove(e)
    save("events.json", ev)
    return f"Removed {e['title']} on {nice(day(e['date']))}."


def wake(d):
    al = load("alarms.json", {})
    if str(d) in al:
        return al[str(d)]
    w = CFG["schedule"]["wake"]
    return w["weekend"] if d.weekday() >= 5 else w["weekday"]


def set_alarm(time="", day_="tomorrow"):
    d = day(day_)
    al = load("alarms.json", {})
    t = (time or "").strip().lower()
    if t in ("off", "none", "no", ""):
        al[str(d)] = ""
        save("alarms.json", al)
        return f"No alarm on {nice(d)}."
    t = t.replace(".", ":").replace(" am", "").replace("am", "")
    pm = "pm" in t
    t = t.replace("pm", "").strip()
    if ":" not in t:
        t += ":00"
    m = tm(t) + (720 if pm and tm(t) < 720 else 0)
    al[str(d)] = hm(m)
    save("alarms.json", al)
    return f"Alarm set for {hm(m)} on {nice(d)}."


def next_alarm(now=None):
    now = now or dt.datetime.now()
    d = now.date() if now.hour < 4 else now.date() + dt.timedelta(1)
    return wake(d)


# ---------- planning ----------

def fixed(d):
    out = []
    dn = DAYS[d.weekday()]
    for f in CFG["schedule"]["fixed"]:
        if dn in f["days"] or "all" in f["days"]:
            out.append((tm(f["start"]), tm(f["end"]), f["title"], "fixed"))
    for e in load("events.json", []):
        if e["date"] == str(d):
            out.append((tm(e["start"]), tm(e["end"]), e["title"], "event"))
    return sorted(out)


def gaps(a, b, blocks):
    out, t = [], a
    for s, e, *_ in sorted(blocks):
        if s > t:
            out.append((t, min(s, b)))
        t = max(t, e)
        if t >= b:
            break
    if t < b:
        out.append((t, b))
    return [(x, y) for x, y in out if y > x]


def plan_day(day_="today", now=None):
    now = now or dt.datetime.now()
    d = day(day_, now.date())
    sc = CFG["schedule"]
    w = wake(d) or (sc["wake"]["weekend"] if d.weekday() >= 5 else sc["wake"]["weekday"])
    start = tm(w) + sc["ready_minutes"]
    if d == now.date():
        start = max(start, (now.hour * 60 + now.minute + 14) // 5 * 5)
    dinner = tm(sc["dinner"])
    end = dinner
    blocks = fixed(d)
    brk, mn = sc["break"], sc["min_session"]
    smax = sc["session_max"]

    tasks = sorted(pending(), key=lambda t: t["due"] or "9999")
    left = [t["left"] for t in tasks]
    study, last, k = [], -1, 0
    for a, b in gaps(start, end, blocks):
        t = a
        while b - t >= mn and any(left):
            pick = -1
            for j in range(len(tasks)):
                i = (k + j) % len(tasks)
                if left[i] > 0 and (i != last or sum(1 for x in left if x > 0) == 1):
                    pick = i
                    break
            if pick < 0:
                break
            cap = smax.get(tasks[pick]["subject"], smax["default"])
            n = min(left[pick], cap, b - t)
            if n < mn and left[pick] > n:
                break
            study.append((t, t + n, tasks[pick]["title"], "study"))
            left[pick] -= n
            last, k = pick, pick + 1
            t += n + brk

    items = blocks + study + [(dinner, dinner + sc["dinner_minutes"], "Dinner", "fixed")]
    bed = tm(sc["bed"])
    for a, b in gaps(dinner + sc["dinner_minutes"], bed, blocks):
        if b - a >= 30:
            items.append((a, b, sc["after_dinner"], "free"))
    items = sorted(x for x in items if x[1] > start - 120 or x[2] == "Dinner")
    plan = [{"start": hm(a), "end": hm(b), "title": ti, "kind": kd} for a, b, ti, kd in items]
    save(f"plans/{d}.json", plan)

    al = load("alarms.json", {})
    if str(d) not in al and d > now.date():
        al[str(d)] = w
        save("alarms.json", al)

    parts = [f"Plan for {nice(d)}, wake {w}"]
    s = "; ".join(f"{p['start']}-{p['end']} {p['title']}" for p in plan if p["kind"] in ("study", "event"))
    parts.append(s or "no free study time")
    miss = [f"{t['title']} ({x} min)" for t, x in zip(tasks, left) if x > 0]
    if miss:
        parts.append("Didn't fit: " + ", ".join(miss))
    if not tasks:
        parts.append("No tasks to schedule")
    return ". ".join(parts) + "."


def show_plan(day_="today"):
    d = day(day_)
    p = load(f"plans/{d}.json", None)
    if p is None:
        return f"No plan for {nice(d)} yet."
    return f"{nice(d)}: " + "; ".join(f"{x['start']} {x['title']}" for x in p)


def now_next(now=None):
    now = now or dt.datetime.now()
    m = now.hour * 60 + now.minute
    for x in load(f"plans/{now.date()}.json", []):
        if tm(x["end"]) > m:
            tag = "NOW" if tm(x["start"]) <= m else "NEXT"
            return f"{tag} · {x['start']} {x['title']}"
    return ""


def starting(now=None):
    now = now or dt.datetime.now()
    m = now.strftime("%H:%M")
    return [x["title"] for x in load(f"plans/{now.date()}.json", [])
            if x["start"] == m and x["kind"] in ("study", "event", "free")]


def ics():
    today = dt.date.today()
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Jarvis//EN", "X-WR-CALNAME:Jarvis", "X-PUBLISHED-TTL:PT15M"]
    for i in range(-2, 8):
        d = today + dt.timedelta(i)
        for n, x in enumerate(load(f"plans/{d}.json", [])):
            s = d.strftime("%Y%m%d") + "T" + x["start"].replace(":", "") + "00"
            e = d.strftime("%Y%m%d") + "T" + x["end"].replace(":", "") + "00"
            lines += ["BEGIN:VEVENT", f"UID:{d}-{n}@jarvis", f"DTSTAMP:{s}", f"DTSTART:{s}", f"DTEND:{e}",
                      f"SUMMARY:{x['title']}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
