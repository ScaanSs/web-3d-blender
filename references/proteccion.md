# Protección de autoría de una web

Nadie puede impedir técnicamente que se copie una web, porque el navegador descarga el código. El objetivo es poder **demostrar** la autoría y reclamar (DMCA al hosting, registro de propiedad intelectual).

## Qué añadir (con una firma única, por ejemplo `AUTOR-PROYECTO-AAAA-MM-DD`)

1. Comentario de copyright justo después de `<!DOCTYPE html>`: autor, qué cubre (diseño, código, textos, modelos 3D), prohibición de copia y adaptación, y la firma.
2. Metadatos: `<meta name="author">`, `<meta name="copyright">`, `<meta name="AUTOR-signature">`, `<link rel="license" href="LICENSE.txt">` y JSON-LD `CreativeWork` con `author`, `copyrightHolder`, `copyrightYear`, `dateCreated`, `license` e `identifier`.
3. Atributos `data-author` y `data-signature` en `<html>`, y la variable CSS `--autor-signature` en `:root`.
4. Marca de agua invisible en el texto del pie (sobrevive al copiar y pegar). Hay que ponerla también en `data-en` si la web cambia de idioma:
   ```python
   def zw(t): bits = "".join(f"{ord(c):08b}" for c in t); return "⁠" + "".join("​" if b == "0" else "‌" for b in bits) + "⁠"
   ```
5. Aviso en la consola (`console.log` con estilo) con la firma.
6. Pie visible: "© AAAA Autor · Diseño y código originales · Todos los derechos reservados" + enlace a Licencia.
7. Modelos 3D: `export_copyright` del glTF, propiedades por objeto y, si encaja, una inscripción grabada en el propio modelo.
8. `LICENSE.txt`: todos los derechos reservados; se permite solo visitar la web; lista de recursos de terceros con su licencia (Google Fonts OFL, three.js MIT, Poly Haven CC0, logos de terceros) y contacto para permisos.
9. `AUTORIA.md`: SHA-256 de cada archivo + huella global + fecha, la lista de firmas y los pasos para reclamar. Se genera con `scripts/huellas.py` y se regenera tras cada cambio.

## Recomendaciones para el usuario

- Sellar la fecha: subir a un repositorio de GitHub (commits fechados) o registrar en Safe Creative.
- Guardar `AUTORIA.md` y `_blender/` fuera del PC.
- **No subir** `_blender/` ni `AUTORIA.md` al hosting: los archivos fuente son la prueba precisamente porque solo los tiene el autor.
- No bloquear el clic derecho ni congelar DevTools: molesta y no protege. La ofuscación fuerte (con bloqueo de dominio), la CSP estricta, las funciones de servidor y la publicación segura en Cloudflare están en el skill `proteger-web`; úsalo al publicar.
- Hacer cambios idempotentes (comprobar si la firma ya está) y guardar copia de los HTML antes de tocarlos (`_blender/backup/`).
