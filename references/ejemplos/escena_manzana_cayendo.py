# Escena fotorrealista: manzana mordida cae de un árbol (Blender 4.2, Cycles)
# Uso: blender -b -P scene.py -- <modo> [args]
#   modo "still"  frames...   -> render de prueba a baja calidad
#   modo "anim"               -> secuencia completa
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Euler

ROOT = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(ROOT, "assets")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["still", "1"]
MODE = argv[0]

FRAMES = 150
F_REL = 18      # se suelta
F_HIT = 96      # toca el suelo
F_ROLL = 128    # deja de rodar

# ---------- escena limpia ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.fps = 30

def img(path, non_color=False):
    im = bpy.data.images.load(path, check_existing=True)
    if non_color: im.colorspace_settings.name = "Non-Color"
    return im

# ---------- árbol real (Poly Haven, CC0) ----------
bpy.ops.import_scene.gltf(filepath=os.path.join(A, "tree", "island_tree_02.gltf"))
tree = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
for m in tree.data.materials:
    if m and "leaves" in m.name:
        m.blend_method = "HASHED"
# punto de cuelgue: vértice de rama bajo, del lado de la cámara (-Y)
bm = bmesh.new(); bm.from_mesh(tree.data); bm.verts.ensure_lookup_table()
branch_idx = [i for i, m in enumerate(tree.data.materials) if m and "branches" in m.name]
cands = set()
for f in bm.faces:
    if f.material_index in branch_idx:
        for v in f.verts: cands.add(v.index)
mw = tree.matrix_world
best = None
for i in cands:
    p = mw @ bm.verts[i].co
    if 1.35 < p.z < 1.75 and abs(p.x) < 0.9:
        score = p.y + 0.15 * abs(p.z - 1.5)
        if best is None or score < best[0]: best = (score, p.copy())
bm.free()
HANG = best[1] if best else Vector((0.2, -0.9, 1.5))
print("HANG", HANG)

# ---------- materiales ----------
def principled(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes["Principled BSDF"], m.node_tree

flesh, fb, fnt = principled("flesh")
fb.inputs["Base Color"].default_value = (0.78, 0.62, 0.34, 1)
fb.inputs["Roughness"].default_value = 0.5
fb.inputs["Subsurface Weight"].default_value = 0.35
fb.inputs["Subsurface Radius"].default_value = (0.02, 0.012, 0.006)
fb.inputs["Subsurface Scale"].default_value = 0.4
# pulpa: celdas (voronoi) + manchas (ruido) + oscurecido en los huecos (AO) para que no parezca plana
ftc = fnt.nodes.new("ShaderNodeTexCoord")
vor = fnt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 420
fnt.links.new(ftc.outputs["Object"], vor.inputs["Vector"])
noise = fnt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 70; noise.inputs["Detail"].default_value = 8
fnt.links.new(ftc.outputs["Object"], noise.inputs["Vector"])
ramp = fnt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.42, 0.28, 0.09, 1); ramp.color_ramp.elements[1].color = (0.7, 0.57, 0.3, 1)
fnt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
ao = fnt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.012; ao.samples = 8
fnt.links.new(ramp.outputs["Color"], ao.inputs["Color"])
mix = fnt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
mix.inputs["Factor"].default_value = 0.7
fnt.links.new(ramp.outputs["Color"], mix.inputs[6]); fnt.links.new(ao.outputs["AO"], mix.inputs[7])
# el AO devuelve 0..1: lo usamos como multiplicador del color
aoc = fnt.nodes.new("ShaderNodeCombineColor")
for k in range(3): fnt.links.new(ao.outputs["AO"], aoc.inputs[k])
fnt.links.new(aoc.outputs["Color"], mix.inputs[7])
fnt.links.new(mix.outputs[2], fb.inputs["Base Color"])
hsum = fnt.nodes.new("ShaderNodeMath"); hsum.operation = "MULTIPLY_ADD"; hsum.inputs[1].default_value = 0.6
fnt.links.new(vor.outputs["Distance"], hsum.inputs[0]); fnt.links.new(noise.outputs["Fac"], hsum.inputs[2])
bump = fnt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.55; bump.inputs["Distance"].default_value = 0.0006
fnt.links.new(hsum.outputs[0], bump.inputs["Height"]); fnt.links.new(bump.outputs["Normal"], fb.inputs["Normal"])

