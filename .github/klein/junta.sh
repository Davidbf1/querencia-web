#!/bin/bash
# junta.sh <carpeta con <sitio>_<profesor>_<postura>.webp ya revisadas>: calcula las articulaciones y las sube a la rama «klein-profes», de donde las coge clips.yml.
set -e; D=$(realpath "$1"); /root/vg/bin/python -B "$(dirname "$0")/../profes/puntos.py" /home/user/herr/pose/pose.task "$D"; cd "$(dirname "$0")/../.."; bash .github/cine3d/sube.sh "$D" "$(git remote get-url origin)" klein-profes
