#!/usr/bin/env python3
"""Do the papers name things that exist? Reads the living documents (DOCS below) and checks what stands in back quotes, in code blocks and in links:
files and folders, C# entry points (Class.Method), options of our own scripts and of batch methods, names of test suites and rebuild steps, DECISIONS rows FR-<n>.
A few numbers that every graphics round turns are compared with the code (numbers() below): change the paper with the code.
  python3 Tools/check_docs.py              exit code 1 when something is not there (a step of verify_all.sh, FR-605; 5 s)
  python3 Tools/check_docs.py --words      also lists single code names that occur in no source file: to read through by hand, no failure (30 s)
  python3 Tools/check_docs.py <file.md>..  these papers instead
Other numbers and sentences are not checked. A line with PLACEHOLDER or with "not written" is left out."""
import functools, glob, json, os, re, subprocess, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = ("CLAUDE.md HANDOVER.md README.md WORLD.md LIGHTING.md HUMAN_TODO.md LOOKLAB.md Tools/README.md Tools/world/README.md Design/FullReview/CLAUDE_MD_PROPOSAL.md "
        "Design/FullReview/PLAN.md Design/FullReview/GRAPHICS_LOOP.md Design/FullReview/graphics/VISUAL_LOG.md Assets/FtfLook/README.md Assets/FtfAudio/README.md").split()
MADE = ("Logs", "Builds", "Library", "Temp", "Captures/perf", "Captures/world/unity", "Captures/menu_town", "Assets/Iwatsuki/Scenes/Lab",      # written by a run,
        "Assets/Iwatsuki/Scenes/Iwatsuki_Night_Open", "Tools/game/render_census_baseline.json")                                                                 # not always there
AWAY = ("/", "~", "$", "%", "http", "-", "..")                                                 # outside the repository, a variable, an option
EXT = r"py|sh|bat|cs|md|json|jsonl|shader|hlsl|png|jpg|fbx|wav|ogg|asset|unity|npz|inputactions|mixer|prefab|exr|hdr"
files = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], capture_output=True, text=True).stdout.split("\n")[:-1]
known = set(files) | {"/".join(f.split("/")[:n]) for f in files for n in range(1, f.count("/") + 1)}
tails = "\n" + "\n".join("/" + k for k in sorted(known)) + "\n"                                # one text: a shortened path (r3/Q1_result.md) is a search for the end of a line
source = [f for f in files if f.endswith((".cs", ".py", ".sh", ".bat", ".shader", ".hlsl", ".asmdef", ".json")) and f.startswith(("Assets/", "Tools/", "Packages/"))
          and os.path.exists(f) and os.path.getsize(f) < 3e6 and not f.startswith("Assets/TextMesh")]
text = functools.lru_cache(None)(lambda f: open(f, encoding="utf-8", errors="replace").read())
code = "\n".join(text(f) for f in source if not f.endswith(".json") and f != "Tools/check_docs.py")
cs = {}
for f in source:
    if f.endswith(".cs"):
        for c in re.findall(r"\b(?:class|struct|enum|interface)\s+(\w+)", text(f)): cs.setdefault(c, []).append(f)
suites = set(re.findall(r'^  "(\w+)\|', text("Tools/test_all.sh"), re.M))
steps = {x for l in re.findall(r"^\w+\|\w+\|(?:run|unity|bake|soft)\|", text("Tools/rebuild_all.sh"), re.M) for x in l.split("|")[:2]}
rows = set(re.findall(r"^\| (FR-\d+) \|", text("DECISIONS.md"), re.M))
bad, words, seen = [], [], 0

def braces(s):
    m = re.search(r"\{([^{}]*,[^{}]*)\}", s)
    return [y for x in m[1].split(",") for y in braces(s[:m.start()] + x.strip() + s[m.end():])] if m else [s]
@functools.lru_cache(None)
def there(p, here):
    p = re.sub(r"<[^>]*>|\.\.\.|…|\$\w+", "*", p).rstrip("/").removeprefix("./")
    if not p.strip("*.") or p.startswith(AWAY) or any(p == m or p.startswith(m + "/") or p.startswith("Scenes/") and m.endswith("/" + p) for m in MADE): return True
    q = os.path.normpath(os.path.join(here, p))
    if "*" in p: return bool(glob.glob(p) or glob.glob(q) or re.search("/" + re.escape(p).replace(r"\*", "[^\n/]*") + "\n", tails))
    return p in known or os.path.exists(p) or os.path.exists(q) or "/" + p + "\n" in tails or "/" not in p and p in code      # a bare name that a script writes or reads
