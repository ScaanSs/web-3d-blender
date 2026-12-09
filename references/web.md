# Integración web: patrones probados

## Secuencia de fotogramas que avanza con el scroll

```html
<canvas id="film"></canvas><div class="shade"></div>   <!-- fixed, z-index bajo; el contenido va encima -->
```
```js
const N = 150, F_REL = 18, F_HIT = 96;
const frameAt = q => q < .035 ? 1 + (F_REL - 1) * (q / .035)                 // arranque corto
  : q < .9 ? F_REL + (F_HIT - F_REL) * ((q - .035) / (.9 - .035))             // caída a lo largo de la página
  : F_HIT + (N - F_HIT) * Math.min(1, (q - .9) / .1);                          // aterrizaje en el pie
// cover centrado en el sujeto (≈68 % del ancho del render); en vertical se centra
function draw(img) { const W = film.width, H = film.height, s = Math.max(W / img.naturalWidth, H / img.naturalHeight);
  const dw = img.naturalWidth * s, dh = img.naturalHeight * s, tgt = W / H < 1 ? .5 : .68;
  let x = W * tgt - dw * .68; x = Math.min(0, Math.max(W - dw, x)); ctx.drawImage(img, x, (H - dh) / 2, dw, dh); }
```
- Progreso = `scrollY / (scrollHeight - innerHeight)`, suavizado con `p += (target - p) * .12` en un bucle `requestAnimationFrame`.
- Si el fotograma aún no ha cargado, dibuja el cargado más cercano.
- Carga primero el fotograma 1 (`fetchPriority="high"`), luego 1 de cada 8, luego 1 de cada 4, y así hasta todos, en tandas de 6 cada 60 ms. Muestra una barra fina de progreso.
- Legibilidad:
  - escritorio: degradado izquierda → derecha de `rgba(11,9,8,.88)` a transparente hacia el 75 %;
  - móvil: degradado de arriba abajo.
  - Las filas y tarjetas sin fondo opaco, con `text-shadow` fuerte.
- Contenido en móvil: coloca el texto final donde no tape al sujeto (por ejemplo arriba, con el pie abajo).
- 150 WebP a 1600×900 ≈ 6–8 MB.

## Modelo GLB en three.js

```html
<script>  // importmap: vendor/ en hosting; CDN si se abre con doble clic (file:// bloquea módulos locales)
(() => { const base = location.protocol === 'file:' ? 'https://cdn.jsdelivr.net/npm/three@0.160.0/' : './vendor/three/';
  const im = document.createElement('script'); im.type = 'importmap';
  im.textContent = JSON.stringify({ imports: { three: base + 'build/three.module.min.js', 'three/addons/': base + 'examples/jsm/' } });
  document.currentScript.after(im); })();
</script>
```
```js
const loader = new GLTFLoader().setDRACOLoader(new DRACOLoader().setDecoderPath(
  location.protocol === 'file:' ? 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/libs/draco/gltf/' : 'vendor/three/examples/jsm/libs/draco/gltf/'));
if (location.protocol === 'file:') {            // copia del GLB en base64: window.MODEL_GLB = "..."
  const s = document.createElement('script'); s.src = 'img/model.glb.js';
  s.onload = () => { const b = atob(window.MODEL_GLB), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    loader.parse(u.buffer, '', onModel, fallback); }; s.onerror = fallback; document.head.append(s);
} else loader.load('img/model.glb', onModel, undefined, fallback);
```
- `scripts/vendor_three.sh` descarga three.module.min.js, GLTFLoader, DRACOLoader, BufferGeometryUtils, RoomEnvironment y el decodificador Draco (~1,1 MB).
- Dentro de `onModel`:
  - recorre las mallas y elige el material por nombre de pieza;
  - mete cada pieza en el grupo que ya anima la escena, conservando su matriz mundial;
  - en un bucle no reutilices nombres de variable como `m` (ya provocó un SyntaxError que tumbó todo el módulo).
