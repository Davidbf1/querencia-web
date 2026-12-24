"""Comprueba las costuras: el último fotograma de cada clip debe ser casi igual al primero del que le sigue.
python costura.py <carpeta clips/sitio/profesor>...  → dice la peor unión y el mayor salto dentro de cada clip."""
import sys, os, subprocess, itertools
import numpy as np

def lee(f, w=270):
    h = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split(',')
    a = int(round(w * int(h[1]) / int(h[0]) / 2) * 2)
    d = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={w}:{a}', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(d, np.uint8).reshape(-1, a, w).astype(np.float32)

for c in sys.argv[1:]:
    V = {n[:-4]: lee(os.path.join(c, n)) for n in sorted(os.listdir(c)) if n.endswith('.mp4') and not n.endswith('.tmp.mp4')}
    q = lambda n: n.split('-', 1)[1].split('__')
    ini = {n: q(n)[0] for n in V}; fin = {n: q(n)[-1] for n in V}
    dif = lambda a, b: float(np.abs(a - b).mean())
    U = [(dif(V[a][-1], V[b][0]), a, b) for a, b in itertools.product(V, V) if fin[a] == ini[b]]
    S = [(max(dif(v[i], v[i + 1]) for i in range(len(v) - 1)), n, len(v)) for n, v in V.items()]
    print(os.path.relpath(c), len(V), 'clips · unión peor %.2f (%s → %s)' % max(U), '· paso peor %.2f (%s)' % max(S)[:2], '· fotogramas', sorted({s[2] for s in S}))
