---
name: web-3d-blender
description: Crea o mejora webs y portafolios con aspecto premium, con hero cinematográfico, objetos y escenas fotorrealistas hechos en Blender (modelos GLB para three.js, renders con fondo transparente, secuencias de fotogramas que avanzan con el scroll), texturas reales de Poly Haven y protección de autoría. Usar cuando el usuario pida un portafolio o landing que se vea realista, un hero con un objeto 3D, una animación ligada al scroll, un render o modelo de Blender para una web, o proteger el diseño de una web frente a copias.
---

# Webs con 3D y renders de Blender

Método probado para webs tipo "Awwwards": un objeto o escena protagonista fotorrealista, contenido encima y todo ligero y rápido. Los detalles técnicos están en `references/`; aquí va el orden de trabajo y las decisiones clave.

## 1. Decidir la técnica según el realismo que se pide

| Lo que se quiere | Técnica | Por qué |
|---|---|---|
| Objeto que gira, se mueve con el ratón o el scroll e interactúa (lupa, producto) | Modelo hecho en Blender → GLB (Draco + WebP) → three.js | Interactivo y ligero; el realismo viene de texturas horneadas |
| Escena de película (fruta cayendo de un árbol, producto con humo) | Render Cycles → secuencia de 120–150 WebP → canvas que avanza con el scroll | Es lo que usan las webs "de TikTok"; el 3D en tiempo real nunca llega a ese nivel |
| Objetos decorativos (sello, placa, chincheta, carpeta) | Render Cycles con fondo transparente → WebP + animación CSS | Máximo realismo por pocos KB |
| Texturas de fondo (corcho, papel, fieltro) | Generadas sin costuras con numpy dentro de Blender, o de Poly Haven | Repetibles con `background-size` |

Si el usuario pide "más realista" y la escena está hecha con three.js a mano, no sigas puliendo primitivas: pasa a Blender (modelo o secuencia renderizada).

## 2. Preparar Blender y recursos

1. Blender portable 4.2 LTS desde download.blender.org (zip, sin instalar). Si el control de permisos bloquea ejecutar binarios descargados, explica por qué hace falta y pide permiso al usuario; no lo esquives.
2. Recursos reales y gratuitos (CC0) de Poly Haven con `scripts/polyhaven_fetch.py`: modelos (manzana, árboles), texturas (corteza, madera, suelo, hojarasca) y HDRI. Los árboles de Poly Haven pesan 40–200 MB: valen para renderizar, nunca para cargarlos en la web.
3. Trabaja siempre con scripts (`blender -b -P escena.py -- modo`) y deja los scripts en una carpeta `_blender/` del proyecto, para poder repetir el render y como prueba de autoría.

Detalles, trucos y errores típicos: `references/blender.md`. Hay tres scripts completos que funcionan como punto de partida en `references/ejemplos/`:

- `escena_manzana_cayendo.py`: secuencia de 150 fotogramas con árbol, niebla y cámara que sigue el objeto.
- `lupa_glb.py`: modelo con moleteado, inscripción, desgaste horneado y exportación Draco + WebP.
- `objetos_render.py`: corcho sin costuras, chincheta, sello y placa con fondo transparente.

## 3. Construir y revisar la escena

- Primero haz pruebas a media resolución y pocas muestras (`-- still 1 60 140`) y mira las imágenes con Read antes del render final.
- Revisa siempre: que el detalle importante mire a cámara (mordisco, grabado), que los objetos estén enganchados de verdad (rama → pedúnculo → fruta), escala real, que no haya discos o bases sueltas del modelo y que el fondo no compita con el texto.
- Para un fondo espectacular y legible: cámara que ve negro (Light Path → Is Camera Ray), un foco cálido a contraluz que atraviesa la copa, niebla volumétrica muy suave (densidad ~0,014) y AgX como transformación de vista.

## 4. Integrar en la web

- Secuencia con scroll: canvas fijo, encuadre "cover" centrado en el sujeto (≈68 % en horizontal), carga progresiva (primero 1 de cada 8 fotogramas), tiempo repartido (arranque corto, caída larga, aterrizaje al final) y degradado oscuro detrás del texto.
- Modelo GLB: three.js servido desde el propio proyecto (`scripts/vendor_three.sh`), DRACOLoader, materiales reasignados por nombre de pieza, modelo antiguo como respaldo y pantalla de carga con tope (≈4 s).
- Funciona también abierto con doble clic (file://): importmap dinámico hacia el CDN y copia del GLB en base64 como script.

Código y patrones: `references/web.md`.

## 5. Detalles que elevan el diseño

Sello de goma que estampa "VERIFICADO", placa o credencial renderizada, tablero de corcho con chinchetas y hilo rojo, fichas de proyecto con datos reales de GitHub (oculta los ceros), cursor de lupa, CV también en inglés (PDF con Chrome headless), `hreflang`, `canonical`, ficha JSON-LD `Person`, `sitemap.xml` y `robots.txt`. No añadas sonido salvo que el usuario lo pida: suele acabar quitándose.

## 6. Proteger la autoría

Aviso de copyright, metadatos, JSON-LD con `copyrightHolder`, firmas ocultas (CSS, `data-*`, consola, marca de agua invisible en el texto, `asset.copyright` del GLB), `LICENSE.txt` y `AUTORIA.md` con SHA-256 de cada archivo (`scripts/huellas.py`). Recuerda al usuario no subir `_blender/` ni `AUTORIA.md`. Detalles: `references/proteccion.md`. Para ofuscar, asegurar, auditar, publicar en Cloudflare y SEO/GEO, usa el skill `proteger-web`.

## 7. Verificar

- Prueba en el navegador integrado en escritorio y móvil (375 px, `scrollWidth == innerWidth`).
- Si el panel del navegador está oculto, `requestAnimationFrame` se pausa: la pantalla de carga no termina y las animaciones salen congeladas. No es un fallo de la web; fuerza el estado final por JS solo para la prueba, o haz capturas con Chrome headless.
- Prueba también abriendo el archivo con doble clic (Chrome headless `--screenshot` sobre `file:///…`).
- Tras cada cambio de archivos, regenera las huellas de autoría.
- Para publicar como artifact de Claude: solo se sirven tipos web (no .glb, .bin ni .hdr); empaquétalos en base64 como .txt. Ver `references/web.md`.
