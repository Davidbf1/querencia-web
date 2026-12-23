#!/bin/bash
# Añade a la rama «cine3d» las láminas de una carpeta sin descargar las que ya hay. Uso: sube.sh <carpeta> <url del repositorio> [rama]
set -u; R=${3:-cine3d}; S=$(cd "$1" 2>/dev/null && pwd) || exit 0; U=$2; ls "$S"/*.webp > /dev/null 2>&1 || exit 0
G=$(mktemp -d); cd "$G"; git init -q; git config user.name querencia-bot; git config user.email bot@users.noreply.github.com; git remote add origin "$U"; git config remote.origin.promisor true; git config remote.origin.partialclonefilter blob:none
for i in $(seq 12); do
  P=; if git fetch -q --depth 1 --filter=blob:none origin "$R" 2>/dev/null; then P="-p $(git rev-parse FETCH_HEAD)"; git read-tree FETCH_HEAD; fi
  A=$(git write-tree --missing-ok)
  for f in "$S"/*.webp "$S"/*.json; do [ -f "$f" ] || continue; git update-index --add --cacheinfo "100644,$(git hash-object -w "$f"),$(basename "$f")"; done
  T=$(git write-tree --missing-ok); [ "$T" = "$A" ] && exit 0
  git push -q origin "$(git commit-tree "$T" $P -m 'Imágenes en cine de animación'):refs/heads/$R" && echo "subidas $(ls "$S" | wc -l)" && exit 0
  sleep $((RANDOM % 20 + 3))
done; exit 1