stemmat, sb, _ = principled("stem")
sb.inputs["Base Color"].default_value = (0.12, 0.07, 0.035, 1); sb.inputs["Roughness"].default_value = 0.7

# ---------- manzana real (Poly Haven, CC0) con mordisco booleano ----------
def import_apple():
    bpy.ops.import_scene.gltf(filepath=os.path.join(A, "apple", "food_apple_01.gltf"))
    o = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    o.rotation_mode = "XYZ"
    return o

apple = import_apple()
apple.name = "apple_bitten"
_bm = bmesh.new(); _bm.from_mesh(apple.data)
bmesh.ops.remove_doubles(_bm, verts=_bm.verts, dist=2e-5)
bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces)
_bm.to_mesh(apple.data); _bm.free()
print("APPLE_MANIFOLD_CHECK", len(apple.data.vertices))
apple.data.materials.append(flesh)
# cortadores: mordisco ovalado con marcas de dientes
cutters = []
def cutter(loc, r, sx=1, sy=1, sz=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=loc)
    c = bpy.context.active_object; c.scale = (sx, sy, sz); c.data.materials.append(flesh)
    bpy.ops.object.shade_smooth(); c.hide_render = True; c.display_type = "WIRE"
    cutters.append(c); return c
cutter((0.0625, 0.002, 0.053), 0.025, 1.0, 1.15, 0.95)   # arco de los dientes de arriba
cutter((0.0605, -0.003, 0.031), 0.023, 1.0, 1.2, 0.9)    # arco de los dientes de abajo
cutter((0.0655, 0.0, 0.042), 0.022, 1.0, 1.0, 1.1)       # centro del mordisco
bpy.context.view_layer.objects.active = apple
for c in cutters:
    md = apple.modifiers.new("bite", "BOOLEAN"); md.operation = "DIFFERENCE"; md.solver = "EXACT"
    md.object = c; md.material_mode = "TRANSFER"; md.use_hole_tolerant = False