- Metal horneado: `MeshPhysicalMaterial({ map, roughnessMap, metalness: 1, roughness: 1, color: (1, .8, .52), clearcoat: .25, clearcoatRoughness: .35, envMapIntensity: 1.15 })`.
- Madera: `MeshPhysicalMaterial({ map, normalMap, roughnessMap, roughness: 1, clearcoat: .85, clearcoatRoughness: .16 })`.
- Deja siempre un respaldo procedural (el modelo antiguo en código) si falla la carga.
- Pantalla de carga: cuenta como lista con `load` + `fonts` + `gl-ready` (que se dispara solo tras cargar el modelo y pintar), con tope de 1,5 s tras `load` y 4 s en total. Así la portada nunca espera al 3D.

## Objetos renderizados como imagen

- Sello que estampa: imagen absoluta que baja con keyframes (aparece arriba girado, impacto al 42 % con `scale(.98,.93)`, rebote y se aparta al lado) y la marca de tinta aparece en el momento del impacto (`animation-delay ≈ .66s`). Se lanza con IntersectionObserver (`threshold .6`). En móvil, colócalo a la izquierda (`left: auto`).
- Chinchetas: `background: url(pin.webp)` de 36 px sobre el elemento que ya existía.
- Corcho: `background: radial-gradient(viñeta), url(cork.webp) 0 0 / 320px` y marco con varios `inset box-shadow`. Al cambiar la clase de una sección (por ejemplo de `.paper` a `.cork`), vuelve a fijar `color: var(--ink)`: sin eso el título sale casi invisible.
- Recuerda `prefers-reduced-motion`: oculta el objeto animado y muestra el estado final.

## Fichas de proyecto con datos reales

- GitHub: `api.github.com/repos/{owner}/{repo}` (estrellas) y `/releases?per_page=100` (suma de `download_count`), con caché de 1 h en localStorage.
- **Oculta las cifras a 0** ("★ 0" queda poco profesional).
- Ficha ampliada con `<dialog>` + `showModal()`. Pon `margin: auto` si el CSS hace un reset de márgenes, o se pega a la izquierda.
- Al clonar contenido, usa selectores directos (`figcaption > span:not(.gh)`), porque un `span:last-child` coge spans anidados.

## SEO y profesionalidad

- `?lang=en` leído al iniciar el idioma; `hreflang` es, en y x-default; `canonical`; `og:locale`.
- JSON-LD `Person` con `sameAs` (GitHub, Discord). No metas el correo: un control de privacidad lo bloquea y ya está visible en la página.
- `sitemap.xml` con alternates y `robots.txt` (con `Disallow: /_blender/`).
- CV en inglés: copia del HTML traducida + PDF con `chrome --headless=new --no-pdf-header-footer --print-to-pdf=... http://localhost/cv-en.html` (servido por HTTP para que carguen las fuentes).

## Probar

- Servidor local: `python -m http.server PUERTO --directory RUTA`, en `.claude/launch.json` para usarlo con preview_start.
- Panel oculto ⇒ `requestAnimationFrame` pausado. Para revisar secciones: quita la pantalla de carga por JS, añade `.in` a `[data-reveal]` y fija el estado final de las animaciones. Comprueba `tabs_context` si algo "no carga".
- Doble clic: `chrome --headless=new --enable-unsafe-swiftshader --use-angle=swiftshader --window-size=1280,800 --virtual-time-budget=9000 --screenshot=out.png file:///.../index.html`.
- Móvil: `resize_window` en mobile y comprobar `document.documentElement.scrollWidth === innerWidth`. Sin `<meta viewport>` la emulación pinta a 980 px.
- Los errores 429 de la consola suelen ser APIs de terceros (mcstatus.io, jsdelivr) tras muchas recargas, no fallos de la página.

## Publicar como artifact de Claude

- Solo se sirven tipos web estándar (html, css, js, json, txt, imágenes, fuentes, mp4/webm, pdf). No se sirven .glb, .gltf, .bin ni .hdr.
- Empaqueta los modelos y el HDRI en base64 como `.txt`, haz fetch relativo y `atob` → ArrayBuffer → `GLTFLoader.parse` / `RGBELoader.parse` + `DataTexture`. Combina el glTF con sus texturas en un único GLB antes de codificarlo.
- Scripts solo desde cdnjs, jsdelivr o unpkg y con versión exacta. Los GLTFLoader de `examples/js` (UMD) existen hasta three r147.
