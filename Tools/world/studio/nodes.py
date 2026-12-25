"""nodes.py - write shader maths as Python expressions, get a Cycles node tree. Owner: picture studio (README.md).

The shaders of the game are HLSL; `Ex` lets their lines be copied almost as they stand:  c = c * (1 + wear * (0.7 * a.y + 0.5 * b.x - 0.62))
An Ex is a constant (number / 3-tuple) or a node socket; what is constant is folded in Python. Kinds: 'f' one number, 'v' three."""
import bpy


class Tree:
    """One node tree under construction."""

    def __init__(self, nt):
        self.nt = nt
        self.memo = {}

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def once(self, key, make):
        if key not in self.memo:
            self.memo[key] = make()
        return self.memo[key]

    def put(self, sock, x):
        """x (Ex, number or tuple) -> input socket."""
        x = x.v if isinstance(x, Ex) else x
        if hasattr(x, "is_output"):
            self.nt.links.new(x, sock)
        elif isinstance(x, tuple):
            sock.default_value = x if len(sock.default_value) == 3 else (*x, 1.0)
        else:
            try:
                sock.default_value = x
            except TypeError:
                n = len(sock.default_value)
                sock.default_value = (x,) * 3 if n == 3 else (x, x, x, 1.0)

    def ex(self, sock, kind):
        return Ex(self, sock, kind)

    def const(self, x):
        return x if isinstance(x, Ex) else Ex(self, tuple(float(q) for q in x), "v") if isinstance(x, (tuple, list)) else Ex(self, float(x), "f")


def _isc(e):
    return not hasattr(e.v, "is_output")


class Ex:
    __slots__ = ("t", "v", "k")

    def __init__(self, t, v, k):
        self.t, self.v, self.k = t, v, k

    # ---- arithmetic
    def _op(self, o, name, fn, swap=False):
        t = self.t
        a, b = (t.const(o), self) if swap else (self, t.const(o))
        k = "v" if "v" in (a.k, b.k) else "f"
        if _isc(a) and _isc(b):
            if k == "f":
                return Ex(t, fn(a.v, b.v), "f")
            x = a.v if a.k == "v" else (a.v,) * 3
            y = b.v if b.k == "v" else (b.v,) * 3
            return Ex(t, tuple(fn(p, q) for p, q in zip(x, y)), "v")
        for c, other, left in ((a, b, True), (b, a, False)):                # x + 0, x * 1, x * 0
            if _isc(c) and (c.v == (0.0 if name in ("ADD", "SUBTRACT") else 1.0) if c.k == "f" else False) and other.k == k:
                if name in ("ADD", "MULTIPLY") or (not left and name in ("SUBTRACT", "DIVIDE")):
                    return other
            if _isc(c) and c.k == "f" and c.v == 0.0 and name == "MULTIPLY":
                return Ex(t, 0.0 if k == "f" else (0.0,) * 3, k)
        n = t.node("ShaderNodeMath" if k == "f" else "ShaderNodeVectorMath", operation=name)
        t.put(n.inputs[0], a)
        t.put(n.inputs[1], b)
        return Ex(t, n.outputs[0], k)

    def __add__(s, o): return s._op(o, "ADD", lambda a, b: a + b)
    def __radd__(s, o): return s._op(o, "ADD", lambda a, b: a + b, True)
    def __sub__(s, o): return s._op(o, "SUBTRACT", lambda a, b: a - b)
    def __rsub__(s, o): return s._op(o, "SUBTRACT", lambda a, b: a - b, True)
    def __mul__(s, o): return s._op(o, "MULTIPLY", lambda a, b: a * b)
    def __rmul__(s, o): return s._op(o, "MULTIPLY", lambda a, b: a * b, True)
    def __truediv__(s, o): return s._op(o, "DIVIDE", lambda a, b: a / b if b else 0.0)
    def __rtruediv__(s, o): return s._op(o, "DIVIDE", lambda a, b: a / b if b else 0.0, True)
    def __neg__(s): return s * -1.0

    # ---- parts
    def _sep(self):
        if _isc(self):
            return [Ex(self.t, q, "f") for q in self.v]
        def make():
            n = self.t.node("ShaderNodeSeparateXYZ")
            self.t.put(n.inputs[0], self)
            return n
        n = self.t.once(("sep", self.v.node.name, self.v.identifier), make)
        return [Ex(self.t, o, "f") for o in n.outputs]

    x = property(lambda s: s._sep()[0])
    y = property(lambda s: s._sep()[1])
    z = property(lambda s: s._sep()[2])
    r, g, b = x, y, z


