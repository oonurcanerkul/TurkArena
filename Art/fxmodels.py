"""Etkileşim ve bitirici sahnelerin modelleri: at, martı, elma, su halkası, moloz.
Kullanım: python fxmodels.py <çıktı klasörü | -> [önizleme.png]"""
import sys, os, random
from kit import *
from mathutils import Vector as V, noise as N

reset(); random.seed(3); made = {}
material("coat", (.075, .032, .014), .42); material("mane", (.012, .008, .007), .6); material("gull_white", (.62, .62, .60), .7); material("gull_grey", (.16, .18, .20), .7); material("beak", (.62, .30, .03), .5)
material("apple", (.42, .018, .012), .22); material("stem", (.06, .035, .015), .8); material("foam", (.75, .80, .80), .35); material("rubble", (.27, .235, .19), .9)


def skin(name, mat, chains, sub=2):
    """Kemik zincirlerinden organik gövde. chains: [[(nokta, (rx, ry)), ...]], ilk noktası aynı olanlar birleşir."""
    v, r, e, ix = [], [], [], {}
    for ch in chains:
        last = None
        for p, q in ch:
            k = tuple(round(c, 4) for c in p)
            if k not in ix: ix[k] = len(v); v.append((p[0], -p[1], p[2])); r.append(q)
            if last is not None: e.append((last, ix[k]))
            last = ix[k]
    me = bpy.data.meshes.new(name); me.from_pydata(v, e, []); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); s = ob.modifiers.new("S", "SKIN"); s.use_smooth_shade = True; s.branch_smoothing = .6
    for d, q in zip(me.skin_vertices[0].data, r): d.radius = q
    me.skin_vertices[0].data[0].use_root = True
    ob.modifiers.new("B", "SUBSURF").levels = sub; bpy.ops.object.modifier_apply(modifier="S"); bpy.ops.object.modifier_apply(modifier="B")
    me.materials.clear(); me.materials.append(bpy.data.materials[mat]); ob.select_set(False); return ob


def join(name, obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); obs[0].name = obs[0].data.name = name
    if not obs[0].data.uv_layers: obs[0].data.uv_layers.new(name="UVMap")
    made[name] = obs[0]


# --- Aşkar: dörtnala, yüzü +X. Omuz yüksekliği 1,55 m
hip, chest = (-.62, 0, 1.28), (.42, 0, 1.24)
torso = [(hip, (.27, .30)), ((-.32, 0, 1.20), (.29, .31)), ((.05, 0, 1.17), (.30, .33)), (chest, (.25, .33)), ((.66, 0, 1.40), (.155, .24)), ((.88, 0, 1.64), (.115, .19)), ((1.06, 0, 1.82), (.10, .145)), ((1.20, 0, 1.80), (.10, .14)), ((1.36, 0, 1.68), (.075, .095)), ((1.52, 0, 1.55), (.062, .068))]
R = [(.13, .15), (.085, .095), (.052, .055), (.038, .040), (.042, .046), (.050, .055)]
def leg(root, y, pts): return [(root, torso[0][1] if root == hip else torso[3][1])] + [((x, y, z), r) for (x, z), r in zip(pts, R)]
body = skin("Body", "coat", [torso,
    leg(chest, .15, [(.56, 1.02), (.84, .88), (1.12, .74), (1.30, .56), (1.40, .47), (1.47, .43)]), leg(chest, -.15, [(.52, .98), (.70, .74), (.62, .48), (.38, .42), (.28, .47), (.22, .50)]),
    leg(hip, .16, [(-.66, 1.00), (-.62, .78), (-.90, .60), (-1.14, .40), (-1.24, .30), (-1.30, .24)]), leg(hip, -.16, [(-.58, .98), (-.42, .74), (-.62, .52), (-.52, .26), (-.44, .16), (-.38, .10)])])
m = Mesh()
for s in (-1, 1): m.tube("coat", [(1.10, s * .055, 1.90), (1.11, s * .07, 1.99), (1.13, s * .062, 2.06)], [.034, .028, .003], 8); m.lathe("mane", (1.235, s * .088, 1.815), [(0, -.02), (.018, -.012), (.022, 0), (.018, .012), (0, .02)], 10)
for i in range(46):                                           # yele, rüzgârda geri savrulur
    t = i / 45; b = V((1.10 - .62 * t, 0, 1.98 - .56 * t)) ; w = random.uniform(-.05, .05); L = random.uniform(.22, .34)
    m.tube("mane", [b + V((0, w * .3, -.05)), b + V((-.10 * L / .3, w, .05)), b + V((-.8 * L, w * 1.7, .03 + random.uniform(-.03, .05))), b + V((-1.4 * L, w * 2.2, -.05 + random.uniform(-.05, .05)))], [.020, .024, .015, .002], 5)
for i in range(30):
    w = random.uniform(-.06, .06); z = random.uniform(-.07, .07)
    m.tube("mane", [(-.66, w * .3, 1.38), (-.86, w * .6, 1.44 + z * .4), (-1.16, w * 1.5, 1.34 + z), (-1.50, w * 2.2, 1.14 + z * 1.6)], [.022, .026, .018, .002], 5)
join("Horse", [body, m.object("Hair", 60)])

