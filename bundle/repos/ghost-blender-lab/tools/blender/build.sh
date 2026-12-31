#!/usr/bin/env bash
# Build and check Blender assets on this computer: a Mac with Apple Silicon (M1 or newer, macOS 13+) or Linux x86_64.
#   tools/blender/build.sh                  every asset in assets-src/blender/
#   tools/blender/build.sh supply-crate     one asset
#   BLENDER_APP=1 tools/blender/build.sh    use an installed Blender app instead of the pinned bpy module
# Free, private, no GitHub minutes. Results go to dist/<asset>/; a new .glb is copied into assets/ for you to commit.
set -uo pipefail
cd "$(dirname "$0")/../.."
VENV=.venv-blender

if [ "${BLENDER_APP:-}" = 1 ]; then
  BLENDER="${BLENDER_EXE:-/Applications/Blender.app/Contents/MacOS/Blender}"
  [ -x "$BLENDER" ] || { echo "No Blender app at $BLENDER. Install it from blender.org or set BLENDER_EXE."; exit 2; }
  echo "Using $("$BLENDER" --version 2>/dev/null | head -1). CI uses the pinned bpy 5.3.0, so this .glb can differ from CI's."
  run() { "$BLENDER" -b --factory-startup --python-exit-code 1 -P tools/blender/make_asset.py -- "$@"; }
else
  if [ ! -x "$VENV/bin/python" ]; then
    PY="$(command -v python3.13 || true)"
    [ -n "$PY" ] || { echo "Needs Python 3.13. On a Mac: brew install python@3.13 (or the installer from python.org)."; exit 2; }
    echo "First run: installing Blender (bpy 5.3.0, about 1 GB) into $VENV, every file checked by hash..."
    "$PY" -m venv "$VENV" && "$VENV/bin/pip" install -q --require-hashes -r requirements-blender.txt || {
      rm -rf "$VENV"; echo "Install failed. bpy 5.3 exists only for Apple Silicon Macs (macOS 13+) and Linux x86_64."; exit 2; }
  fi
  run() { "$VENV/bin/python" tools/blender/make_asset.py "$@"; }
fi

if [ $# -gt 0 ]; then names=("$@"); else names=(); for d in assets-src/blender/*/; do names+=("$(basename "$d")"); done; fi
status=0
for name in "${names[@]}"; do
  d="assets-src/blender/$name"
  out="dist/$name"
  [ -f "$d/asset.json" ] || { echo "No $d/asset.json"; status=1; continue; }
  mkdir -p "$out"
  echo "== $name: build in Blender"
  run "$d" --out "$out" > "$out/build.log" 2>&1 || status=1
  grep -E "^(PASSED|FAILED|UNVERIFIED)|checks:" "$out/build.log" || tail -n 30 "$out/build.log"
  glb="$(sed -n 's/.*"output": *"\([^"]*\)".*/\1/p' "$d/asset.json")"
  built="$out/$(basename "$glb")"
  if [ ! -s "$built" ]; then echo "No .glb was built: see $out/build.log"; status=1; continue; fi
  if [ -f "$glb" ] && cmp -s "$built" "$glb"; then echo "$glb is up to date."
  else cp "$built" "$glb"; echo "Copied the new build to $glb: look at it, then commit it."; fi
  echo "== $name: load in the app"
  if command -v node >/dev/null && [ -d node_modules/playwright ] && [ -d node_modules/gltf-validator ]; then
    node tools/blender/check_app.mjs "$d" --out "$out" || status=1
  else
    echo "UNVERIFIED in-app check skipped. Once: npm install --no-save --no-package-lock playwright@1.58.2 gltf-validator@2.0.0-dev.3.10 && npx playwright install chromium"
  fi
  echo "Look at: $out/review-solid.png  $out/review-wire.png  $out/app.png"
done
node tools/gallery.mjs dist || true
exit $status
