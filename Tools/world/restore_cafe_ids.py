#!/usr/bin/env python3
"""Bake links of the generated scenes (finding FR 15-1): check them, or give the café objects their baked file IDs back.

LightingData.asset links every baked light, reflection probe and lightmapped prefab instance by its scene file ID. The assembly of
2026-12-20 rebuilt the café objects with new IDs, so their bake output was lost: Baked lamps drew as realtime lights on top of the
lightmaps. GameAssembler keeps the IDs now (FR-80); this script repairs scenes that were assembled before that.

  python3 Tools/world/restore_cafe_ids.py --check            all scenes that have bake data: every active baked light / probe is linked
  python3 Tools/world/restore_cafe_ids.py                    restore: takes the IDs from the scenes of the last town bake (--from)
  options: --root DIR   project folder with the real LFS files (default: this repo)
           --from REV   commit with the scenes as they were baked (default 587a517e)
           --out DIR    write the restored scenes there instead of in place

Close Unity first: it does not reload a scene that is open. Exit code 0 = nothing lost, 1 = links lost, 2 = could not check.
"""
import argparse, os, re, struct, subprocess, sys

TOWN = ["Iwatsuki_Evening", "Iwatsuki_Night", "Iwatsuki_Day"]
SCENE_DIR = "Assets/Iwatsuki/Scenes"
CAFE = "GameRuntime/Cafe"
GO, TRANSFORMS, LIGHT, PROBE, PROBE_GROUP, PREFAB = 1, (4, 224), 108, 215, 220, 1001
REALTIME_LIGHT, BAKED_PROBE = "4", "0"          # m_Lightmapping, m_Mode


def docs(text):
    """(class id, file id, stripped, body) of every object in a scene file."""
    parts = re.split(r"^--- !u!(\d+) &(-?\d+)( stripped)?\n", text, flags=re.M)
    for i in range(1, len(parts), 4):
        yield int(parts[i]), int(parts[i + 1]), bool(parts[i + 2]), parts[i + 3]


def field(body, key):
    m = re.search(r"^  " + key + r": (.*)$", body, re.M)
    return m.group(1) if m else None


def ref(body, key):
    m = re.search(key + r": \{fileID: (-?\d+)", body)
    return int(m.group(1)) if m else 0


def lightmapped(body):
    """A prefab instance takes part in the bake and gets lightmaps: static with ContributeGI (bit 1) and not set to be lit by the light probes
    (m_ReceiveGI 2; Lightmaps is the default of a renderer and is not written). The chairs (static, probes) and the painted name on the
    closed roller curtain (not static, probes) have no bake output of their own."""
    set_to = dict(re.findall(r"propertyPath: (m_ReceiveGI|m_StaticEditorFlags)\n\s+value: (\S+)", body))
    return int(set_to.get("m_StaticEditorFlags", 0)) & 1 == 1 and set_to.get("m_ReceiveGI") != "2"


class Scene:
    def __init__(self, text):
        self.text = text
        self.names, self.active, self.tf_of, self.go_of, self.father = {}, {}, {}, {}, {}
        self.comps, self.prefabs, self.ids = [], [], set()
        for cls, i, stripped, body in docs(text):
            self.ids.add(i)
            if stripped:
                continue
            if cls == GO:
                self.names[i], self.active[i] = field(body, "m_Name"), field(body, "m_IsActive") == "1"
            elif cls in TRANSFORMS:
                g = ref(body, "m_GameObject")
                self.go_of[i], self.tf_of[g], self.father[i] = g, i, ref(body, "m_Father")
            elif cls == PREFAB:
                self.prefabs.append((i, ref(body, "m_TransformParent"), lightmapped(body)))
            elif "m_GameObject:" in body:
                self.comps.append((cls, i, ref(body, "m_GameObject"), body))

    def path(self, tf):
        """Scene path of a transform and whether every object on it is active."""
        names, on = [], True
        while tf in self.go_of:
            g = self.go_of[tf]
            names.append(self.names.get(g) or "?")
            on &= self.active.get(g, True)
            tf = self.father[tf]
        return "/".join(reversed(names)), on


def linked(data, i):
    return struct.pack("<q", i) in data


def bake_state(sc, data):
    """(checked, lost paths): active baked lights and probes and the café's lightmapped props (shutters of the night, wet strips)."""
    n, lost = 0, []
    for cls, i, g, body in sc.comps:
        baked = (cls == LIGHT and field(body, "m_Lightmapping") != REALTIME_LIGHT) or (cls == PROBE and field(body, "m_Mode") == BAKED_PROBE)
        if not baked or field(body, "m_Enabled") != "1":
            continue
        p, on = sc.path(sc.tf_of.get(g, 0))
        if on:
            n += 1
            if not linked(data, i):
                lost.append(p)
    for i, parent, mapped in sc.prefabs:
        p, _ = sc.path(parent)
        if mapped and p.startswith(CAFE + "/Props/"):
            n += 1
            if not linked(data, i):
                lost.append(p)
    return n, lost