@functools.lru_cache(None)
def member(token):                                                                             # None: no name of ours
    part = [x for x in token.split("(")[0].split(".") if x]
    if len(part) < 2 or any(not re.fullmatch(r"[A-Za-z_]\w*", x) for x in part): return None
    i = next((i for i, x in enumerate(part) if x in cs), None)
    if i is None: return False if len(part) > 2 and part[1] == "EditorTools" else None
    return i + 1 >= len(part) or any(re.search(r"\b%s\b" % part[i + 1], text(f)) for f in cs[part[i]])
def command(line, say):                                                                        # options and names behind a script or a batch method
    for part in re.split(r"&&|;|\|", line.split(" #")[0]):
        m = re.search(r"(?:^|[\s`/])([\w.-]+\.(?:py|sh))\b(.*)", part)
        for f in [x for x in source if x.endswith("/" + m[1])][:1] if m else []:
            for o in re.findall(r"\s(--[a-z][\w-]*)", m[2]):
                if o not in text(f): say(f"{m[1]} has no option {o}")
            names = {"test_all.sh": suites, "rebuild_all.sh": steps}.get(m[1])
            for n in ",".join(re.findall(r"--(?:only|skip|from|to) ([\w,]+)", m[2])).split(",") if names else []:
                if n and n not in names: say(f"{m[1]} knows no '{n}'")
        for o in re.findall(r"(?:^|\s)-((?:iw|rail|veh|ftf|cafe)[A-Z]\w*)", part):
            if o not in code: say(f"no batch method reads -{o}")

for doc in [a for a in sys.argv[1:] if not a.startswith("--")] or DOCS:
    here, fence = os.path.dirname(doc), False
    for no, line in enumerate(text(doc).split("\n"), 1):
        if line.startswith("```"): fence = not fence; continue
        if "PLACEHOLDER" in line or "not written" in line: continue
        say = lambda what: bad.append(f"{doc}:{no}: {what}")
        for r in re.findall(r"\bFR-\d+\b", line):
            if r not in rows: say(f"DECISIONS has no row {r}")
        for target in re.findall(r"\]\(([^)#\s]+)[^)]*\)", line):
            seen += 1
            if not there(target, here): say(f"link to {target}")
        for t in [line.split(" #")[0]] + re.findall(r"`([^`]+)`", line) if fence else re.findall(r"`([^`]+)`", line):
            command(t, say)
            if re.match(r"(?:Tools|Window|GameObject)/[A-Z][\w/]* \w", t) and '"' + t[:12] in code: continue                                                 # a menu of the Editor
            for w in re.sub(r"<[^>]*>", lambda m: m[0].replace(" ", "_"), t.replace("Assets/TextMesh Pro/", "Assets/*/")).split():
                w = re.sub(r":\d[\d-]*$", "", w.replace("\\", "/").lstrip("\"'([`").rstrip("\"',;:)]`."))
                if not w or "=" in w or w.startswith(AWAY + (".",)): continue
                root = re.match(r"(?:Assets|Tools|Design|Captures|docs|Packages|ProjectSettings)/", w)
                if root or not fence and (re.search(r"\.(?:%s)$" % EXT, w) or re.fullmatch(r"[A-Za-z][\w./*{},<>-]*/", w)):
                    seen += 1
                    for p in braces(w):
                        if not there(p, here): say(f"no file {p}")
                    continue
                m = member(w)
                if m is not None: seen += 1
                if m is False: say(f"no such name in the code: {w}")
                if m is None and "--words" in sys.argv and re.fullmatch(r"[A-Za-z_][\w.*]{3,}", w) and re.search(r"[a-z][A-Z]|_|\d|\.", w): words.append((doc, no, w))

