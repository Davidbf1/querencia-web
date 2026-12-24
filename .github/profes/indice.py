"""python indice.py <carpeta clips> [solo a,b]: escribe indice.json con lo que ya existe en cada escenario y profesor: {"m1/kofi": ["quieta-sentado", …]}."""
import glob, json, os, sys
C = sys.argv[1]; I = {}
for f in sorted(glob.glob(C + '/*/*/*.mp4') + glob.glob(C + '/gym/*.mp4')):
    if not f.endswith('.tmp.mp4'): I.setdefault(os.path.relpath(os.path.dirname(f), C), []).append(os.path.basename(f)[:-4])
json.dump(I, open(C + '/indice.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in I.items()})
