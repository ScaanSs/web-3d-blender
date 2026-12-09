# Objetos de la mesa de investigador para el portafolio de Scaan (Blender 4.2, Cycles).
# © Scaan — diseño original. Todos los derechos reservados.
# Uso: blender -b -P props.py -- [all|cork|pin|stamp|badge]
# Salida: img/cork.webp (textura sin costuras), img/pin.webp, img/stamp.webp, img/badge.webp (fondo transparente).
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), "img")
WHAT = (sys.argv[sys.argv.index("--") + 1:] or ["all"])[0] if "--" in sys.argv else "all"
SIG = "SCAAN-DFIC-2026-11-09"

# ---------------------------------------------------------------- corcho sin costuras (numpy)
def make_cork(size=512, seed=7):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    h = np.zeros((size, size), np.float32); tone = np.zeros((size, size), np.float32)
    # gránulos: elipses pequeñas repartidas con envoltura toroidal para que el borde case
    for _ in range(5200):
        cx, cy = rng.uniform(0, size, 2); r = rng.uniform(1.2, 5.5); ang = rng.uniform(0, math.pi)
        ex, ey = r * rng.uniform(0.6, 1.4), r
        x0, x1 = int(cx - 8), int(cx + 9); y0, y1 = int(cy - 8), int(cy + 9)
        ys = np.arange(y0, y1) % size; xs = np.arange(x0, x1) % size
        gx, gy = np.meshgrid(np.arange(x0, x1) - cx, np.arange(y0, y1) - cy)
        ca, sa = math.cos(ang), math.sin(ang)
        u = (gx * ca + gy * sa) / ex; v = (-gx * sa + gy * ca) / ey
        d = np.clip(1 - (u * u + v * v), 0, 1)
        sign = 1 if rng.random() < 0.75 else -1
        h[np.ix_(ys, xs)] += sign * d * rng.uniform(0.4, 1.0)
        tone[np.ix_(ys, xs)] += d * rng.uniform(-1, 1)
    # ruido fino periódico
    for k, a in ((3, 0.25), (7, 0.15), (19, 0.08)):
        ph = rng.uniform(0, 6.28, 4)
        h += a * (np.sin(2 * math.pi * k * xx / size + ph[0]) * np.sin(2 * math.pi * k * yy / size + ph[1]))
    h = (h - h.min()) / (h.max() - h.min())
    # luz rasante desde arriba a la izquierda
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0))
    shade = np.clip(0.78 - (gx + gy) * 2.6, 0.45, 1.15)
    base = np.array([0.72, 0.52, 0.32]); dark = np.array([0.45, 0.29, 0.15]); light = np.array([0.86, 0.68, 0.45])
    t = np.clip(tone * 0.5 + 0.5, 0, 1)[..., None]
    col = dark * (1 - t) + light * t
    col = col * 0.55 + base * 0.45
    col *= shade[..., None]
    col *= (0.88 + 0.24 * h)[..., None]
    rgba = np.concatenate([np.clip(col, 0, 1), np.ones((size, size, 1))], -1)
    img = bpy.data.images.new("cork", size, size, alpha=False)
    img.pixels.foreach_set(np.flipud(rgba).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(OUT, "cork.webp"); img.file_format = "WEBP"
    bpy.context.scene.render.image_settings.quality = 80
    img.save()
    print("CORK", os.path.getsize(os.path.join(OUT, "cork.webp")))

# ---------------------------------------------------------------- utilidades de escena
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 128; sc.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = d.type == t
                break
        except Exception: pass
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.30, 0.27, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    sc["copyright"] = "© Scaan"; sc["signature"] = SIG
    return sc

def mat(name, color, metal=0.0, rough=0.5, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Subsurface Weight"].default_value = sss
    return m, b, m.node_tree

def add_noise_rough(nt, b, scale=80, lo=0.15, hi=0.45):
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])

