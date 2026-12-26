"""Loads the generated files like the game does and checks all references to game files."""
import os, re, struct, subprocess, sys, zipfile
from pathlib import Path
sys.path.insert(0, os.environ.get("LUPA_PATH", ""))
from lupa.lua52 import LuaRuntime
RES, MOD = Path(os.environ["TPF2_RES"]), Path(__file__).resolve().parent.parent / "elektro_fahrzeuge_1"
PATHS = 'package.path = "%s/scripts/?.lua"' % RES
subprocess.run([sys.executable, str(MOD.parent / "tools/make_mod.py")], check=True)
def load(path):
    lua = LuaRuntime(); keys = set()
    lua.globals()["_"] = lambda k: keys.add(k) or k; lua.execute(PATHS)
    lua.execute((path).read_text("utf8")); return lua.eval("data()"), keys
def walk(t, key=None):
    if hasattr(t, "items"):
        for k, v in t.items(): yield from walk(v, k)
    else: yield key, t
def load_text(text):
    lua = LuaRuntime(); lua.globals()["_"] = lambda k: k; lua.execute(PATHS); lua.execute(text); return lua.eval("data()"), None
def parts(node):
    out = [str(node.name)]
    if node.children:
        for c in node.children.values(): out += parts(c)
    return out
def numbers(config):
    """All references to running numbers: groups and lights"""
    out = [("group", b.group) for b in config.fakeBogies.values()] if config.fakeBogies else []
    return out + [(k, i) for k in sorted(config.keys()) if "Lights" in k for i in config[k].values()]
models = zipfile.ZipFile(RES / "models/model.zip")
source = dict((d.split("/")[-1], s) for s, d in re.findall(r'src="([^"]+)", dst="([^"]+)"', (MOD.parent / "tools/make_mod.py").read_text("utf8")))
files = {k: set(zipfile.ZipFile(RES / f"models/{k}.zip").namelist()) for k in ("mesh", "material", "animation")}
strings, _ = load(MOD / "strings.lua")
langs = dict(strings.items()); assert len(langs) == 13
full = set(langs["de"].keys())
for l, t in langs.items(): assert set(t.keys()) == full and all(t.values()), l
want = {"twin_coach_elektro": (160, 80, 1), "planen_lkw_elektro": (100, 100, 16), "schienenbus_akku": (120, 100, 1),
        "rungen_lkw_elektro": (120, 100, 4), "tank_lkw_elektro": (120, 100, 3), "volvo_5000_elektro": (160, 100, 1),
        "o6600_elektro": (140, 100, 1)}
