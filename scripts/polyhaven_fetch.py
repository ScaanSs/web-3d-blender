"""Descarga recursos CC0 de Poly Haven (modelos glTF, texturas o HDRI) a una carpeta.

Uso:
  python polyhaven_fetch.py search <texto> [models|textures|hdris]
  python polyhaven_fetch.py model   <id> <carpeta> [1k|2k|4k]      # glTF + .bin + texturas
  python polyhaven_fetch.py texture <id> <carpeta> [1k|2k]         # Diffuse, nor_gl, Rough (+Displacement)
  python polyhaven_fetch.py hdri    <id> <carpeta> [1k|2k|4k]

Ejemplos probados: food_apple_01, island_tree_02 (40 MB, solo para render), sakura_bark, rosewood_veneer1,
forest_leaves_02, forest_ground_04, dark_autumn_forest, studio_small_09.
"""
import json, os, sys, urllib.request

H = {"User-Agent": "web-render/1.0"}   # cliente genérico; nunca el correo del usuario

def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H)))

def dl(url, path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if os.path.exists(path):
        print("ya existe", path); return
    with urllib.request.urlopen(urllib.request.Request(url, headers=H)) as r, open(path, "wb") as f:
        f.write(r.read())
    print(path, os.path.getsize(path))

def main(a):
    cmd = a[0]
    if cmd == "search":
        kind = a[2] if len(a) > 2 else "models"
        for k, v in get(f"https://api.polyhaven.com/assets?t={kind}").items():
            text = " ".join([k] + v.get("tags", []) + v.get("categories", [])).lower()
            if a[1].lower() in text:
                print(k, v.get("polycount", ""), v.get("tags", [])[:6])
        return
    ident, out = a[1], a[2]; res = a[3] if len(a) > 3 else ("1k" if cmd != "hdri" else "2k")
    files = get(f"https://api.polyhaven.com/files/{ident}")
    if cmd == "model":
        g = files["gltf"][res]["gltf"]; dl(g["url"], os.path.join(out, ident + ".gltf"))
        for rel, v in g["include"].items():
            dl(v["url"], os.path.join(out, rel))
    elif cmd == "texture":
        for m in ("Diffuse", "nor_gl", "Rough", "Displacement"):
            if m in files and res in files[m]:
                e = files[m][res].get("jpg") or files[m][res].get("png")
                dl(e["url"], os.path.join(out, m + os.path.splitext(e["url"])[1]))
    elif cmd == "hdri":
        dl(files["hdri"][res]["hdr"]["url"], os.path.join(out, f"{ident}_{res}.hdr"))

if __name__ == "__main__":
    if len(sys.argv) < 3: print(__doc__); sys.exit(1)
    main(sys.argv[1:])