bpy.ops.object.select_all(action="DESELECT"); apple.select_set(True)
bpy.context.view_layer.objects.active = apple
for md in list(apple.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
for c in cutters: bpy.data.objects.remove(c)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
R = apple.dimensions.z / 2
GZ = 0.07
RG = R + GZ
for p in apple.data.polygons: p.use_smooth = True

# pivote en el rabito para el balanceo
pivot = bpy.data.objects.new("pivot", None); sc.collection.objects.link(pivot)
APPLE_TOP = HANG - Vector((-0.006, 0, 0.034))
pivot.location = HANG
apple.parent = pivot
apple.location = (APPLE_TOP - Vector((0, 0, R))) - HANG
apple.rotation_euler = (0, 0, math.radians(-58))   # mordisco hacia la cámara
START = HANG + apple.location

# ---------- rama visible: baja desde la copa hasta el punto de cuelgue ----------
barkmat, bkb, bknt = principled("twig_bark")
bkb.inputs["Roughness"].default_value = 0.85
btc = bknt.nodes.new("ShaderNodeTexCoord")
bn = bknt.nodes.new("ShaderNodeTexNoise"); bn.inputs["Scale"].default_value = 260; bn.inputs["Detail"].default_value = 10
bknt.links.new(btc.outputs["Object"], bn.inputs["Vector"])
bramp = bknt.nodes.new("ShaderNodeValToRGB")
bramp.color_ramp.elements[0].color = (0.035, 0.022, 0.013, 1); bramp.color_ramp.elements[1].color = (0.16, 0.11, 0.07, 1)
bknt.links.new(bn.outputs["Fac"], bramp.inputs["Fac"]); bknt.links.new(bramp.outputs["Color"], bkb.inputs["Base Color"])
bbump = bknt.nodes.new("ShaderNodeBump"); bbump.inputs["Strength"].default_value = 0.7; bbump.inputs["Distance"].default_value = 0.0015
bknt.links.new(bn.outputs["Fac"], bbump.inputs["Height"]); bknt.links.new(bbump.outputs["Normal"], bkb.inputs["Normal"])

def tube(name, pts, radii, depth, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    s = cu.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(s.bezier_points, pts, radii):
        bp.co = p; bp.radius = r; bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.bevel_depth = depth; cu.bevel_resolution = 4; cu.resolution_u = 24; cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); ob.data.materials.append(mat); sc.collection.objects.link(ob)
    return ob

# rama: entra desde dentro de la copa (detrás/arriba-derecha) y termina pasado el nudo
tube("twig", [HANG + Vector((0.42, 0.30, 0.26)), HANG + Vector((0.22, 0.12, 0.12)), HANG + Vector((0.07, 0.02, 0.03)),
              HANG, HANG + Vector((-0.05, -0.012, 0.004))], [1.6, 1.25, 0.95, 0.8, 0.45], 0.0055, barkmat)
# nudo (yema de fruto) donde nace el pedúnculo
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.0062, location=HANG + Vector((0, 0, -0.003)))
knot = bpy.context.active_object; knot.scale = (1, 1, 0.8); knot.data.materials.append(barkmat); bpy.ops.object.shade_smooth()
# pedúnculo curvo que entra en el hueco del rabito de la manzana
tube("ped", [HANG + Vector((0, 0, -0.004)), HANG + Vector((0.006, -0.003, -0.016)), APPLE_TOP + Vector((0, 0, -0.004))],
     [1.0, 0.85, 0.75], 0.0022, stemmat)

# ramillete de hojas del propio árbol alrededor del nudo
tree_bm = bmesh.new(); tree_bm.from_mesh(tree.data)
leaf_idx = [i for i, m in enumerate(tree.data.materials) if m and "leaves" in m.name]
lf = [f for f in tree_bm.faces if f.material_index in leaf_idx]
# zona de referencia: hojas en la parte trasera de la copa a altura parecida
ref = None
for f in lf:
    c = mw @ f.calc_center_median()
    if 1.5 < c.z < 1.9 and c.y > 0.3:
        ref = c; break
keep = [f for f in lf if ((mw @ f.calc_center_median()) - ref).length < 0.075] if ref else []
spur_bm = bmesh.new()
vmap = {}
for f in keep:
    vs = []
    for v in f.verts:
        if v.index not in vmap:
            vmap[v.index] = spur_bm.verts.new(mw @ v.co)
        vs.append(vmap[v.index])
    try:
        nf = spur_bm.faces.new(vs); nf.smooth = f.smooth
    except ValueError:
        pass
spur_bm.verts.ensure_lookup_table()
uvl_src = tree_bm.loops.layers.uv.active
uvl = spur_bm.loops.layers.uv.new("UVMap")
for f_src, f_dst in zip([f for f in keep], spur_bm.faces):
    for l_src, l_dst in zip(f_src.loops, f_dst.loops):
        l_dst[uvl].uv = l_src[uvl_src].uv
spur_me = bpy.data.meshes.new("spur"); spur_bm.to_mesh(spur_me); spur_bm.free(); tree_bm.free()
spur = bpy.data.objects.new("spur", spur_me); sc.collection.objects.link(spur)
for i in leaf_idx: spur.data.materials.append(tree.data.materials[i])
if ref is not None:
    cen = sum((v.co for v in spur_me.vertices), Vector()) / max(1, len(spur_me.vertices))
    for v in spur_me.vertices: v.co = v.co - cen
    spur.location = HANG + Vector((0.035, 0.03, 0.03))
    spur.rotation_euler = (0, 0, math.radians(35))
