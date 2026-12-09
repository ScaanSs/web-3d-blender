"""Crea una copia de un GLB como script (base64) para que la web funcione abierta con doble clic (file://),
o un .txt en base64 para publicarlo como artifact de Claude (que no sirve .glb).

Uso: python glb_to_js.py <modelo.glb> [NOMBRE_VARIABLE] [--txt]
  -> modelo.glb.js con:  window.NOMBRE_VARIABLE = "...";   (por defecto MODEL_GLB)
  -> con --txt: modelo.b64.txt con el base64 en bruto
"""
import base64, os, sys

def main(path, var="MODEL_GLB", txt=False):
    data = base64.b64encode(open(path, "rb").read()).decode()
    if txt:
        out = os.path.splitext(path)[0] + ".b64.txt"; open(out, "w").write(data)
    else:
        out = path + ".js"
        open(out, "w").write(f'/* Copia del modelo para abrir la web sin servidor. */\nwindow.{var}="{data}";\n')
    print(out, os.path.getsize(out))

if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--txt"]
    if not a: print(__doc__); sys.exit(1)
    main(a[0], a[1] if len(a) > 1 else "MODEL_GLB", "--txt" in sys.argv)