def cafe_ids(sc):
    """key -> file ID of everything that belongs to the café's baked objects; the key does not depend on the file."""
    out = {}
    def keep(p):
        return p.startswith((CAFE + "/Lights", CAFE + "/Probes")) and "/SensorZone_" not in p or p.startswith(CAFE + "/Props/shutter")
    for tf, g in sc.go_of.items():
        p, _ = sc.path(tf)
        if keep(p):
            out[("go", p)], out[("tf", p)] = g, tf
    for cls, i, g, _ in sc.comps:
        p, _ = sc.path(sc.tf_of.get(g, 0))
        if keep(p) and cls in (LIGHT, PROBE, PROBE_GROUP):
            out[(cls, p)] = i
    for i, parent, _ in sc.prefabs:
        p, _ = sc.path(parent)
        if keep(p):
            out[(PREFAB, p)] = i
    return out


def read_data(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    return None if data.startswith(b"version https://git-lfs") else data


def check(root):
    total, rc = 0, 0
    for d, _, files in sorted(os.walk(os.path.join(root, SCENE_DIR))):
        for name in sorted(files):
            if not name.endswith(".unity"):
                continue
            scene = os.path.join(d, name)
            data = read_data(os.path.join(scene[:-6], "LightingData.asset"))
            if data is None:
                print("BAKE-LINKS %-28s not checked: LightingData.asset missing or an LFS pointer" % name[:-6])
                rc = rc or 2                                # a lost link in another scene stays the result
                continue
            with open(scene, encoding="utf-8") as f:
                n, lost = bake_state(Scene(f.read()), data)
            total += n
            if lost:
                rc = 1
            print("BAKE-LINKS %-28s %s %d of %d baked objects linked%s" % (name[:-6], "FAIL" if lost else "PASS", n - len(lost), n,
                  ", lost: " + ", ".join(lost[:4]) + (" ..." if len(lost) > 4 else "") if lost else ""))
    print("BAKE-LINKS total %d baked objects: %s" % (total, ["PASS", "FAIL", "NOT CHECKED"][rc]))
    return rc


def restore(root, rev, out):
    rc = 0
    for s in TOWN:
        rel = "%s/%s.unity" % (SCENE_DIR, s)
        data = read_data(os.path.join(root, SCENE_DIR, s, "LightingData.asset"))
        if data is None:
            print("RESTORE %s: LightingData.asset missing or an LFS pointer (git lfs pull): nothing changed" % s)
            rc = max(rc, 2)
            continue
        with open(os.path.join(root, rel), encoding="utf-8", newline="") as f:
            new = Scene(f.read())
        _, lost = bake_state(new, data)
        if not lost:
            print("RESTORE %s: every baked object is linked already, nothing changed" % s)
            continue
        old = subprocess.run(["git", "-C", root, "show", "%s:%s" % (rev, rel)], capture_output=True, encoding="utf-8")
        if old.returncode:
            print("RESTORE %s: %s has no such scene: %s" % (s, rev, old.stderr.strip()))
            rc = max(rc, 2)
            continue
        a, b = cafe_ids(new), cafe_ids(Scene(old.stdout))
        ids = {a[k]: b[k] for k in a if k in b and a[k] != b[k]}
        clash = [v for v in ids.values() if v in new.ids and v not in ids]
        if clash:
            print("RESTORE %s: %d old IDs are in use by other objects now: nothing changed" % (s, len(clash)))
            rc = 1
            continue
        text = re.sub(r"(?<=&)-?\d+|(?<=fileID: )-?\d+(?=\})", lambda m: str(ids.get(int(m.group(0)), m.group(0))), new.text)
        n, left = bake_state(Scene(text), data)
        target = os.path.join(out, s + ".unity") if out else os.path.join(root, rel)
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        lines = sum(x != y for x, y in zip(new.text.split("\n"), text.split("\n")))
        print("RESTORE %s: %d IDs set back (%d lines), linked before %d of %d, now %d of %d%s -> %s" %
              (s, len(ids), lines, n - len(lost), n, n - len(left), n, ", still lost: " + ", ".join(left[:4]) if left else "", target))
        if left:
            rc = 1
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    ap.add_argument("--from", dest="rev", default="587a517e")
    ap.add_argument("--out")
    a = ap.parse_args()
    return check(a.root) if a.check else restore(a.root, a.rev, a.out)


if __name__ == "__main__":
    sys.exit(main())
