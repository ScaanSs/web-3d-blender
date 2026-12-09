# Blender para webs: pipeline, trucos y errores típicos

## Arranque

- Blender 4.2 LTS portable: `https://download.blender.org/release/Blender4.2/blender-4.2.3-windows-x64.zip` (~350 MB, 1,3 GB descomprimido).
- Ejecutar sin interfaz: `blender.exe -b -P script.py -- modo arg1 arg2` y leer los argumentos con `sys.argv[sys.argv.index("--")+1:]`.
- Empezar limpio: `bpy.ops.wm.read_factory_settings(use_empty=True)`.
- GPU (RTX): probar `OPTIX` y luego `CUDA`:
  ```python
  prefs = bpy.context.preferences.addons["cycles"].preferences
  for t in ("OPTIX", "CUDA"):
      prefs.compute_device_type = t; prefs.get_devices()
      if any(d.type == t for d in prefs.devices):
          for d in prefs.devices: d.use = d.type == t
          break
  sc.cycles.device = "GPU"
  ```
- Render: `sc.cycles.use_denoising = True` (OpenImageDenoise), AgX, de 64 a 128 muestras. Una RTX 3060 hace ~5 s/fotograma a 1600×900 sin volumen y ~13 s con niebla.
- Salida directa a WebP: `image_settings.file_format = "WEBP"`, `quality = 82..88`; con transparencia, `color_mode = "RGBA"` y `sc.render.film_transparent = True`.

## Errores que ya costaron tiempo

1. **El importador glTF deja `rotation_mode = 'QUATERNION'`.** Los giros en Euler y sus keyframes se ignoran sin avisar. Tras importar: `obj.rotation_mode = "XYZ"`.
2. **Booleanos sobre modelos escaneados.** Tienen vértices duplicados en las costuras UV, así que el corte deja la pulpa por dentro y la piel cerrada. Antes de cortar: `bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)` + `recalc_face_normals`, y el modificador con `solver="EXACT"`, `material_mode="TRANSFER"` y `use_hole_tolerant=False`. Los cortadores llevan el material de la pulpa.
3. **Orientación del detalle.** No supongas hacia dónde mira tras importar: mide el centro de las caras del material en el mundo frente a la dirección de la cámara (`matrix_world @ polygon.center`) y gira según eso.
4. **Mordisco natural:** 2 o 3 esferas solapadas (arco superior, inferior y centro), escaladas un poco en altura. Las bolitas pequeñas de "dientes" quedan artificiales.
5. **Bases y discos de los modelos de árbol:** súbelos por debajo del suelo (plano en z≈0,07) y apoya los objetos a `radio + z_suelo`.
6. **Fruta que parece flotar:** añade una rama visible con corteza que baje desde la copa, un nudo (esfera aplastada) y un pedúnculo curvo de 2–3 mm de radio que entre en el hueco del rabito. Pon alrededor un ramillete de hojas copiado del propio árbol (caras del material de hojas cercanas a un punto, copiadas con UV a una malla nueva).
7. **`images.load(...).save()` falla con "no image data"** si la imagen no se ha leído. Renderiza directo a WebP o lee los píxeles antes.
8. **Exportar `scene.blend` con rutas absolutas** a los recursos: al mover la carpeta hay que reabrir con los mismos `assets/`.

## Poly Haven (CC0)

- Lista: `https://api.polyhaven.com/assets?t=models|textures|hdris`. Archivos: `https://api.polyhaven.com/files/<id>` (incluye glTF con su `include` de texturas y .bin).
- Envía siempre un User-Agent genérico (por ejemplo `web-render/1.0`), nunca el correo del usuario.
- Útiles ya probados: `food_apple_01` (manzana escaneada), `island_tree_02` (árbol, 40 MB), corteza `sakura_bark`, madera `rosewood_veneer1`, suelo `forest_leaves_02` (hojarasca) y `forest_ground_04`, HDRI `dark_autumn_forest` y `studio_small_09`.
- No hay corcho: se genera con numpy (ver más abajo).