# --- martı: kanatlar açık, 1,3 m
m = Mesh()
m.tube("gull_white", [(-.27, 0, .01), (-.18, 0, .012), (-.02, 0, 0), (.12, 0, .01), (.20, 0, .035), (.25, 0, .04)], [.012, .038, .068, .058, .036, .022], 12); m.tube("beak", [(.245, 0, .04), (.29, 0, .034), (.31, 0, .022)], [.014, .010, .002], 6)
for s in (-1, 1):
    top = [(.09, .04, .03, .20), (.13, .26, .11, .19), (.08, .46, .10, .15), (-.02, .64, .05, .06)]
    for (x, y, z, c), (x2, y2, z2, c2) in zip(top, top[1:]):
        q = [(x, s * y, z), (x2, s * y2, z2), (x2 - c2, s * y2, z2 - .01), (x - c, s * y, z - .015)]; q = q if s < 0 else q[::-1]
        m.face("gull_grey", q); m.face("gull_white", [(a, b, c - .008) for a, b, c in q[::-1]])
m.face("gull_white", [(-.24, -.02, .012), (-.38, -.07, .01), (-.38, .07, .01), (-.24, .02, .012)][::-1]); m.face("gull_white", [(-.24, -.02, .008), (-.38, -.07, .006), (-.38, .07, .006), (-.24, .02, .008)])
made["Gull"] = m.object("Gull", 50)

m = Mesh(); m.lathe("apple", (0, 0, 0), [(0, -.028), (.012, -.036), (.027, -.034), (.039, -.014), (.0425, .008), (.036, .028), (.022, .037), (.009, .033), (0, .024)], 26); m.tube("stem", [(0, 0, .024), (.002, 0, .042), (.007, .001, .054)], [.0014, .0014, .002], 5); made["Apple"] = m.object("Apple", 70)
m = Mesh(); m.lathe("foam", (0, 0, 0), [(1.0, .002), (.975, .014), (.95, .018), (.925, .012), (.90, .002)], 72); made["Ring"] = m.object("Ring", 70)
m = Mesh()                                                    # köşeleri kırık taş
P = {}
for i, z in enumerate((-.10, -.03, .05, .11)):
    for k in range(9): a = 2 * pi * k / 9; r = (.12, .17, .165, .10)[i] * random.uniform(.78, 1.15); P[i, k] = (r * 1.25 * cos(a), r * sin(a), z + random.uniform(-.018, .018))
for i in range(3):
    for k in range(9): m.face("rubble", [P[i, k], P[i, (k + 1) % 9], P[i + 1, (k + 1) % 9], P[i + 1, k]])
m.face("rubble", [P[3, k] for k in range(9)]); m.face("rubble", [P[0, k] for k in range(9)][::-1]); made["Rubble"] = m.object("Rubble", 12)

material("hewn")
m = Mesh(); a, b, c, e = .25, .325, .195, .018              # sur taşı, kenarları pahlı, uzun yüzü +Y boyunca
def q(*p): m.face("hewn", p)
for s in (-1, 1):
    f = lambda *p: q(*(p if s > 0 else p[::-1]))
    f((s*a, -b+e, -c+e), (s*a, b-e, -c+e), (s*a, b-e, c-e), (s*a, -b+e, c-e)); f((a-e, s*b, -c+e), (-a+e, s*b, -c+e), (-a+e, s*b, c-e), (a-e, s*b, c-e)); f((-a+e, -b+e, s*c), (a-e, -b+e, s*c), (a-e, b-e, s*c), (-a+e, b-e, s*c))
    for t in (-1, 1):
        g = lambda *p: q(*(p if s * t > 0 else p[::-1]))
        g((s*a, t*(b-e), -c+e), (s*(a-e), t*b, -c+e), (s*(a-e), t*b, c-e), (s*a, t*(b-e), c-e)); g((s*a, b-e, t*(c-e)), (s*(a-e), b-e, t*c), (s*(a-e), -b+e, t*c), (s*a, -b+e, t*(c-e))); g((-a+e, s*b, t*(c-e)), (-a+e, s*(b-e), t*c), (a-e, s*(b-e), t*c), (a-e, s*b, t*(c-e)))
        for w in (-1, 1): h = [(s*a, t*(b-e), w*(c-e)), (s*(a-e), t*b, w*(c-e)), (s*(a-e), t*(b-e), w*c)]; q(*(h if s * t * w > 0 else h[::-1]))
made["WallBlock"] = m.object("WallBlock", 20)

only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else made
if sys.argv[1] != "-":
    for n, o in made.items():
        if n in only: export(o, f"{sys.argv[1]}/{n}.glb")
if len(sys.argv) > 2:
    for n, p in dict(Gull=(1.9, 0, 1.9), Apple=(1.75, -1.2, 1.2), Ring=(2.0, .3, .0), Rubble=(1.6, -.6, .45)).items(): made[n].location = p
    made["Apple"].scale = (2.4,) * 3
    g = Mesh(); material("back", (.10, .09, .08), .8); g.face("back", [(-9, -9, -.01), (9, -9, -.01), (9, 9, -.01), (-9, 9, -.01)]); g.object("Back")
    for p, e, c in (((-3, -3, 4), 420, (1, .85, .7)), ((4, 2, 2.4), 240, (.55, .7, 1))):
        d = bpy.data.lights.new("A", "AREA"); d.energy = e; d.color = c; d.size = 1.6; o = bpy.data.objects.new("A", d); o.location = p; o.rotation_euler = (V((.3, 0, 1)) - V(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
    shoot(sys.argv[2], (1.6, 4.9, 1.5), (.45, 0, 1.05), 38, (1200, 750), 24, world=(.05, .055, .07))
