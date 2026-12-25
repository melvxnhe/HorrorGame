"""bldg_lab.py - the house lab: buildings of the town in the light and the materials of the game, without Unity, in seconds per picture.

It builds the chosen houses with the real generator (buildings.py of this worktree, or another version), puts them into the committed town, and draws them with the game's own shaders
in software OpenGL; the baked light is traced per picture. How to use it, and what it shows wrongly: Design/AssetQuality/buildings/LAB.md. Parts: ../lab/.

  bldg_lab.py --ids=b_origin_cream3 --time=day,evening            all automatic cameras of one house
  bldg_lab.py --family=F3 --time=day                              the roofs, a sheet of prepared cameras
  bldg_lab.py --view=st_start,spawn_origin --time=evening --filter --engine       the engine's cameras, with the engine's picture beside them
  bldg_lab.py --family=F4 --pair=base --blind=7                   old and new side by side, shuffled, the key in another file
Run it with the Blender python: /home/user/bpyvenv/bin/python Tools/world/blender/bldg_lab.py ..."""
import argparse
import fcntl
import glob
import json
import os
import re
import sys
import time

T0 = time.time(); HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(HERE, "..", "lab"); sys.path.insert(0, os.path.abspath(LAB)); BQ = os.environ.get("BQ_HOME", "/home/user/bq")


def arguments():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a = p.add_argument
    g = p.add_argument_group("what"); a = g.add_argument
    a("--ids", help="building ids, comma separated"); a("--types", help="layout types (A,C,D ...): the first --limit (6) core houses of each"); a("--near", help="x,z,r: core houses round a place, the nearest first"); a("--limit", type=int)
    a("--family", help="F1..F9 or all: prepared houses and cameras (../lab/families.py)"); a("--view", help="names of engine views (st_start, spawn_origin ...); --view=? lists them"); a("--cam", action="append", default=[], help="x,y,z,yaw,pitch[,fov]: metres, yaw from north to east, pitch + = down; may be repeated")
    a("--shots", default="auto", help="for houses: front,quarter,walk,back,side,roofedge,door,window,eaves,base,fittings,balcony or a set: auto wide close street"); a("--same-as", help="shots.json of an earlier run: exactly its cameras")
    g = p.add_argument_group("how"); a = g.add_argument
    a("--time", default="day", help="day,evening,night or all"); a("--module-dir", help="another version of the generator: a folder with buildings.py, a worktree, a --freeze name, git:<commit>")
    a("--fbx", action="store_true", help="everything from the FBX files as they lie in the repository (both versions of a --pair), nothing fresh from the generator"); a("--fresh", type=float, default=45.0, help="with --view / --cam: houses nearer than this come fresh from the generator"); a("--no-context", action="store_true", help="the house alone on a bare ground")
    a("--filter", action="store_true", help="the game's filter (grain, smear, gain)"); a("--both", action="store_true", help="clean and filtered"); a("--clay", action="store_true", help="forms only"); a("--texel", action="store_true", help="texels per metre in colours, a line every metre"); a("--checker", action="store_true", help="the same with fields of 64 texels"); a("--wire", action="store_true")
    a("--pair", help="another version beside this one (see --module-dir): left the other, right this one"); a("--blind", type=int, help="with --pair: shuffled as A and B, the key goes into key/"); a("--engine", action="store_true", help="the engine's own picture beside each view that has one (use with --filter)")
    a("--closed", action="store_true", help="night: the café closed (else open, its lamps turned down)")
    a("--sharp", action="store_true", help="light as fine as the picture instead of the 0.4 m texels of the game's lightmaps"); a("--res", default="960x540"); a("--draft", action="store_true", help="half size, fewer samples"); a("--threads", type=int, default=2); a("--tex", type=int, default=2048, help="largest picture size loaded")
    g = p.add_argument_group("where"); a = g.add_argument
    a("--out", help="folder; default <BQ_HOME>/out/<name of the worktree>/lab"); a("--name", default="", help="put before every file name"); a("--sheet-only", action="store_true"); a("--columns", type=int, default=3); a("--no-slot", action="store_true", help="do not wait for one of the three slots of the machine"); a("--freeze", help="keep a copy of today's generator and pictures under this name, for --pair"); a("--resume", action="store_true", help="leave out pictures that are in the folder already"); a("--part", help="k/n: only the k-th of n parts of the cameras, for several processes"); a("--timing", action="store_true")
    return p.parse_args()


