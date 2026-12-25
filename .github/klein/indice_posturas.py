"""Índice de las posturas y ejercicios en 3D que ya se pueden ver (posturas/<profe>/<clip>.webp → posturas/indice.json). Uso: python3 indice_posturas.py <carpeta posturas>"""
import json, pathlib, sys
R = pathlib.Path(sys.argv[1]); I = {d.name: sorted(f.stem for f in d.glob('*.webp')) for d in sorted(R.iterdir()) if d.is_dir()}
(R / 'indice.json').write_text(json.dumps(I, separators=(',', ':'))); print({k: len(v) for k, v in I.items()})
