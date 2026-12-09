# Lupa de latón y palisandro para el portafolio de Scaan (Blender 4.2).
# © Scaan — diseño original. Todos los derechos reservados.
# Uso: blender -b -P lupa.py -- [preview|export]
# Ejes: el cristal queda en el plano XZ mirando a -Y (en glTF: plano XY mirando a +Z);
#       el mango va a lo largo de +Z (en glTF: +Y), de z=1.05 a z=3.52, como en la escena de three.js.
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
MODE = (sys.argv[sys.argv.index("--") + 1:] or ["preview"])[0] if "--" in sys.argv else "preview"
SIGNATURE = "SCAAN-DFIC-LUPA-2026-11-09"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    return m

M_BRASS = mat("brass", (0.80, 0.58, 0.28), 1.0, 0.22)
M_BRASS_DARK = mat("brass_dark", (0.42, 0.29, 0.12), 1.0, 0.42)
M_ENGRAVE = mat("engrave", (0.16, 0.10, 0.04), 1.0, 0.55)
M_GLASS = mat("glass", (0.95, 1.0, 0.97), 0.0, 0.0)
M_GLASS_EDGE = mat("glass_edge", (0.55, 0.78, 0.66), 0.0, 0.08)

# madera real (Poly Haven, CC0) con UV cilíndrica
M_WOOD = bpy.data.materials.new("wood"); M_WOOD.use_nodes = True
wn = M_WOOD.node_tree.nodes; wl = M_WOOD.node_tree.links; wb = wn["Principled BSDF"]
def wtex(f, nc=False):
    t = wn.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(ASSETS, f))
    if nc: t.image.colorspace_settings.name = "Non-Color"
    if t.image.size[0] > 512: t.image.scale(512, 512)
    return t
d = wtex("wood_Diffuse.jpg"); wl.new(d.outputs["Color"], wb.inputs["Base Color"])
r = wtex("wood_Rough.jpg", True); wl.new(r.outputs["Color"], wb.inputs["Roughness"])
n = wtex("wood_nor_gl.jpg", True); nm = wn.new("ShaderNodeNormalMap"); wl.new(n.outputs["Color"], nm.inputs["Color"]); wl.new(nm.outputs["Normal"], wb.inputs["Normal"])
wb.inputs["Coat Weight"].default_value = 0.8; wb.inputs["Coat Roughness"].default_value = 0.15

def obj_from_bm(name, bm, material, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(material)
    return o

def revolve(name, profile, segs, axis, material, disp=None, closed=True, uv_len=None):
    """Torno: gira un perfil (r, a) alrededor del eje 'Y' o 'Z'. disp(theta, a, r) -> dr para moleteado."""
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new("UVMap")
    rows = []
    for i in range(segs):
        th = i / segs * math.tau; c, s = math.cos(th), math.sin(th); row = []
        for (rr, a) in profile:
            rr2 = rr + (disp(th, a, rr) if disp else 0)
            co = (rr2 * c, a, rr2 * s) if axis == "Y" else (rr2 * c, rr2 * s, a)
            row.append(bm.verts.new(co))
        rows.append(row)
    P = len(profile); last = P if closed else P - 1
    for i in range(segs):
        a_row, b_row = rows[i], rows[(i + 1) % segs]
        for j in range(last):
            j2 = (j + 1) % P
            f = bm.faces.new((a_row[j], a_row[j2], b_row[j2], b_row[j]))
            for l, (u, k, kk) in zip(f.loops, [(i, j, j), (i, j2, j + 1), (i + 1, j2, j + 1), (i + 1, j, j)]):
                if uv_len: l[uvl].uv = (u / segs * 2, profile[k][1] / uv_len)
                else: l[uvl].uv = (u / segs, kk / last)   # UV para hornear: vuelta completa x perfil
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj_from_bm(name, bm, material)

# ---------- aro de latón con banda moleteada ----------
def lin(a, b, n): return [a + (b - a) * k / n for k in range(n + 1)]
rim_prof = [(0.905, -0.035), (0.93, -0.07), (0.96, -0.104), (1.0, -0.113), (1.04, -0.113), (1.072, -0.1), (1.095, -0.078), (1.1, -0.06)]
rim_prof += [(1.1, a) for a in lin(-0.05, 0.05, 24)]
rim_prof += [(1.1, 0.06), (1.095, 0.078), (1.072, 0.1), (1.04, 0.113), (1.0, 0.113), (0.96, 0.104), (0.93, 0.07), (0.905, 0.035)]
N_KNURL = 120
def knurl(th, a, rr):
    if abs(a) > 0.051 or rr < 1.099: return 0
    k = 0.05 * 2
    u = (th / math.tau * N_KNURL + a / k * 3) % 1; v = (th / math.tau * N_KNURL - a / k * 3) % 1
    tri = lambda x: 1 - abs(2 * x - 1)
    return 0.007 * min(tri(u), tri(v)) - 0.003
rim = revolve("rim", rim_prof, 600, "Y", M_BRASS, disp=knurl)

# filetes interiores que sujetan el cristal (delante y detrás)
for nm, a in (("bezel_front", -0.06), ("bezel_back", 0.06)):
    prof = [(0.9 + 0.03 * math.cos(t / 12 * math.tau), a + 0.03 * math.sin(t / 12 * math.tau)) for t in range(12)]
    revolve(nm, prof, 160, "Y", M_BRASS_DARK)

# borde verdoso del cristal (como el vidrio crown real) y la lente biconvexa
edge = [(0.905 + 0.045 * math.cos(t / 10 * math.tau), 0.045 * math.sin(t / 10 * math.tau)) for t in range(10)]
revolve("glass_edge", edge, 160, "Y", M_GLASS_EDGE)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.92)
lens = bpy.context.active_object; lens.name = "lens"; lens.scale = (1, 0.13, 1)
bpy.ops.object.transform_apply(scale=True); bpy.ops.object.shade_smooth(); lens.data.materials.append(M_GLASS)

