#!/usr/bin/env bash
# Gera os slides PNG (1080x1350) de um post do pipeline a partir do post.json da pasta.
# Uso: bash social/pipeline/render.sh social/fila/2026-11-16-ia-no-whatsapp
# Sai com erro (código 2) se algum texto estourar o slide: encurte o texto e rode de novo.
set -e
DIR="$(cd "$1" && pwd)"
HERE="$(cd "$(dirname "$0")" && pwd)"
CHROME="${CHROME:-/c/Program Files/Google/Chrome/Application/chrome.exe}"
FLAGS=(--headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=5000 --allow-file-access-from-files)

# post.js = post.json embrulhado, porque o Chrome não deixa uma página file:// ler JSON com fetch.
{ printf 'window.POST = '; cat "$DIR/post.json"; printf ';\n'; } > "$DIR/post.js"

PAGE="file:///$(cygpath -am "$HERE/template.html")"
POST_URL="file:///$(cygpath -am "$DIR")"
TOTAL=$(python -c "import json,sys; print(len(json.load(open(sys.argv[1], encoding='utf-8'))['slides']))" "$DIR/post.json")

# Confere estouro de texto antes de gerar as imagens.
DOM=$("$CHROME" "${FLAGS[@]}" --window-size=1200,1400 --dump-dom "$PAGE?post=$POST_URL" 2>/dev/null)
if grep -q 'class="err"' <<<"$DOM"; then
  echo "ERRO no post.json:"; grep -o '<div class="err">[^<]*' <<<"$DOM" | sed 's/<div class="err">//'; exit 1
fi
OVER=$(grep -o 'data-overflow="[^"]*"' <<<"$DOM" || true)
if [ -n "$OVER" ]; then echo "TEXTO ESTOURANDO nos slides: ${OVER#data-overflow=}"; exit 2; fi

rm -f "$DIR"/slide-*.png
for s in $(seq 1 "$TOTAL"); do
  out="$(cygpath -aw "$DIR/slide-$(printf %02d "$s").png")"
  "$CHROME" "${FLAGS[@]}" --window-size=1080,1350 --screenshot="$out" "$PAGE?post=$POST_URL&s=$s" 2>/dev/null
  echo "slide $s/$TOTAL"
done