def polite():
    """The rank of this process. Somebody waits for these pictures, and at most three run at a time: rank 0. At nice 10 (slot.sh) a picture of 8 s of work took 48 s beside six busy programs.
    LAB_NICE=10 for work nobody waits for."""
    try:
        os.setpriority(os.PRIO_PROCESS, 0, int(os.environ.get("LAB_NICE", 0)))
    except OSError:         # not allowed to go back up
        pass


def take_slot():
    """One of the machine's three places for heavy work (locks/slot1..3, shared with slot.sh). Does nothing when a slot.sh above us holds one already."""
    d = os.path.join(BQ, "locks"); os.makedirs(d, exist_ok=True)
    for f in os.listdir("/proc/self/fd"):
        try:
            if os.path.dirname(os.readlink("/proc/self/fd/" + f)) == d:
                polite(); return None
        except OSError:
            pass
    polite(); t = time.time(); told = False
    while True:
        for i in (1, 2, 3):
            h = open(os.path.join(d, "slot%d" % i), "a")
            try:
                fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB); return h
            except OSError:
                h.close()
        if time.time() - t > 3 and not told:
            print("[lab] waiting for a slot ...", file=sys.stderr, flush=True); told = True
        time.sleep(0.3)


# ------------------------------------------------------------------------------------------------ sheets
def font(n):
    from PIL import ImageFont
    return ImageFont.load_default(n)


