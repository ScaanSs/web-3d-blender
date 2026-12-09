"""Genera AUTORIA.md con la huella SHA-256 de cada archivo de una web y la fecha.

Uso: python huellas.py <carpeta_web> <Autor> <FIRMA>
Ejemplo: python huellas.py C:/web/portafolio Scaan SCAAN-DFIC-2026-11-09
Ignora: backup/, assets/, __pycache__/, carpetas ocultas, AUTORIA.md y logs.
"""
import datetime, hashlib, os, sys

def main(root, author, sig):
    skip_dirs = {"backup", "assets", "__pycache__", "renders", "baked"}
    skip_files = {"AUTORIA.md"}
    rows = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in skip_dirs and not x.startswith("."))
        for f in sorted(files):
            if f in skip_files or f.endswith((".txt.log", ".log")) or f.startswith("log"):
                continue
            p = os.path.join(d, f); rel = os.path.relpath(p, root).replace("\\", "/")
            rows.append((rel, os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest()))
    total = hashlib.sha256("".join(h for *_, h in rows).encode()).hexdigest()
    now = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")
    out = [f"# Prueba de autoría", "", f"Autor: **{author}** · Firma: `{sig}` · Generado: {now}", "",
           "Huella digital (SHA-256) de cada archivo en la fecha indicada.", "",
           f"**Huella global del conjunto:** `{total}`", "", "| Archivo | Bytes | SHA-256 |", "|---|---:|---|"]
    out += [f"| `{r}` | {s} | `{h}` |" for r, s, h in rows]
    out += ["", "## Cómo reforzar la prueba", "",
            "1. Sella la fecha: repositorio de GitHub (commits fechados) o registro de propiedad intelectual (Safe Creative).",
            "2. Guarda una copia de este archivo y de los archivos fuente fuera del ordenador.",
            f"3. Si te copian: compara con estas huellas, busca la firma `{sig}` en su código y pide la retirada al hosting (DMCA).",
            "4. Regenera este archivo tras cada cambio de la web.", ""]
    open(os.path.join(root, "AUTORIA.md"), "w", encoding="utf-8").write("\n".join(out))
    print(len(rows), "archivos", total)

if __name__ == "__main__":
    if len(sys.argv) < 4: print(__doc__); sys.exit(1)
    main(*sys.argv[1:4])