print("SPUR_FACES", len(spur_me.polygons))

# otras manzanas en el árbol y una en el suelo
import random
random.seed(4)
others = []
for k in range(5):
    o = import_apple(); o.name = f"apple_{k}"
    ang = random.uniform(0, 6.28)
    o.location = (HANG.x + math.cos(ang) * random.uniform(.5, 1.3), HANG.y + random.uniform(.2, 1.0), random.uniform(1.35, 1.9))
    o.rotation_euler = (random.uniform(-.2, .2), random.uniform(-.2, .2), ang)
    s = random.uniform(.9, 1.05); o.scale = (s, s, s)
o = import_apple(); o.location = (HANG.x + 0.55, HANG.y + 0.45, GZ); o.rotation_euler = (1.2, 0.3, 2.0)

# ---------- suelo de bosque (Poly Haven, CC0) ----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, GZ))
ground = bpy.context.active_object
gm, gb, gnt = principled("ground")
tc = gnt.nodes.new("ShaderNodeTexCoord"); mp = gnt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (22, 22, 22)
gnt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
def tex(path, nc=False):
    t = gnt.nodes.new("ShaderNodeTexImage"); t.image = img(path, nc); gnt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t
d = tex(os.path.join(A, "leaves", "Diffuse.jpg")); gnt.links.new(d.outputs["Color"], gb.inputs["Base Color"])
r = tex(os.path.join(A, "leaves", "Rough.jpg"), True); gnt.links.new(r.outputs["Color"], gb.inputs["Roughness"])
n = tex(os.path.join(A, "leaves", "nor_gl.jpg"), True); nm = gnt.nodes.new("ShaderNodeNormalMap")
gnt.links.new(n.outputs["Color"], nm.inputs["Color"])
h = tex(os.path.join(A, "leaves", "Displacement.jpg"), True); gbump = gnt.nodes.new("ShaderNodeBump"); gbump.inputs["Distance"].default_value = 0.02
gnt.links.new(h.outputs["Color"], gbump.inputs["Height"]); gnt.links.new(nm.outputs["Normal"], gbump.inputs["Normal"]); gnt.links.new(gbump.outputs["Normal"], gb.inputs["Normal"])
ground.data.materials.append(gm)

# ---------- luz: HDRI de bosque al atardecer + clave cálida + contra fría ----------
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; env = wn.new("ShaderNodeTexEnvironment"); env.image = img(os.path.join(A, "hdri", "dark_autumn_forest_2k.hdr"))
wmap = wn.new("ShaderNodeMapping"); wtc = wn.new("ShaderNodeTexCoord")
wmap.inputs["Rotation"].default_value = (0, 0, math.radians(200))
world.node_tree.links.new(wtc.outputs["Generated"], wmap.inputs["Vector"]); world.node_tree.links.new(wmap.outputs["Vector"], env.inputs["Vector"])
world.node_tree.links.new(env.outputs["Color"], wn["Background"].inputs["Color"]); wn["Background"].inputs["Strength"].default_value = 0.035
# la cámara ve negro puro detrás: fondo de estudio nocturno; el HDRI solo da reflejos suaves
lp = wn.new("ShaderNodeLightPath"); blk = wn.new("ShaderNodeBackground"); blk.inputs["Color"].default_value = (0, 0, 0, 1)
mixw = wn.new("ShaderNodeMixShader")
world.node_tree.links.new(lp.outputs["Is Camera Ray"], mixw.inputs["Fac"])
world.node_tree.links.new(wn["Background"].outputs["Background"], mixw.inputs[1]); world.node_tree.links.new(blk.outputs["Background"], mixw.inputs[2])
world.node_tree.links.new(mixw.outputs["Shader"], wn["World Output"].inputs["Surface"])