# ---------- inscripción grabada en la cara del aro ----------
bpy.ops.curve.primitive_bezier_circle_add(radius=1.012)
circ = bpy.context.active_object; circ.name = "text_path"
bpy.ops.object.text_add()
tx = bpy.context.active_object; tx.name = "engraving"
tx.data.body = "SCAAN · EXPEDIENTE · SS MANAGER · SCAAN · EXPEDIENTE · SS MANAGER · "
tx.data.size = 0.052; tx.data.extrude = 0.0035; tx.data.space_character = 1.12
tx.data.follow_curve = circ; tx.data.align_y = "CENTER"
bpy.ops.object.select_all(action="DESELECT"); tx.select_set(True); bpy.context.view_layer.objects.active = tx
bpy.ops.object.convert(target="MESH")
tx = bpy.context.active_object; tx.data.materials.clear(); tx.data.materials.append(M_ENGRAVE)
tx.matrix_world = Matrix.Translation((0, -0.1165, 0)) @ Matrix.Rotation(math.radians(90), 4, "X")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.data.objects.remove(circ)

# ---------- mango torneado: virola de latón, empuñadura de palisandro, remate ----------
collar_prof = [(0.0, 1.0), (0.075, 1.0), (0.075, 1.05), (0.085, 1.18), (0.12, 1.28), (0.135, 1.33), (0.14, 1.4), (0.118, 1.43),
               (0.118, 1.455), (0.15, 1.47), (0.165, 1.52), (0.17, 1.6), (0.162, 1.64), (0.15, 1.665), (0.0, 1.665)]
revolve("collar", collar_prof, 128, "Z", M_BRASS, closed=False)
# anillos finos de latón en la virola
for nm, z in (("ring_a", 1.38), ("ring_b", 1.56)):
    prof = [(0.142 + 0.012 * math.cos(t / 10 * math.tau) + (0.03 if z > 1.5 else 0), z + 0.012 * math.sin(t / 10 * math.tau)) for t in range(10)]
    revolve(nm, prof, 128, "Z", M_BRASS_DARK)
grip_pts = [(0.0, 1.665), (0.15, 1.665), (0.19, 1.74), (0.212, 1.86), (0.218, 2.0), (0.205, 2.18), (0.188, 2.36), (0.186, 2.45),
            (0.196, 2.6), (0.214, 2.78), (0.232, 2.96), (0.236, 3.06), (0.225, 3.2), (0.2, 3.28), (0.165, 3.32), (0.0, 3.32)]
# acanaladuras torneadas en la madera
def grooves(th, a, rr):
    g = 0
    for z0 in (1.82, 1.86, 3.12, 3.16): g -= 0.009 * math.exp(-((a - z0) / 0.008) ** 2)
    return g if rr > 0.05 else 0