## Escena "objeto cayendo" para secuencia con scroll (150 fotogramas)

- Línea de tiempo: 1–18 colgado con balanceo de péndulo, suelta en 18, caída 18–96 con `z = z0 - (z0 - z_suelo) * u²`, rebote 96–106 (≈4,5 cm), rodar 106–128 (rotación = distancia / radio) y quieto hasta 150.
- Cámara: sigue la altura del objeto con retardo (`zc += (z - zc) * 0.2`) y al final sube y mira hacia abajo. Objetivo de 58 mm, `dof.focus_object = objeto`, f/2.4, motion blur con `shutter 0.35`.
- Encuadre: el objeto a ≈68 % del ancho, para dejar sitio al texto a la izquierda.
- Fondo cinematográfico: mundo con HDRI a intensidad 0,035 para los reflejos, pero la cámara ve negro (Mix Shader con Light Path → Is Camera Ray). Foco SPOT cálido detrás y encima del árbol (22°, ~6000 W) apuntando al punto de aterrizaje, cubo de niebla con Principled Volume (densidad 0,014, anisotropía 0,55, `visible_shadow = False`), `volume_bounces = 0` y `volume_step_rate = 4`.
- La niebla demasiado densa (0,035) vuelve todo una bruma marrón; mejor poca niebla y un foco estrecho.

## Objetos decorativos con fondo transparente

- Usa `film_transparent` y, si quieres sombra de contacto, un plano con `is_shadow_catcher = True`.
- Tornear con un perfil revolucionado (`lathe`) da mangos, sellos y chinchetas creíbles en pocas líneas.
- La madera procedural con Wave rings parece mármol de plástico: usa una textura real con proyección `BOX` y escala alargada en el eje del mango.
- El cuero con coat brilla demasiado: roughness 0,7 sin coat y color casi negro.
- Encuadra cerrado (objetivo de 85–90 mm), porque el margen vacío hace que el objeto se vea pequeño en la web.

## Modelo para three.js (GLB)

- Ejes: glTF es Y-arriba. Para que el cristal de una lupa mire a cámara en three (plano XY, +Z), modélalo en Blender en el plano XZ mirando a -Y; un mango a lo largo de +Y en three va a lo largo de +Z en Blender.
- Nombra cada pieza (`rim`, `lens`, `grip`, `cap`...) para reasignar materiales por nombre en la web.
- Detalle barato y realista:
  - moleteado con desplazamiento por vértice (patrón de rombos con `min(tri(u), tri(v))`),
  - inscripción con texto que sigue un círculo (`follow_curve`), convertido a malla,
  - filetes de latón y borde verdoso del cristal.
- Desgaste horneado: UV cilíndrica en cada pieza torneada y bake EMIT de:
  - color: tono con ruido grande + pátina oscura donde la AO local es alta (rampa 0,72 → 0,97),
  - rugosidad: anillos de pulido (Wave RINGS) + manchas + 0,5 × (1 − AO).

  El color horneado se ve pálido en el JPG/WebP; es normal en metal. En three se le da calidez con `color: (1.0, 0.8, 0.52)`.
- Exportación ligera: `export_draco_mesh_compression_enable=True` (nivel 7, posición 14, normal 10, UV 12), `export_image_format="WEBP"`, texturas a 512 px. Una lupa pasó de 3,8 MB a 554 KB.
- Autoría dentro del archivo: `export_copyright="© Autor ..."`, `export_extras=True` y propiedades `author` y `signature` en cada objeto.

## Texturas sin costuras con numpy (corcho)

- 5000 gránulos elípticos con envoltura toroidal (`% size` en los índices), suma de senos periódicos y luz rasante a partir del gradiente (`np.roll`).
- Mezcla de tonos y guardado con `bpy.data.images.new` + `pixels.foreach_set(np.flipud(rgba).ravel())` + `save` en WebP. 512 px ≈ 100 KB; en CSS, `background-size: 320px`.
