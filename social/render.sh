#!/usr/bin/env bash
# Exporta cada slide de posts.html como PNG 1080x1350 em social/out/post-N/.
# Uso: bash social/render.sh   (rode da raiz do projeto, com o Chrome instalado)
set -e
cd "$(dirname "$0")"
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
PAGE="file:///$(cygpath -am posts.html)"
declare -A TOTAL=([1]=6 [2]=6 [3]=7)

for p in 1 2 3; do
  mkdir -p "out/post-$p"
  for s in $(seq 1 "${TOTAL[$p]}"); do
    out="$(cygpath -aw "out/post-$p/slide-$(printf %02d "$s").png")"
    "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
      --window-size=1080,1350 --virtual-time-budget=4000 --allow-file-access-from-files \
      --screenshot="$out" "$PAGE?p=$p&s=$s" 2>/dev/null
    echo "post $p · slide $s"
  done
done
