"""respira.py <carpeta> <salida>: la postura quieta respirando (tumbado, de pie, manos juntas…). Entrada <sitio>_<profesor>_<postura>.webp + .json (17 puntos en base 480)."""
import os, sys
from clips import quieta
P, S = sys.argv[1:3]
for f in sorted(x[:-5] for x in os.listdir(P) if x.endswith('.json')):
    l, q, p = f.split('_'); s = f'{S}/{l}/{q}/quieta-{p}.mp4'
    if not os.path.exists(s): quieta(f'{P}/{f}', s, sum(map(ord, l + q))); print(f, flush=True)
