#!/usr/bin/env bash
# Copia three.js y los módulos que usa una web con un modelo GLB (Draco) dentro del proyecto: vendor/three/...
# Uso: bash vendor_three.sh <carpeta_web> [version]
# Después, en la web: importmap "three" -> ./vendor/three/build/three.module.min.js y "three/addons/" -> ./vendor/three/examples/jsm/
# (con el respaldo al CDN para file:// descrito en references/web.md).
set -e
ROOT="${1:?carpeta de la web}"; V="${2:-0.160.0}"
B="https://cdn.jsdelivr.net/npm/three@$V"
for f in build/three.module.min.js \
         examples/jsm/environments/RoomEnvironment.js \
         examples/jsm/loaders/GLTFLoader.js \
         examples/jsm/loaders/RGBELoader.js \
         examples/jsm/utils/BufferGeometryUtils.js \
         examples/jsm/loaders/DRACOLoader.js \
         examples/jsm/libs/draco/gltf/draco_decoder.wasm \
         examples/jsm/libs/draco/gltf/draco_wasm_wrapper.js \
         LICENSE; do
  mkdir -p "$ROOT/vendor/three/$(dirname "$f")"
  curl -sfo "$ROOT/vendor/three/$f" "$B/$f" && echo "ok $f" || echo "FALLO $f"
done
du -sh "$ROOT/vendor"