dense = []
for (r0, z0), (r1, z1) in zip(grip_pts[:-1], grip_pts[1:]):
    steps = max(1, int(abs(z1 - z0) / 0.022)) if r0 > 0 and r1 > 0 else 1
    for k in range(steps): t = k / steps; dense.append((r0 + (r1 - r0) * t, z0 + (z1 - z0) * t))
dense.append(grip_pts[-1])
revolve("grip", dense, 128, "Z", M_WOOD, disp=grooves, closed=False, uv_len=0.9)
cap_prof = [(0.0, 3.3), (0.165, 3.3), (0.182, 3.335), (0.178, 3.37), (0.15, 3.395), (0.128, 3.41), (0.1, 3.45), (0.07, 3.49), (0.04, 3.51), (0.0, 3.525)]
revolve("cap", cap_prof, 128, "Z", M_BRASS, closed=False)

# firma de autoría dentro del archivo 3D
for o in bpy.data.objects: o["author"] = "Scaan"; o["signature"] = SIGNATURE
sc["copyright"] = "© Scaan. Diseño original de la lupa. Todos los derechos reservados."
sc["signature"] = SIGNATURE

# ---------- latón envejecido: se hornea a texturas (color + rugosidad) para la web ----------
def setup_cycles(samples):
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = samples
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = d.type == t
                return
        except Exception: pass

def brass_nodes(nt, dark):
    N = nt.nodes; L = nt.links
    tc = N.new("ShaderNodeTexCoord")
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 24; ao.only_local = True; ao.inputs["Distance"].default_value = 0.03
    # tono: latón pulido con zonas algo más apagadas
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 3.5; big.inputs["Detail"].default_value = 4
    L.new(tc.outputs["Object"], big.inputs["Vector"])
    tone = N.new("ShaderNodeValToRGB")
    tone.color_ramp.elements[0].position = 0.35; tone.color_ramp.elements[0].color = (0.50, 0.35, 0.15, 1)
    tone.color_ramp.elements[1].position = 0.7; tone.color_ramp.elements[1].color = (0.78, 0.58, 0.29, 1)
    L.new(big.outputs["Fac"], tone.inputs["Fac"])
    # pátina oscura en surcos, moleteado y letras (donde la oclusión es alta)
    cav = N.new("ShaderNodeValToRGB")
    cav.color_ramp.elements[0].position = 0.72; cav.color_ramp.elements[0].color = (1, 1, 1, 1)
    cav.color_ramp.elements[1].position = 0.97; cav.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(ao.outputs["AO"], cav.inputs["Fac"])
    patina = N.new("ShaderNodeMix"); patina.data_type = "RGBA"
    patina.inputs[7].default_value = (0.13, 0.11, 0.055, 1)
    L.new(cav.outputs["Color"], patina.inputs["Factor"]); L.new(tone.outputs["Color"], patina.inputs[6])
    color = patina.outputs[2]
    if dark:
        mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
        mul.inputs[7].default_value = (0.62, 0.6, 0.55, 1); L.new(color, mul.inputs[6]); color = mul.outputs[2]
    # rugosidad: marcas de pulido circulares + manoseo + surcos mates
    rings = N.new("ShaderNodeTexWave"); rings.wave_type = "RINGS"; rings.inputs["Scale"].default_value = 240
    rings.inputs["Distortion"].default_value = 7; rings.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], rings.inputs["Vector"])
    smudge = N.new("ShaderNodeTexNoise"); smudge.inputs["Scale"].default_value = 2.2; smudge.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], smudge.inputs["Vector"])
    fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 400; fine.inputs["Detail"].default_value = 2
    L.new(tc.outputs["Object"], fine.inputs["Vector"])
    def mad(a, b, c):
        n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY_ADD"
        if isinstance(a, float): n.inputs[0].default_value = a
        else: L.new(a, n.inputs[0])
        n.inputs[1].default_value = b
        if isinstance(c, float): n.inputs[2].default_value = c
        else: L.new(c, n.inputs[2])
        return n.outputs[0]
    sm = N.new("ShaderNodeMapRange"); sm.inputs["From Min"].default_value = 0.45; sm.inputs["From Max"].default_value = 0.7
    L.new(smudge.outputs["Fac"], sm.inputs["Value"])
    r = mad(rings.outputs["Fac"], 0.1, 0.13)
    r = mad(sm.outputs["Result"], 0.16, r)
    r = mad(fine.outputs["Fac"], 0.06, r)
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L.new(ao.outputs["AO"], inv.inputs[1])
    r = mad(inv.outputs[0], 0.5, r)
    rg = N.new("ShaderNodeCombineColor"); [L.new(r, rg.inputs[k]) for k in range(3)]
    return color, rg.outputs["Color"]