def lathe(name, prof, segs, material, z_axis=True):
    bm = bmesh.new(); rows = []
    for i in range(segs):
        th = i / segs * math.tau; c, s = math.cos(th), math.sin(th)
        rows.append([bm.verts.new((r * c, r * s, z)) for r, z in prof])
    P = len(prof)
    for i in range(segs):
        a, b2 = rows[i], rows[(i + 1) % segs]
        for j in range(P - 1): bm.faces.new((a[j], a[j + 1], b2[j + 1], b2[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(material)
    return o

def light(name, loc, energy, size, target=(0, 0, 0), color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    t = bpy.data.objects.new(name + "_t", None); bpy.context.scene.collection.objects.link(t); t.location = target
    c = o.constraints.new("TRACK_TO"); c.target = t

def camera(loc, target, lens=80, ortho=None):
    cd = bpy.data.cameras.new("cam"); cd.lens = lens
    if ortho: cd.type = "ORTHO"; cd.ortho_scale = ortho
    cam = bpy.data.objects.new("cam", cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
    cam.location = loc; t = bpy.data.objects.new("cam_t", None); bpy.context.scene.collection.objects.link(t); t.location = target
    c = cam.constraints.new("TRACK_TO"); c.target = t

def render(name, w, h):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "WEBP"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.quality = 88
    sc.render.filepath = os.path.join(OUT, name + ".webp"); bpy.ops.render.render(write_still=True)
    print("RENDER", name, os.path.getsize(os.path.join(OUT, name + ".webp")))

# ---------------------------------------------------------------- chincheta
def make_pin():
    reset()
    plastic, pb, pnt = mat("pin_plastic", (0.62, 0.04, 0.03), 0.0, 0.18, coat=0.6, sss=0.15)
    steel, sb, snt = mat("pin_steel", (0.8, 0.8, 0.82), 1.0, 0.25)
    # cabeza redondeada, cuello, platillo
    prof = [(0.0, 0.62), (0.16, 0.6), (0.25, 0.53), (0.28, 0.44), (0.26, 0.36), (0.16, 0.31), (0.12, 0.24), (0.11, 0.14),
            (0.2, 0.1), (0.3, 0.07), (0.33, 0.04), (0.31, 0.0), (0.0, 0.0)]
    lathe("pin_head", prof, 96, plastic)
    lathe("pin_needle", [(0.0, 0.0), (0.03, 0.0), (0.03, -0.25), (0.0, -0.32)], 24, steel)
    # sombra sobre el corcho: un plano capturador de sombras
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); pl = bpy.context.active_object; pl.is_shadow_catcher = True
    for o in bpy.context.scene.objects:
        if o.name.startswith("pin_"): o.rotation_euler = (math.radians(-14), math.radians(10), 0)
    light("key", (-2.2, -2.5, 3.6), 260, 1.6); light("fill", (2.5, 1, 1.5), 60, 2)
    camera((0, -2.2, 4.2), (0, 0, 0.25), lens=85)
    render("pin", 160, 160)

# ---------------------------------------------------------------- sello de goma
def make_stamp():
    reset()
    wood, wb, wnt = mat("stamp_wood", (0.32, 0.16, 0.07), 0.0, 0.4, coat=0.55)
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    for f, sock, nc in (("wood_Diffuse.jpg", "Base Color", False), ("wood_Rough.jpg", "Roughness", True)):
        t = wnt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "assets", f)); t.projection = "BOX"; t.projection_blend = 0.3
        if nc: t.image.colorspace_settings.name = "Non-Color"
        mp = wnt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.9, 0.9, 0.25)
        wnt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); wnt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); wnt.links.new(t.outputs["Color"], wb.inputs[sock])
    brass, bb, bnt = mat("stamp_brass", (0.78, 0.56, 0.27), 1.0, 0.3); add_noise_rough(bnt, bb, 60, 0.2, 0.42)
    rubber, rb, _ = mat("stamp_rubber", (0.42, 0.04, 0.035), 0.0, 0.85)
    block, kb, _ = mat("stamp_block", (0.08, 0.06, 0.05), 0.0, 0.5, coat=0.4)
    # mango torneado
    handle = [(0.0, 2.25), (0.2, 2.24), (0.34, 2.15), (0.4, 2.0), (0.38, 1.85), (0.24, 1.7), (0.17, 1.5), (0.16, 1.2), (0.2, 1.02),
              (0.26, 0.92), (0.26, 0.86), (0.0, 0.86)]
    lathe("stamp_handle", handle, 96, wood)
    lathe("stamp_ferrule", [(0.0, 0.86), (0.3, 0.86), (0.33, 0.8), (0.33, 0.7), (0.3, 0.66), (0.0, 0.66)], 96, brass)
    # bloque y goma (rectangulares con bisel)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.42)); b = bpy.context.active_object; b.name = "stamp_block"
    b.scale = (1.5, 0.75, 0.44); bpy.ops.object.transform_apply(scale=True)
    bv = b.modifiers.new("bevel", "BEVEL"); bv.width = 0.06; bv.segments = 4; b.data.materials.append(block); bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.12)); r = bpy.context.active_object; r.name = "stamp_rubber"
    r.scale = (1.44, 0.7, 0.16); bpy.ops.object.transform_apply(scale=True)
    bv = r.modifiers.new("bevel", "BEVEL"); bv.width = 0.02; bv.segments = 2; r.data.materials.append(rubber)
    root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("stamp_"): o.parent = root
    root.rotation_euler = (math.radians(8), math.radians(-14), math.radians(22))
    light("key", (-3, -4, 5), 650, 3.5, (0, 0, 1)); light("rim", (3, 3, 3), 350, 2, (0, 0, 1), (1, 0.9, 0.8)); light("fill", (3, -3, 1), 120, 3, (0, 0, 1))
    camera((0, -7.5, 3.0), (0, 0, 1.05), lens=70)
    render("stamp", 520, 640)