def area(name, loc, energy, color, size, target):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.color = color; l.size = size
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    tt = o.constraints.new("TRACK_TO"); tt.target = target; return o

# ---------- animación de la caída ----------
def ease_in(u): return u * u
pos, rot = {}, {}
for f in range(1, FRAMES + 1):
    if f <= F_REL:
        pos[f] = START.copy(); rot[f] = 0.0
    elif f <= F_HIT:
        u = (f - F_REL) / (F_HIT - F_REL)
        z = START.z - (START.z - RG) * ease_in(u)
        pos[f] = Vector((START.x + 0.03 * u, START.y - 0.02 * u, z)); rot[f] = 2.3 * u
    elif f <= F_HIT + 10:
        u = (f - F_HIT) / 10
        pos[f] = Vector((START.x + 0.03 + 0.03 * u, START.y - 0.02, RG + 0.045 * math.sin(u * math.pi))); rot[f] = 2.3 + 0.35 * u
    else:
        u = min(1, (f - F_HIT - 10) / (F_ROLL - F_HIT - 10)); e = 1 - (1 - u) ** 3
        d = 0.16 * e
        pos[f] = Vector((START.x + 0.06 + d, START.y - 0.02, RG)); rot[f] = 2.65 + d / R * 0.5

# la manzana pasa a ser independiente del pivote al soltarse
holder = bpy.data.objects.new("holder", None); sc.collection.objects.link(holder)
for f in range(1, FRAMES + 1):
    sc.frame_set(f)
    if f <= F_REL:
        sw = math.radians(4) * math.sin(f * 0.35) * (1 - f / F_REL * 0.3)
        pivot.rotation_euler = (sw * 0.3, sw, 0); pivot.keyframe_insert("rotation_euler", frame=f)
        apple.keyframe_insert("location", frame=f); apple.keyframe_insert("rotation_euler", frame=f)
pivot.keyframe_insert("rotation_euler", frame=F_REL + 1)

# tras soltarse: animar en espacio del mundo quitando el padre con un "child of" no hace falta,
# basta con mover el pivote: el pivote baja, gira y rueda llevándose la manzana
pivot.animation_data_clear(); apple.animation_data_clear()
apple.parent = None
apple.location = START
apple_rot0 = Euler((0, 0, math.radians(-58)))
for f in range(1, FRAMES + 1):
    p = pos[f]
    if f <= F_REL:
        sw = math.radians(5) * math.sin(f * 0.33) * (1 - f / F_REL * 0.4)
        # balanceo como péndulo desde el rabito
        off = START - HANG
        rm = Matrix.Rotation(sw, 3, "Y") @ Matrix.Rotation(sw * 0.4, 3, "X")
        p = HANG + rm @ off
        e = (rm.to_4x4() @ apple_rot0.to_matrix().to_4x4()).to_euler()
    else:
        e = (Matrix.Rotation(rot[f], 3, Vector((0.3, 1, 0.15)).normalized()) @ apple_rot0.to_matrix()).to_euler()
    apple.location = p; apple.rotation_euler = e
    apple.keyframe_insert("location", frame=f); apple.keyframe_insert("rotation_euler", frame=f)
for fc in apple.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"

# ---------- cámara que acompaña la caída ----------
target = bpy.data.objects.new("target", None); sc.collection.objects.link(target)
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 58; cam_d.sensor_width = 36
cam_d.dof.use_dof = True; cam_d.dof.focus_object = apple; cam_d.dof.aperture_fstop = 2.4
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
tt = cam.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"
zc = START.z
DIST = 1.05
for f in range(1, FRAMES + 1):
    za = pos[f].z
    zc += (za - zc) * (0.0 if f <= F_REL else 0.22)
    end = max(0.0, min(1.0, (f - F_HIT + 20) / 40))
    lift = 0.06 + 0.22 * (end * end * (3 - 2 * end))
    target.location = (pos[f].x - 0.13 + 0.05 * end, START.y, zc + 0.01)
    cam.location = (START.x - 0.13 + 0.05 * end, START.y - DIST + 0.15 * end, zc + lift)
    target.keyframe_insert("location", frame=f); cam.keyframe_insert("location", frame=f)