def sheet(rows, title, path, columns, width=640):
    """rows: [(label, uint8 picture)] -> one labelled PNG. Pictures keep their shape."""
    from PIL import Image, ImageDraw
    if not rows:
        return
    H = max(round(a.shape[0] * width / a.shape[1]) for _, a in rows); bar = 22; n = min(columns, len(rows)); m = (len(rows) + n - 1) // n; im = Image.new("RGB", (n * width + (n + 1) * 4, 34 + m * (H + bar + 4)), (30, 30, 32)); d = ImageDraw.Draw(im); d.text((8, 8), title, fill=(235, 235, 235), font=font(16))
    for k, (label, a) in enumerate(rows):
        x, y = 4 + (k % n) * (width + 4), 34 + (k // n) * (H + bar + 4); t = Image.fromarray(a); t = t.resize((width, round(a.shape[0] * width / a.shape[1])), Image.LANCZOS) if a.shape[1] != width else t; im.paste(t, (x, y)); d.text((x + 4, y + H + 3), label[:int(width / 6.3)], fill=(210, 210, 200), font=font(13))
    im.save(path); print(path)


def beside(a, b, la, lb):
    from PIL import Image, ImageDraw
    import numpy as np
    w = np.full((max(a.shape[0], b.shape[0]) + 20, a.shape[1] + b.shape[1] + 4, 3), 30, np.uint8); w[20:20 + a.shape[0], :a.shape[1]] = a; w[20:20 + b.shape[0], a.shape[1] + 4:] = b; im = Image.fromarray(w); d = ImageDraw.Draw(im); d.text((6, 2), la, fill=(255, 255, 255), font=font(14)); d.text((a.shape[1] + 10, 2), lb, fill=(255, 255, 255), font=font(14)); return np.asarray(im)


# ------------------------------------------------------------------------------------------------ main
def main():
    A = arguments()
    if A.freeze:
        import versions
        versions.freeze(A.freeze); return
    slot = None if A.no_slot else take_slot(); waited = time.time() - T0      # noqa: F841  (the lock lives as long as `slot`)
    os.environ["LP_NUM_THREADS"] = str(A.threads); os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = str(A.threads)
    import numpy as np
    import materials, scene, shots, versions       # noqa: E401
    if A.closed:
        scene.CAFE["night"] = "night"
    log = scene.log; times = ["day", "evening", "night"] if A.time == "all" else A.time.split(","); town = scene.Town(); by = town.by_id; views = shots.engine_views() if A.view or A.engine or A.family else {}
    if A.view == "?":
        print("\n".join("%-22s %s" % (n, " ".join(t + ("*" if v[1] else "") for t, v in sorted(d.items()))) for n, d in sorted(views.items()))); print("* = with a picture of the engine"); return
    main_v = None if A.fbx and not A.module_dir else versions.Version(A.module_dir); other = versions.Version(A.pair) if A.pair else None
    # ---- which houses, which cameras
    want = []; todo = []       # want: [(id, [shots])], todo: Shots with fixed cameras
    if A.ids:
        want += [(i, None) for i in A.ids.split(",")]
    if A.types:
        for t in A.types.split(","):
            want += [(b["id"], None) for b in town.layout["buildings"] if b["type"] == t and b["zone"] == "core"][:A.limit or 6]
    if A.near:
        x, z, r = map(float, A.near.split(",")); want += [(b["id"], None) for b in sorted(town.layout["buildings"], key=lambda b: (b["center"][0] - x) ** 2 + (b["center"][1] - z) ** 2) if b["zone"] == "core" and (b["center"][0] - x) ** 2 + (b["center"][1] - z) ** 2 < r * r][:A.limit]
    fam = ""
    if A.family:
        from families import FAMILIES
        names = sorted(FAMILIES) if A.family == "all" else A.family.upper().split(","); fam = " + ".join(names)
        for n in names:
            f = FAMILIES[n]; fam = "%s %s" % (n, f["title"]) if len(names) == 1 else fam; want += [(i, s.split(",")) for i, s in f["houses"]]
            for v in f.get("views", []):
                todo.append(("view", v))
            for k, c in enumerate(f.get("cams", [])):
                todo.append(("cam", shots.Shot(c[0], c[1], id=None)))
    missing = [i for i, _ in want if i not in by]
    if missing:
        raise SystemExit("not in the layout: " + ", ".join(missing) + ("  similar: " + ", ".join(sorted(i for i in by if any(m[:7] in i for m in missing))[:12])))
    for v in (A.view or "").split(",") if A.view else []:
        todo.append(("view", v))
    for k, c in enumerate(A.cam):
        q = [float(x) for x in c.split(",")]; todo.append(("cam", shots.Shot("cam%d" % (k + 1), (*q[:5], q[5] if len(q) > 5 else 60.0))))
    todo = [t for t in todo]; fixed = []
    for kind, v in todo:
        if kind == "cam":
            fixed.append(v); continue
        if v not in views:
            raise SystemExit("no view %s; --view=? lists them" % v)
        for t in times:
            c = views[v].get(t) or next(iter(views[v].values())); fixed.append(shots.Shot(v, c[0], time=t, engine=views[v].get(t, (0, None))[1]))
    if A.same_as:
        with open(A.same_as) as f:
            for d in json.load(f)["shots"]:
                if d.get("time") in (None, *times):
                    fixed.append(shots.Shot(d["name"], d["cam"], d.get("note", ""), d.get("near", 0.08), d.get("id"), d.get("time"), d.get("engine") or (views.get(d["name"], {}).get(times[0], (0, None))[1] if len(times) == 1 and not d.get("id") else None)))
    if not want and not fixed:
        raise SystemExit("nothing chosen: --ids, --types, --near, --family, --view, --cam or --same-as")
    names = [q for n in A.shots.split(",") for q in shots.SETS.get(n, (n,))]; bad = [n for n in names if n not in shots.ALL]
    if bad:
        raise SystemExit("unknown shots: %s; known: %s" % (", ".join(bad), ", ".join(shots.ALL)))
    log("start %.1f s%s" % (time.time() - T0, " (%.0f s of it waiting for a slot)" % waited if waited > 1 else "")); ids = [i for i, _ in want]; core = {b["id"] for b in town.layout["buildings"]}
    if A.no_context:
        town.rects = tuple([x[[town.ids.index(i) for i in ids]] if not isinstance(x, list) else ids for x in town.rects]); L = dict(town.layout)
    else:
        L = town.layout

    def ground(cs):
        q = np.array([[c[0], c[2]] for c in cs]); lo, hi = q.min(0) - 60, q.max(0) + 60; v = np.zeros(6, scene.VTX); p = [(lo[0], -0.01, lo[1]), (lo[0], -0.01, hi[1]), (hi[0], -0.01, hi[1]), (lo[0], -0.01, lo[1]), (hi[0], -0.01, hi[1]), (hi[0], -0.01, lo[1])]
        v["p"] = p; v["n"][:, 1] = 127; v["t"] = v["p"][:, [0, 2]]; v["c"] = 255; return scene.Soup(v, np.zeros(2, np.uint16), np.zeros(2, np.int32), ["IW_Bldg_ConcretePad"], ["lab_ground"])

    towns = {}

    def town_of(ver):
        """The town of a version: its own FBX files when it has some (a worktree, a commit), else this worktree's."""
        r = ver.repo if ver and glob.glob(os.path.join(ver.repo, "Assets/Iwatsuki/Art/World/*.fbx")) and not A.no_context else scene.REPO
        if r not in towns:
            towns[r] = town if r == scene.REPO else scene.Town(r)
        return towns[r]

    def houses(ver, need):
        """The houses `need` from a version of the generator, or from its FBX files."""
        if A.fbx:
            parts = []; T = town_of(ver)
            for n in T.chunks:
                if n.startswith("Bldg_"):
                    s = T.load(os.path.join(T.world, n + ".fbx")); k = np.nonzero(np.isin(s.bld, [town.ids.index(i) for i in need]))[0]; parts += [s.take(k)] if len(k) else []
            return scene.Soup.join(parts)
        return ver.soup([i for i in need if by[i]["type"] != "cafe"])
    plan = []       # [Shot]
    if want:
        t = time.time()
        for i, names_i in want:
            b = by[i]; c = b["center"]; one = houses(main_v, [i]); near = ground([(c[0], 0, c[1])]) if A.no_context else town.assemble([(c[0], 2, c[1], 0, 0, 1)], None, [i], near=36, reach=0.0); q = scene.Soup.join([one, near])
            m = np.nonzero(~np.array([bool(re.search("Wires|Weeds", o)) for o in q.objs])[q.obj])[0]; q = q.take(m); tr = scene.Tracer(q, solid(scene, len(q.mats)), np.zeros(1, np.uint8), A.threads); h = shots.House(b, one, tr, town)
            plan += h.shots([z for n in names_i for z in shots.SETS.get(n, (n,))] if names_i else names); tr.close()
        log("cameras for %d houses (%.1f s)" % (len(want), time.time() - t))
    plan += fixed
    if A.part:
        k, n = (int(x) for x in A.part.split("/")); plan = plan[len(plan) * (k - 1) // n:len(plan) * k // n]
    res = tuple(int(x) for x in A.res.split("x")); res = (res[0] // 2 // 2 * 2, res[1] // 2 // 2 * 2) if A.draft else (res[0] // 2 * 2, res[1] // 2 * 2)
    out = A.out or os.path.join(BQ, "out", os.path.basename(scene.REPO), "lab"); os.makedirs(out, exist_ok=True); mode = next((m for m in ("clay", "texel", "checker", "wire") if getattr(A, m)), "")
    named = lambda s, t: "%s%s_%s" % (A.name, "%s_%s" % (s.id, s.name) if s.id else s.name, t) + ("_" + mode if mode else "")
    there = lambda s, t: A.resume and all(os.path.exists(os.path.join(out, named(s, t) + e + ".png")) for e in ([""] if not A.filter or A.both else []) + (["_f"] if A.filter or A.both else []))
    with open(os.path.join(out, A.name + ("part%s_" % A.part.split("/")[0] if A.part else "") + "shots.json"), "w") as f:
        json.dump({"command": sys.argv[1:], "shots": [dict(name=s.name, id=s.id, cam=s.cam, near=s.near, note=s.note, time=s.time, engine=s.engine) for s in plan]}, f, indent=1)
    # ---- pictures: places close together share a scene
    import gl, post       # noqa: E401
    from PIL import Image
    G = gl.Context(A.threads, 1 if A.draft else 4); groups = []; rng = np.random.default_rng(A.blind or 0); key = {}; done = {t: [] for t in times}; first = None; count = 0; clock = {}
    for s in plan:
        p = np.array([s.cam[0], s.cam[2]]); g = next((g for g in groups if any(np.hypot(*(p - q)) < 40 for q in g[0]) or len(g[0]) < (1 if other else 2)), None)
        if g is None:
            g = ([], []); groups.append(g)
        if not any(np.hypot(*(p - q)) < 40 for q in g[0]):
            g[0].append(p)
        g[1].append(s)
    vers = [main_v] + ([other] if other else []); C2 = np.array([b["center"] for b in town.layout["buildings"]]); B2 = town.layout["buildings"]
    for places, ss in groups:
        ss = [s for s in ss if any(s.time in (None, t) and not there(s, t) for t in times)]
        if not ss:
            continue
        cams = [s.cam for s in ss]; need = {s.id for s in ss if s.id}
        if not A.fbx and A.fresh > 0 and not A.no_context:
            for s in ss:
                if not s.id or other:
                    d = np.hypot(C2[:, 0] - s.cam[0], C2[:, 1] - s.cam[2]); need |= {B2[k]["id"] for k in np.nonzero(d < A.fresh)[0] if B2[k]["zone"] == "core" and B2[k]["type"] != "cafe"}
        need = sorted(need); soups = []
        for v in vers:
            new = houses(v, need) if need and (A.no_context or not A.fbx) else None
            soups.append((v, scene.Soup.join([new, ground(cams)]) if A.no_context else town_of(v).assemble(cams, new, need if new is not None else [])))
        for t in times:
            pics = {}
            for k, (v, q) in enumerate(soups):
                mine = [s for s in ss if s.time in (None, t) and not there(s, t)]
                if not mine:
                    continue
                reg = materials.Registry(v.repo if v else scene.REPO, v.materials if v else None, v.parts if v else None, v.ports if v else None); S = gl.Scene(G, scene.at_time(q, t), reg, t, L, [s.cam for s in mine], mode, A.tex, 0.5 if A.draft else 1.0, texel=0.0 if A.sharp else 0.4)
                for s in mine:
                    t1 = time.time(); a = S.picture(s.cam, res, clock, s.near); pics[(id(s), k)] = (post.clean(a, t) if not (mode in ("texel", "checker")) else (np.clip(a, 0, 1) * 255).astype(np.uint8), post.filtered(a, t) if (A.filter or A.both) and mode not in ("texel", "checker") else None); count += 1
                    if first is None:
                        first = time.time() - T0 - waited; log("first picture after %.1f s" % first)
                S.close()
            for s in ss:
                if (id(s), 0) not in pics:
                    continue
                name = named(s, t); label = "%s  %s  %s  %.1f,%.2f,%.1f,%.0f,%.0f,%.0f  %s" % ("%s (%s)" % (s.id, by[s.id]["type"]) if s.id else s.name, s.name if s.id else "", t, *s.cam, s.note)
                for form, on in ((0, not A.filter or A.both), (1, A.filter or A.both)):
                    a = pics[(id(s), 0)][form]
                    if not on or a is None:
                        continue
                    if other:
                        b = pics[(id(s), 1)][form]; old, new = other.name, main_v.name if main_v else "worktree"
                        if A.blind is not None:
                            swap = bool(rng.integers(2)); key[name] = {"A": new if swap else old, "B": old if swap else new}; a = beside(a, b, "A", "B") if swap else beside(b, a, "A", "B")
                        else:
                            a = beside(b, a, old, new)
                    elif A.engine and not s.engine:
                        a = beside(np.full_like(a, 45), a, "no picture of the engine", "lab")
                    elif A.engine:
                        e = np.asarray(Image.open(s.engine).convert("RGB").resize(res) if res != (960, 540) else Image.open(s.engine).convert("RGB")); W = np.array([0.299, 0.587, 0.114]); a = beside(e, a, "engine, mean %.1f" % (e.mean((0, 1)) @ W), "lab, mean %.1f" % (a.mean((0, 1)) @ W))
                    if not A.sheet_only:
                        q = os.path.join(out, name + ("_f" if form else "")); Image.fromarray(a).save(q + ".tmp%d.png" % os.getpid()); os.replace(q + ".tmp%d.png" % os.getpid(), q + ".png")
                    done[t].append((label, a, form))
        for _, q in soups:
            if getattr(q, "vbo", None):
                q.vbo.release()
    for t in times:
        for form in (0, 1):
            r = [(l, a) for l, a, f in done[t] if f == form]; wide = bool(other) or (A.engine and any(s.engine for s in plan)); title = "  ".join(x for x in (fam or "house lab", t, mode, "filter" if form else "", ("A / B, seed %d" % A.blind if A.blind is not None else "%s | %s" % (other.name, main_v.name if main_v else "worktree")) if other else ((main_v.name if main_v else "worktree") + (", FBX" if A.fbx else ""))) if x)
            sheet(r, title, os.path.join(out, "%ssheet_%s%s%s.png" % (A.name, t, "_" + mode if mode else "", "_f" if form else "")), 1 if wide else A.columns, 1280 if wide else 640)
    if key:
        os.makedirs(os.path.join(out, "key"), exist_ok=True)
        with open(os.path.join(out, "key", "%sblind_%d.json" % (A.name, A.blind)), "w") as f:
            json.dump(key, f, indent=1)
    log("%d pictures in %.1f s (first after %.1f s, then %.1f s each)" % (count, time.time() - T0 - waited, first or 0, (time.time() - T0 - waited - (first or 0)) / max(1, count - 1)))
    if A.timing:
        log({k: round(v, 1) for k, v in clock.items()}, *(l.split()[0] + " %d MB" % (int(l.split()[1]) // 1024) for l in open("/proc/self/status") if l.startswith(("VmHWM", "RssAnon"))))
    sys.stdout.flush(); os._exit(0)        # Blender and Mesa take a second to say goodbye


def solid(scene, n):
    import numpy as np
    m = np.zeros(max(1, n), scene.MAT); m["alpha"] = -1; m["albedo"] = 0.3; return m


if __name__ == "__main__":
    main()