BAKE_DIR = os.path.join(HERE, "baked"); os.makedirs(BAKE_DIR, exist_ok=True)
def bake_brass(o, w, h, dark=False):
    m = bpy.data.materials.new(o.name + "_bake"); m.use_nodes = True; nt = m.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    col_s, rough_s = brass_nodes(nt, dark)
    imgnode = nt.nodes.new("ShaderNodeTexImage")
    o.data.materials.clear(); o.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    paths = {}
    for kind, sock, data in (("col", col_s, False), ("rough", rough_s, True)):
        img = bpy.data.images.new(f"{o.name}_{kind}", w, h, is_data=data)
        imgnode.image = img; nt.nodes.active = imgnode
        nt.links.new(sock, em.inputs["Color"])
        bpy.ops.object.bake(type="EMIT", margin=4)
        p = os.path.join(BAKE_DIR, f"{o.name}_{kind}.jpg")
        img.filepath_raw = p; img.file_format = "JPEG"; img.save(); paths[kind] = p
    # material final con las texturas horneadas
    f = bpy.data.materials.new("brass_" + o.name); f.use_nodes = True
    fn = f.node_tree.nodes; fb = fn["Principled BSDF"]
    tc_ = fn.new("ShaderNodeTexImage"); tc_.image = bpy.data.images.load(paths["col"])
    tr_ = fn.new("ShaderNodeTexImage"); tr_.image = bpy.data.images.load(paths["rough"]); tr_.image.colorspace_settings.name = "Non-Color"
    f.node_tree.links.new(tc_.outputs["Color"], fb.inputs["Base Color"])
    f.node_tree.links.new(tr_.outputs["Color"], fb.inputs["Roughness"])
    fb.inputs["Metallic"].default_value = 1.0
    o.data.materials.clear(); o.data.materials.append(f)

if MODE in ("export", "preview"):
    setup_cycles(24)
    sizes = {"rim": (2048, 256), "collar": (512, 256), "cap": (512, 128), "bezel_front": (1024, 64), "bezel_back": (1024, 64),
             "ring_a": (512, 64), "ring_b": (512, 64)}
    for name, (w, h) in sizes.items():
        bake_brass(bpy.data.objects[name], w, h, dark=name.startswith(("bezel", "ring")))
    print("BAKED")

if MODE == "export":
    out = os.path.join(os.path.dirname(HERE), "img", "lupa.glb")
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_copyright="© Scaan — todos los derechos reservados (" + SIGNATURE + ")",
                              export_extras=True, export_apply=True, export_image_format="WEBP", export_image_quality=82,
                              export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10, export_draco_texcoord_quantization=12,
                              export_yup=True, export_materials="EXPORT", export_texcoords=True, export_normals=True)
    print("EXPORTED", out, os.path.getsize(out))
else:
    # foto de estudio para revisar el modelo
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.06, 0.045, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    for nm_, loc, e, sz in (("key", (-3, -5, 4), 900, 3), ("rim", (4, 3, 2), 500, 2), ("fill", (3, -4, -2), 200, 3)):
        l = bpy.data.lights.new(nm_, "AREA"); l.energy = e; l.size = sz
        o = bpy.data.objects.new(nm_, l); sc.collection.objects.link(o); o.location = loc
        c = o.constraints.new("TRACK_TO"); c.target = rim
    root = bpy.data.objects.new("root", None); sc.collection.objects.link(root)
    for o in list(sc.objects):
        if o.type == "MESH":
            o.parent = root
            if o.name in ("collar", "ring_a", "ring_b", "grip", "cap"):
                o.matrix_parent_inverse = Matrix.Rotation(-math.pi * 0.75, 4, "Y")
    root.rotation_euler = (math.radians(8), 0, math.radians(-18))
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 70
    cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (1.6, -11, -0.6); c = cam.constraints.new("TRACK_TO"); c.target = root
    tgt = bpy.data.objects.new("tgt", None); sc.collection.objects.link(tgt); tgt.location = (0.9, 0, -0.9); c.target = tgt
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = d.type == t
                break
        except Exception: pass
    M_GLASS.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 1.0
    sc.view_settings.view_transform = "AgX"
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.render.filepath = os.path.join(HERE, "preview.png")
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "lupa.blend"))