def vec(x, y, z):
    t = next(q.t for q in (x, y, z) if isinstance(q, Ex))
    x, y, z = t.const(x), t.const(y), t.const(z)
    if all(_isc(q) for q in (x, y, z)):
        return Ex(t, (x.v, y.v, z.v), "v")
    n = t.node("ShaderNodeCombineXYZ")
    for i, q in enumerate((x, y, z)):
        t.put(n.inputs[i], q)
    return Ex(t, n.outputs[0], "v")


def _m1(e, name, *more, clamp=False):
    n = e.t.node("ShaderNodeMath" if e.k == "f" else "ShaderNodeVectorMath", operation=name)
    if clamp:
        n.use_clamp = True
    e.t.put(n.inputs[0], e)
    for i, m in enumerate(more):
        e.t.put(n.inputs[i + 1], m)
    return Ex(e.t, n.outputs[0], e.k)


def sat(e):
    if _isc(e):
        f = lambda q: min(max(q, 0.0), 1.0)
        return Ex(e.t, f(e.v) if e.k == "f" else tuple(map(f, e.v)), e.k)
    return _m1(e, "ADD", 0.0, clamp=True) if e.k == "f" else vmin(vmax(e, 0.0), 1.0)


def vmax(e, o):
    e = e if isinstance(e, Ex) else o.t.const(e)
    return e._op(o, "MAXIMUM", max)


def vmin(e, o):
    e = e if isinstance(e, Ex) else o.t.const(e)
    return e._op(o, "MINIMUM", min)


def power(e, p):
    """e ** p; a colour goes through the Gamma node, which takes values above 1."""
    p = e.t.const(p)
    if _isc(e) and _isc(p):
        f = lambda q: max(q, 0.0) ** p.v
        return Ex(e.t, f(e.v) if e.k == "f" else tuple(map(f, e.v)), e.k)
    if e.k == "f":
        return _m1(vmax(e, 0.0), "POWER", p)
    n = e.t.node("ShaderNodeGamma")
    e.t.put(n.inputs[0], vmax(e, 0.0))
    e.t.put(n.inputs[1], p)
    return Ex(e.t, n.outputs[0], "v")


def lerp(a, b, f):
    t = next(q.t for q in (a, b, f) if isinstance(q, Ex))
    a, b, f = t.const(a), t.const(b), t.const(f)
    return a + (b - a) * f


def dot(a, b):
    t = a.t if isinstance(a, Ex) else b.t
    a, b = t.const(a), t.const(b)
    if _isc(a) and _isc(b):
        return Ex(t, sum(p * q for p, q in zip(a.v, b.v)), "f")
    n = t.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    t.put(n.inputs[0], a)
    t.put(n.inputs[1], b)
    return Ex(t, n.outputs["Value"], "f")


def length(a):
    n = a.t.node("ShaderNodeVectorMath", operation="LENGTH")
    a.t.put(n.inputs[0], a)
    return Ex(a.t, n.outputs["Value"], "f")


def normalize(a):
    n = a.t.node("ShaderNodeVectorMath", operation="NORMALIZE")
    a.t.put(n.inputs[0], a)
    return Ex(a.t, n.outputs[0], "v")


def fn1(e, op):
    """SINE, FRACT, ABSOLUTE, EXPONENT, FLOOR ... of a number (ABSOLUTE, FRACTION also of a vector)."""
    return _m1(e, op)


def sin(e): return _m1(e, "SINE")
def vabs(e): return _m1(e, "ABSOLUTE")
def exp(e): return _m1(e, "EXPONENT")
def frac(e): return _m1(e, "FRACT" if e.k == "f" else "FRACTION")
def step(edge, x):
    """HLSL step: 1 where x >= edge."""
    x = x if isinstance(x, Ex) else edge.t.const(x)
    return 1.0 - _m1(x, "LESS_THAN", edge)


def smoothstep(a, b, x):
    k = sat((x - a) / (b - a))
    return k * k * (3.0 - 2.0 * k)