# ---------------------------------------------------------------- placa de SS Manager en funda de cuero
def make_badge():
    reset()
    leather, lb, lnt = mat("leather", (0.045, 0.026, 0.016), 0.0, 0.72, coat=0.0)
    tc = lnt.nodes.new("ShaderNodeTexCoord"); vo = lnt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 90
    lnt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    bump = lnt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35
    lnt.links.new(vo.outputs["Distance"], bump.inputs["Height"]); lnt.links.new(bump.outputs["Normal"], lb.inputs["Normal"])
    brass, bb, bnt = mat("badge_brass", (0.8, 0.58, 0.28), 1.0, 0.28); add_noise_rough(bnt, bb, 40, 0.18, 0.4)
    dark, db, _ = mat("badge_enamel", (0.06, 0.12, 0.08), 0.0, 0.35, coat=1.0)
    ink, ib, _ = mat("badge_letters", (0.85, 0.66, 0.34), 1.0, 0.22)
    # funda: rectángulo redondeado con costura
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); w = bpy.context.active_object; w.name = "wallet"
    w.scale = (2.0, 2.7, 0.12); bpy.ops.object.transform_apply(scale=True)
    bv = w.modifiers.new("bevel", "BEVEL"); bv.width = 0.25; bv.segments = 8; bv.limit_method = "ANGLE"
    w.data.materials.append(leather); bpy.ops.object.shade_smooth()
    # escudo: estrella de 7 puntas extruida, con biselado
    pts = []
    for k in range(14):
        a = math.pi / 2 + k / 14 * math.tau; rr = 0.88 if k % 2 == 0 else 0.6
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in pts]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, 0.09), verts=top)
    me = bpy.data.meshes.new("star"); bm.to_mesh(me); bm.free()
    st = bpy.data.objects.new("star", me); bpy.context.scene.collection.objects.link(st); me.materials.append(brass)
    st.location = (0, 0.25, 0.12); bv = st.modifiers.new("bevel", "BEVEL"); bv.width = 0.035; bv.segments = 4
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.42, depth=0.04, location=(0, 0.25, 0.225)); c = bpy.context.active_object
    c.data.materials.append(dark); c.name = "enamel"; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.03, location=(0, 0.25, 0.24)); t = bpy.context.active_object
    t.data.materials.append(brass); bpy.ops.object.shade_smooth()
    def text(body, size, loc, mat_, ext=0.012):
        bpy.ops.object.text_add(location=loc); tx = bpy.context.active_object; tx.data.body = body; tx.data.size = size
        tx.data.align_x = "CENTER"; tx.data.align_y = "CENTER"; tx.data.extrude = ext; tx.data.materials.append(mat_)
        return tx
    text("SS", 0.32, (0, 0.27, 0.25), ink)
    # cinta inferior con el nombre
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.62, 0.16)); rb = bpy.context.active_object
    rb.scale = (1.3, 0.3, 0.06); bpy.ops.object.transform_apply(scale=True)
    bv = rb.modifiers.new("bevel", "BEVEL"); bv.width = 0.05; bv.segments = 3; rb.data.materials.append(brass)
    text("SCAAN", 0.17, (0, -0.62, 0.2), dark, 0.01)
    text("SS MANAGER", 0.11, (0, -1.02, 0.07), ink, 0.004)
    text("EXPEDIENTE · " + SIG[-10:], 0.06, (0, -1.2, 0.07), ink, 0.003)
    root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
    for o in list(bpy.context.scene.objects):
        if o.type in ("MESH", "FONT"): o.parent = root
    root.rotation_euler = (math.radians(-34), math.radians(8), math.radians(-12))
    light("key", (-3, -3, 5), 700, 2.5); light("rim", (3, 2, 2), 300, 2, (0, 0, 0), (1, 0.9, 0.8)); light("fill", (2, -4, 1), 100, 3)
    camera((0, -1.4, 8), (0, -0.15, 0), lens=88)
    render("badge", 560, 640)

if WHAT in ("all", "cork"): make_cork()
if WHAT in ("all", "pin"): make_pin()
if WHAT in ("all", "stamp"): make_stamp()
if WHAT in ("all", "badge"): make_badge()