def numbers():                                                                                 # what, paper, its text with one group per number, the numbers of the code
    config, station = text("Assets/Iwatsuki/Editor/IwWorldConfig.cs"), text("Assets/Game/Editor/Rail/StationBuilder.cs")
    def n(src, name): return float(re.search(r"\b%s\s*=\s*(-?[\d.]+)" % name, src)[1])
    eve, night = (re.search(r"IwTimeSet %s = new.*?\n        \};" % x, config, re.S)[0] for x in ("Evening", "Night"))
    both = lambda *names: [n(src, x) for x in names for src in (eve, night)]
    num = r"([\d.]*\d)"; pair = num + " / " + num
    lamps = json.loads(text("Assets/Iwatsuki/Layout/iwatsuki_layout.json"))["lamps"]; small = sum(l["id"].startswith("lamp_g2_") for l in lamps)
    cafe = {l["id"]: l for l in json.loads(text("Assets/Game/Content/cafe.json"))["lights"]}
    listed = [l.split("|")[1] for l in re.findall(r'^  "(.*)"$', text("Tools/test_all.sh"), re.M)]
    start, shut = re.search(r"StartClock = (\d+) \* 60 \+ (\d+)", text("Assets/Game/Runtime/Core/SaveData.cs")), re.search(r"ClosesAt = (\d+) \* 60", text("Assets/Game/Runtime/Interaction/CafeHours.cs"))
    glass = json.loads(text("Tools/world/materials/buildings.json")); rim = sorted({v["props"]["_Strength"] for k, v in glass.items() if k.startswith("IW_Window_LitRim_")})
    willow = next(l for l in lamps if l["id"] == "lamp_g2_plaza_willow")
    H, L = "HANDOVER.md", "LIGHTING.md"
    return [
        ("test suites", H, r"# (\d+) suites, and (\d+) long ones", [listed.count("yes"), listed.count("no")]),
        ("start of a new game", H, r"new game starts at \*\*(\d+):(\d+)", [int(start[1]), int(start[2])]), ("the café closes", H, r"lit until \*\*(\d+):00", [int(shut[1])]),
        ("texture limit", H, r"must stay under (\d+) MB", [n(text("Assets/Iwatsuki/Editor/IwMaterialBuilder.cs"), "TextureLimitMb")]),
        ("sky exposure", L, r"\| Sky exposure.*?\| %s[^|]*\| %s[^|]*\| %s" % (num, num, num), [n(config, "Sky%sExposure" % x) for x in ("Dusk", "Night", "Day")]),
        ("sun and moon", L, r"mode, strength, elevation, width \| Baked, %s, %s degrees high, %s wide \| Baked, %s, %s high, %s wide" % ((num,) * 6), [n(x, k) for x in (eve, night) for k in ("skyIntensity", "skyElevation", "skyAngle")]),
        ("glow of the sky", L, r"`SkyGlow`.*?\) x %s.*?\) x %s" % (num, num), both("glowIntensity")),
        ("indirect light", L, r"\| Indirect light x \| %s \| %s" % (num, num), both("indirectIntensity")),
        ("lamps of the layout", L, r"layout has (\d+) lamps .*?: (\d+) street lamps and (\d+) small", [len(lamps), len(lamps) - small, small]),
        ("lamp under the willow", L, r"aimed %s degrees up, intensity %s in the layout" % (num, num), [willow["aim"], willow["intensity"]]),
        ("street-lamp fill", L, r"The fill has %s \(evening\) / %s" % (num, num), both("lampFillScale")),
        ("lamp factors", L, r"Strength factors.*?pole %s, lane %s, security %s, lantern %s, port %s, small %s .*?, park %s" % ((pair,) * 7), both(*(x + "LampScale" for x in "pole lane security lantern port small park".split()))),
        ("what glows", L, r"shop and sign %s, vending %s, phone box %s, porch %s" % ((pair,) * 4), both("shopLight", "vendingLight", "boothLight", "porchLight")),
        ("light round lit windows", L, r"Strength %s of the light in the window" % num, rim),
        ("lightmap page", L, r"Pages of (\d+)", [n(config, "LightmapMaxSize")]),
        ("lamps of the closed café", L, r"two gains: %s, %s and %s .*?sensor %s" % ((num,) * 4), [round(cafe[k]["night"]["intensity"], 2 if k == "mixed_2" else 3) for k in ("mixed_1", "mixed_2", "mixed_3", "cafe_corr_sensor")]),
        ("station platforms", L, r"canopy tubes, %s at 岩槻 and %s at 東岩槻, at night x %s" % (num, num, num), [n(station, k) for k in ("CanopyLightIntensity", "HCanopyLightIntensity", "CanopyNight")]),
    ]
if len(sys.argv) == 1:
    for what, doc, pattern, code_says in numbers():
        m = re.search(pattern, text(doc))
        if m is None: bad.append(f"{doc}: the sentence about '{what}' is gone or has another form (numbers() in Tools/check_docs.py)")
        elif [float(x) for x in m.groups()] != [float(x) for x in code_says]: bad.append(f"{doc}:{text(doc)[:m.start()].count(chr(10)) + 1}: {what}: the paper says {', '.join(m.groups())}; the code {', '.join('%g' % x for x in code_says)}")
        seen += 1
every = "\n".join(text(f) for f in source) if words else ""
for doc, no, w in words:
    if not re.search(r"\b" + re.escape(w.strip("*.")), every): print(f"  word {doc}:{no}: {w}")
for b in bad: print("  " + b)
print(f"check_docs: {seen} names of files, links, entry points and numbers in the papers, {len(bad)} FAIL")
sys.exit(1 if bad else 0)
