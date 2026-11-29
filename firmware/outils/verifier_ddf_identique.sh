#!/bin/sh
# US-G1 / DoD Simulation n°3 : prouve que le coeur ddf/ est identique « au bit près »
# entre les envs `sim` et `real`. Compile chaque source avec -DCF_DDF_SIM puis -DCF_DDF_REAL
# (compilateur ESP32 de PlatformIO) et compare les empreintes SHA-256 des objets.
# Usage : sh outils/verifier_ddf_identique.sh   (depuis firmware/)
set -e
GXX="$HOME/.platformio/packages/toolchain-xtensa-esp-elf/bin/xtensa-esp32-elf-g++"
[ -x "$GXX" ] || GXX="$GXX.exe"
SRC="lib/ddf_core/src"
TMP="$(mktemp -d)"
if grep -rn "CF_DDF_SIM\|CF_DDF_REAL\|SCENARIO" "$SRC/ddf" --include=*.h --include=*.cpp; then
  echo "ECHEC : le coeur ddf/ depend de l'environnement"; exit 1
fi
diff_n=0; n=0
for f in $(find "$SRC/ddf" -name "*.cpp" | sort); do
  b=$(basename "$f" .cpp)
  for env in SIM REAL; do
    "$GXX" -std=gnu++14 -Wall -Wextra -Werror -Os -mlongcalls -I"$SRC" -DCF_DDF_$env -c "$f" -o "$TMP/$b.$env.o"
  done
  h1=$(sha256sum "$TMP/$b.SIM.o" | cut -d' ' -f1); h2=$(sha256sum "$TMP/$b.REAL.o" | cut -d' ' -f1)
  n=$((n+1))
  if [ "$h1" != "$h2" ]; then echo "DIFFERENT : $b"; diff_n=$((diff_n+1)); fi
done
rm -rf "$TMP"
echo "$n objets compares, $diff_n differents"
[ "$diff_n" -eq 0 ]