area("key", START + Vector((-1.4, -1.2, 1.2)), 22, (1.0, 0.86, 0.7), 0.9, apple)
area("rim", START + Vector((0.9, 0.9, 0.5)), 55, (1.0, 0.55, 0.4), 0.6, apple)
key_low = area("key_low", Vector((START.x - 1.2, START.y - 1.0, 0.7)), 18, (1.0, 0.82, 0.65), 1.0, apple)

# haz de luz que atraviesa la copa por detrás y cae sobre el punto de aterrizaje
beam_t = bpy.data.objects.new("beam_t", None); sc.collection.objects.link(beam_t)
beam_t.location = Vector((START.x + 0.05, START.y - 0.15, 0.2))
sl = bpy.data.lights.new("beam", "SPOT"); sl.energy = float(os.environ.get("BEAM", "2600")); sl.color = (1.0, 0.72, 0.42)
sl.spot_size = math.radians(22); sl.spot_blend = 0.3; sl.shadow_soft_size = 0.05
beam = bpy.data.objects.new("beam", sl); sc.collection.objects.link(beam)
beam.location = Vector((START.x + 0.9, START.y + 2.4, 4.4))
tt = beam.constraints.new("TRACK_TO"); tt.target = beam_t

# niebla volumétrica para que se vean los rayos
bpy.ops.mesh.primitive_cube_add(size=1, location=(START.x, START.y + 0.6, 2.2))
fog = bpy.context.active_object; fog.name = "fog"; fog.scale = (7, 9.5, 4.6)
fm = bpy.data.materials.new("fog"); fm.use_nodes = True
fnodes = fm.node_tree.nodes; fnodes.remove(fnodes["Principled BSDF"])
pv = fnodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = float(os.environ.get("FOG", "0.035"))
pv.inputs["Anisotropy"].default_value = 0.55; pv.inputs["Color"].default_value = (0.9, 0.85, 0.8, 1)
fm.node_tree.links.new(pv.outputs["Volume"], fnodes["Material Output"].inputs["Volume"])
fog.data.materials.append(fm)
fog.visible_shadow = False

# ---------- render ----------
r = sc.render; r.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = t; prefs.get_devices()
        if any(d.type == t for d in prefs.devices):
            for d in prefs.devices: d.use = d.type == t
            break
    except Exception as ex: print("device", t, ex)
sc.cycles.device = "GPU"
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
sc.cycles.volume_bounces = 0; sc.cycles.volume_step_rate = 4; sc.cycles.volume_max_steps = 256
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = float(os.environ.get("EXPO", "-0.2"))
r.resolution_x, r.resolution_y = 1600, 900
r.use_motion_blur = True; r.motion_blur_shutter = 0.35
r.image_settings.file_format = "WEBP"; r.image_settings.quality = 82

if MODE in ("still", "stillhq"):
    sc.cycles.samples = 48; r.resolution_percentage = 100 if MODE == "stillhq" else 50
    for fr in argv[1:]:
        sc.frame_set(int(fr)); r.filepath = os.path.join(ROOT, "test", f"t_{int(fr):03d}.webp")
        bpy.ops.render.render(write_still=True)
else:
    sc.cycles.samples = 64; r.resolution_percentage = 100
    r.filepath = os.path.join(ROOT, "frames", "f_")
    if len(argv) > 2: sc.frame_start, sc.frame_end = int(argv[1]), int(argv[2])
    bpy.ops.render.render(animation=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "scene.blend"))