_, used = load(MOD / "mod.lua")
every = sorted(MOD.glob("res/models/model/**/*.mdl")); found = list(every); assert len(found) == len(want) == 7
for path in found:
    m, keys = load(path); used |= keys
    refs = 0
    for k, v in walk(m):
        if not isinstance(v, str): continue
        kind = {"msh": "mesh", "mtl": "material", "ani": "animation"}.get(v[-3:])
        if kind and v[-4] == ".": assert f"{kind}/{v}" in files[kind] or (MOD / "res/models" / kind / v).exists(), v; refs += 1
    assert refs > 20
    meta, (cap, speed, cargos) = m.metadata, want[path.stem]
    rail = meta.railVehicle
    r = rail or meta.roadVehicle
    engine, sound = (rail.engines[1], "train_electric_modern") if rail else (r.engine, "tram_modern")
    # the battery railbus must not be ELECTRIC, otherwise it needs a catenary
    assert engine.type == ("DIESEL" if rail else "ELECTRIC") and engine.power >= 180
    assert r.soundSet.name == sound and (RES / f"config/sound_set/{sound}.lua").exists() and abs(r.topSpeed * 3.6 - speed) < .01
    # price as for the replaced vehicle, upkeep 20 % below
    cost, keep = meta.cost, meta.maintenance
    fixed = {"twin_coach_elektro": (211823, 35304), "schienenbus_akku": (1146516, 191086), "volvo_5000_elektro": (522052, 87009), "o6600_elektro": (296873, 49479)}.get(path.stem)
    if fixed: assert cost.price == fixed[0] and abs(keep.runningCosts / fixed[1] - .8) < .001
    else: assert cost.price == -1 and cost.priceScale == 1 and keep.runningCosts == -1 and keep.runningCostScale == .8
    # quieter than the game's automatic value (about 62 to 67, per speed 0.8)
    e = meta.emission; assert 50 <= e.idleEmission <= 56 and 0 < e.speedEmission <= .6 and e.powerEmission == 0
    assert meta.particleSystem is None and meta.availability.yearFrom == (1997 if "volvo" in path.stem else 1990) and meta.availability.yearTo == 0
    configs = list(meta.transportVehicle.compartmentsList[1].loadConfigs.values())
    assert len(configs) == cargos, len(configs)
    assert all(c.cargoEntries[1].capacity == cap for c in configs)
    # the sign sits in the two closest levels of detail, the numbers in configs still point to the same parts
    old, _ = load_text(models.read(f"model/{source[path.stem]}.mdl").decode("utf8"))
    ends = 2 if rail else 1
    for lod in (1, 2, 3):
        now, before = parts(m.lods[lod].node), parts(old.lods[lod].node)
        assert [n for n in now if not n.startswith("blitz")] == before and len(now) - len(before) == (ends if lod < 3 else 0)
        if rail: assert numbers(r.configs[lod]) == numbers(old.metadata.railVehicle.configs[lod]); continue
        a, b = numbers(r.configs[lod]), numbers(old.metadata.roadVehicle.configs[lod])
        assert len(a) == len(b) and [(k, now[i]) for k, i in a] == [(k, before[i]) for k, i in b], (path.stem, lod)
        assert lod == 3 or "truck" not in str(path) or a != b
    rel = path.relative_to(MOD / "res/models/model").with_suffix("")
    for folder in ("models_small", "models_20"):
        for s in ("@2x", "_cblend@2x"):
            b = (MOD / f"res/textures/ui/{folder}/{rel}{s}.tga").read_bytes(); w, h, bits = struct.unpack("<HHB", b[12:17])
            assert len(b) == 18 + w * h * bits // 8
    print("ok", rel, refs, "references")
# vehicles of other mods are not part of this mod
assert every == found
text = (MOD / "mod.lua").read_text("utf8") + (MOD / "strings.lua").read_text("utf8")
assert "2068966343" not in text and "RS1" not in text
# mesh of the sign: lengths match, indices valid, faces point outwards
m, _ = load(MOD / "res/models/mesh/elektro_fahrzeuge/blitz.msh"); blob = (MOD / "res/models/mesh/elektro_fahrzeuge/blitz.msh.blob").read_bytes()
data = {k: [struct.unpack_from("<%df" % v.numComp, blob, v.offset + i) for i in range(0, v["count"], 4 * v.numComp)] for k, v in m.vertexAttr.items()}
assert len({len(v) for v in data.values()}) == 1 and len(list(m.subMeshes.values())) == 2
last = 0
for s in m.subMeshes.values():
    for k, v in s.indices.items(): assert v["count"] % 12 == 0 and max(struct.unpack_from("<%dI" % (v["count"] // 4), blob, v.offset)) < len(data[k]); last = max(last, v.offset + v["count"])
    ids = struct.unpack_from("<%dI" % (s.indices.position["count"] // 4), blob, s.indices.position.offset)
    for i in range(0, len(ids), 3):
        a, b, c = (data["position"][j] for j in ids[i:i + 3]); u, w = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
        n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        assert sum(p * q for p, q in zip(n, data["normal"][ids[i]])) > 0
assert last == len(blob)
for name in ("schild", "blitz"):
    mt, _ = load(MOD / f"res/models/material/elektro_fahrzeuge/{name}.mtl"); b = (MOD / "res/textures" / mt.params.map_albedo.fileName).read_bytes()
    assert mt.type == "PHYSICAL" and len(b) == 18 + 16 * 16 * 3
print("ok sign", len(data["position"]) // 3, "triangles")
assert used == full, used ^ full
print("ok     test_mod.py")
