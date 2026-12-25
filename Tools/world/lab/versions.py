"""versions.py - which generator the houses of a picture come from, for the house lab: this worktree's, another folder's, a frozen copy, a commit. Built houses are kept in the cache under the
content of everything the generator reads, so the same house is built once per version of the code, whoever asks."""
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np

from scene import CACHE, FORMAT, REPO, Generator, Soup, clean, log, once, sha

KEEP, HOURS = 40, 4.0       # versions kept in the cache; older ones go when nobody has used them for so many hours
FROZEN = os.path.join(CACHE, "frozen")


def git(*a, **k):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, **k)


def archive(rev, d, paths):
    """These paths of a commit as plain files under d (those it has)."""
    have = [p for p in paths if git("cat-file", "-e", rev + ":" + p).returncode == 0]
    if have:
        a = subprocess.Popen(["git", "-C", REPO, "archive", rev, *have], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", d], stdin=a.stdout, check=True); a.wait()


def stored(rev, d):
    """The pictures and meshes of a commit: they are not in git itself but in its store of large files (LFS); links into that store, so they cost nothing and never change."""
    store = os.path.join(git("rev-parse", "--path-format=absolute", "--git-common-dir", text=True).stdout.strip(), "lfs", "objects"); lost = 0
    rows = [l.split(None, 3) for l in git("ls-tree", "-r", rev, "--", *("Assets/Iwatsuki/Art/" + n for n in ("Textures", "Kit", "World", "Skies")), text=True).stdout.splitlines()]
    out = git("cat-file", "--batch", input="".join(r[2] + "\n" for r in rows).encode()).stdout; at = 0
    for _, _, _, rel in rows:
        e = out.index(b"\n", at); n = int(out[at:e].split()[2]); b = out[e + 1:e + 1 + n]; at = e + 2 + n; f = os.path.join(d, rel.strip('"')); os.makedirs(os.path.dirname(f), exist_ok=True); m = re.match(rb"version https://git-lfs[^\n]*\noid sha256:(\w+)", b)
        if not m:
            with open(f, "wb") as h:
                h.write(b)
            continue
        o = m.group(1).decode(); q = os.path.join(store, o[:2], o[2:4], o)
        if not os.path.exists(q):
            lost += 1; q = os.path.join(REPO, rel)
        os.symlink(q, f)
    if lost:
        log("%d large files of %s are not in the local store: today's are used for them (git lfs fetch origin %s)" % (lost, rev, rev))


def ports_of(repo):
    """The folder with the ports of a version's shaders. A version from before the ports had files of their own gets the first ones: they were made after its shaders."""
    d = os.path.join(repo, "Tools/world/lab/shaders")
    if os.path.isdir(d):
        return d
    r = git("log", "--format=%H", "--diff-filter=A", "--", "Tools/world/lab/shaders/standard.glsl", text=True).stdout.split()
    return os.path.join(once("ports_" + r[-1][:12], lambda t: archive(r[-1], t, ("Tools/world/lab/shaders",))), "Tools/world/lab/shaders") if r else None


def resolve(where):
    """--module-dir / --pair: nothing = this worktree; a folder with buildings.py; a repository or worktree; the name of a frozen copy; git:<commit>. -> folder with buildings.py"""
    if not where:
        return os.path.join(REPO, "Tools/world/blender")
    if where.startswith("git:"):
        rev = subprocess.run(["git", "-C", REPO, "rev-parse", "--short=12", where[4:] + "^{commit}"], capture_output=True, text=True).stdout.strip()
        if not rev:
            raise SystemExit("no such commit: " + where)

        def make(d):
            archive(rev, d, ("Tools/world/blender", "Tools/world/layout/backdrop_sight.json", "Tools/world/materials", "Tools/world/lab/shaders", "Assets/Iwatsuki/Layout", "Assets/Iwatsuki/Editor/IwWorldConfig.cs", "Assets/Iwatsuki/Shaders")); stored(rev, d)
        return os.path.join(once("git2/" + rev, make), "Tools/world/blender")
    for d in (where, os.path.join(where, "Tools/world/blender"), os.path.join(FROZEN, where, "Tools/world/blender")):
        if os.path.isfile(os.path.join(d, "buildings.py")):
            return os.path.abspath(d)
    raise SystemExit("no buildings.py in %s (a folder, a worktree, a name of --freeze, or git:<commit>)" % where)


def freeze(name):
    """A plain copy of what the houses are made from, to compare with later: scripts, materials, layout, house pictures, shaders."""
    d = os.path.join(FROZEN, name)
    if os.path.exists(d):
        raise SystemExit("%s exists already" % d)
    tmp = d + ".tmp%d" % os.getpid()
    for rel in ("Tools/world/blender", "Tools/world/materials", "Tools/world/lab/shaders", "Assets/Iwatsuki/Layout", "Assets/Iwatsuki/Shaders", "Assets/Iwatsuki/Art/Skies", "Assets/Iwatsuki/Art/Kit"):
        shutil.copytree(os.path.join(REPO, rel), os.path.join(tmp, rel), ignore=shutil.ignore_patterns("__pycache__", "*.fbx"))
    if os.path.exists(os.path.join(REPO, "Tools/world/layout/backdrop_sight.json")):          # what the far town leaves out (backdrop_kit.plan)
        os.makedirs(tmp + "/Tools/world/layout"); shutil.copy2(os.path.join(REPO, "Tools/world/layout/backdrop_sight.json"), tmp + "/Tools/world/layout/")
    os.makedirs(tmp + "/Assets/Iwatsuki/Editor"); shutil.copy2(os.path.join(REPO, "Assets/Iwatsuki/Editor/IwWorldConfig.cs"), tmp + "/Assets/Iwatsuki/Editor/")
    shutil.copytree(os.path.join(REPO, "Assets/Iwatsuki/Art/Textures"), tmp + "/Assets/Iwatsuki/Art/Textures"); os.replace(tmp, d); log("frozen:", d); return d


class Version:
    def __init__(self, where=None):
        self.where = where or ""; self.dir = resolve(where); r = os.path.abspath(os.path.join(self.dir, "..", "..", "..")); self.repo = r if os.path.isfile(os.path.join(r, "Assets/Iwatsuki/Layout/iwatsuki_layout.json")) else REPO; self.gen = None; self.materials, self.parts = None, None; self.ports = ports_of(self.repo)
        self.name = "worktree" if not where else where if ":" in where or "/" not in where else os.path.basename(where.rstrip("/")) if not where.rstrip("/").endswith("blender") else os.path.basename(self.repo); h = hashlib.sha1(FORMAT.encode())
        fs = [f for p in ("**/*.py", "*.json") for f in glob.glob(os.path.join(self.dir, p), recursive=True) if "__pycache__" not in f] + glob.glob(self.repo + "/Tools/world/materials/*.json") + glob.glob(self.repo + "/Assets/Iwatsuki/Art/Textures/Bldg_*/*.json") + [self.repo + "/Assets/Iwatsuki/Layout/iwatsuki_layout.json", self.repo + "/Assets/Iwatsuki/Art/Kit/Prop_Colliders.json"]
        for f in sorted(fs):
            if os.path.exists(f):
                h.update((os.path.basename(f) + sha(f)).encode())
        for f in sorted(glob.glob(self.repo + "/Assets/Iwatsuki/Art/Textures/Bldg_*/*.png")):
            h.update(("%s %d" % (os.path.basename(f), os.path.getsize(f))).encode())
        self.key = h.hexdigest()[:16]; self.home = os.path.join(CACHE, "gen", self.key); self.info = None; self._tidy()

    def _tidy(self):
        d = os.path.join(CACHE, "gen"); os.makedirs(self.home, exist_ok=True); os.utime(self.home); a = sorted((os.path.join(d, n) for n in os.listdir(d)), key=lambda p: -os.path.getmtime(p) if os.path.exists(p) else 0)
        for p in a[KEEP:]:
            try:
                if time.time() - os.path.getmtime(p) > HOURS * 3600:
                    shutil.rmtree(p, ignore_errors=True)
            except OSError:
                pass

    def _generator(self):
        if self.gen is None:
            self.gen = Generator(self.dir)
        return self.gen

    def _load(self, i):
        d = os.path.join(self.home, "b", i)
        with open(d + "/names.json") as f:
            n = json.load(f)
        return Soup(np.load(d + "/v.npy"), np.load(d + "/mat.npy"), np.load(d + "/obj.npy"), n["mats"], n["objs"])

    def soup(self, ids):
        """The houses `ids`, fresh from this version's code. Also makes self.materials and self.parts (its own registry entries and paint picture)."""
        ids = list(dict.fromkeys(ids)); todo = [i for i in ids if not os.path.isdir(os.path.join(self.home, "b", i))]; meta = os.path.join(self.home, "meta.json")
        if todo or not os.path.exists(meta):
            g = self._generator(); s = g.build(todo or ids[:1]); num = np.full(len(s.objs), -1); long = sorted(todo, key=len, reverse=True)
            for k, n in enumerate(s.objs):
                n = clean(n); num[k] = next((todo.index(i) for i in long if n == i or n.startswith((i + "_", i + "@", i + "."))), -1)
            if todo and (num < 0).any():
                log("objects that belong to no house (left out):", [s.objs[k] for k in np.nonzero(num < 0)[0]][:5])
            if not os.path.exists(meta):
                parts = {}
                for rel, p in g.parts.items():
                    q = os.path.join(self.home, "parts", rel); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy2(p, q + ".tmp%d" % os.getpid()); os.replace(q + ".tmp%d" % os.getpid(), q); parts[rel] = q
                with open(meta + ".tmp%d" % os.getpid(), "w") as f:
                    json.dump({"materials": g.materials, "parts": parts}, f)
                os.replace(meta + ".tmp%d" % os.getpid(), meta)
            for k, i in enumerate(todo):
                q = s.take(np.nonzero(num[s.obj] == k)[0]); d = os.path.join(self.home, "b", i); tmp = d + ".tmp%d" % os.getpid(); os.makedirs(tmp)
                np.save(tmp + "/v.npy", q.v); np.save(tmp + "/mat.npy", q.mat); np.save(tmp + "/obj.npy", q.obj)
                with open(tmp + "/names.json", "w") as f:
                    json.dump({"mats": q.mats, "objs": q.objs}, f)
                try:
                    os.replace(tmp, d)
                except OSError:
                    shutil.rmtree(tmp, ignore_errors=True)
        if self.info is None:
            with open(meta) as f:
                self.info = json.load(f)
        self.materials, self.parts = self.info["materials"], self.info["parts"]
        return Soup.join([self._load(i) for i in ids])
