#!/bin/bash
# Quita unas imágenes de una rama de salida para que se vuelvan a pintar o a recortar. Uso: borra.sh <rama> <url del repositorio> <archivo>…
set -u; R=$1; U=$2; shift 2; G=$(mktemp -d); cd "$G"; git init -q; git config user.name querencia-bot; git config user.email bot@users.noreply.github.com; git remote add origin "$U"; git config remote.origin.promisor true; git config remote.origin.partialclonefilter blob:none
for i in $(seq 8); do
  git fetch -q --depth 1 --filter=blob:none origin "$R" || exit 1; git read-tree FETCH_HEAD; git rm -q --cached --ignore-unmatch -- "$@"; T=$(git write-tree --missing-ok)
  [ "$T" = "$(git rev-parse 'FETCH_HEAD^{tree}')" ] && echo "nada que quitar" && exit 0
  git push -q origin "$(git commit-tree "$T" -p "$(git rev-parse FETCH_HEAD)" -m 'Quitar para repetir'):refs/heads/$R" && echo "quitadas de $R" && exit 0; sleep $((RANDOM % 9 + 2))
done; exit 1
