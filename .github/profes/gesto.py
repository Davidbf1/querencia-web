"""gesto.py <base.webp> <postura final.webp> <toma.mp4> <carpeta clips> <sitio> <profesor> <gesto>: de la toma de una pieza a los tres clips de la app, sin tocar nada a mano.
Luz constante → ritmo natural → película de ida y de vuelta sobre el escenario vivo → la postura final respirando. Deja además <gesto>.jpg para revisarlo.
Variables: BIREF, RIFE, POSE (pose_landmarker.task), HILOS, LADO=960, CRF=19, SEG=5."""
import cv2, json, os, subprocess, sys, tempfile, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); MOV = f'{D}/../movimiento'; base, fin, toma, clips, sitio, quien, gesto = sys.argv[1:8]; T = 1024; X, Y, L = 254, 392, 512
tmp = tempfile.mkdtemp(); sal = f'{clips}/{sitio}/{quien}'; os.makedirs(sal, exist_ok=True); py = [sys.executable, '-B']; corre = lambda *a, **e: subprocess.run([*py, *map(str, a)], check=True, env={**os.environ, **e})
def lee(f):
    a = cv2.imread(f); return a if a.shape[0] == T else cv2.resize(a, (T, T), interpolation=cv2.INTER_CUBIC)
corre(f'{MOV}/luz.py', f'{tmp}/luz.mp4', toma); corre(f'{MOV}/alisa.py', f'{tmp}/suave.mp4', 81, f'{tmp}/luz.mp4')
sys.path.insert(0, MOV); import alisa
np.save(f'{tmp}/t.npy', np.stack(alisa.lee(f'{tmp}/suave.mp4')).astype(np.uint8)); cv2.imwrite(f'{tmp}/fin.png', lee(fin)[Y:Y + L, X:X + L])
# dónde están la cara y los hombros de esta figura: por ahí se junta lo que se mueve con la foto
cv2.imwrite(f'{tmp}/{sitio}_{quien}_sentado.webp', lee(base), [cv2.IMWRITE_WEBP_QUALITY, 100]); corre(f'{D}/puntos.py', os.environ['POSE'], f'{tmp}/{sitio}_{quien}_sentado.webp')
k = json.load(open(f'{tmp}/{sitio}_{quien}_sentado.json'))['k']; cara, hom = round(k[0][0] * T / 480 - X), round((k[5][1] + k[6][1]) / 2 * T / 480 - Y); E = dict(RITMO='fijo', CARA=str(cara), HOMBROS=str(hom - 56), LADO=os.environ.get('LADO', '960'), CRF=os.environ.get('CRF', '19'))
print('cara', cara, 'hombros', hom, flush=True); ida, vuelta = f'{sal}/paso-sentado__sentado-{gesto}.mp4', f'{sal}/paso-sentado-{gesto}__sentado.mp4'
corre(f'{D}/pelicula.py', base, f'{tmp}/fin.png', os.path.abspath(ida), os.environ.get('SEG', 5), f'{tmp}/t.npy', **E, VUELTA=os.path.abspath(vuelta))
# la postura final, compuesta igual que el último fotograma de la película, respirando
os.environ.update(E); sys.path.insert(0, D); import pelicula as p
R = f'{tmp}/resp'; os.makedirs(R); A = p.lee(base); A = cv2.resize(A, (p.T, p.T)) if A.shape[0] != p.T else A; B = p.compone(A, cv2.resize(p.lee(f'{tmp}/fin.png'), (p.L, p.L), interpolation=cv2.INTER_AREA)); n = f'{R}/{sitio}_{quien}_sentado-{gesto}'
cv2.imwrite(n + '.webp', cv2.cvtColor(B.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_WEBP_QUALITY, 100]); corre(f'{D}/puntos.py', os.environ['POSE'], n + '.webp')
q = f'{sal}/quieta-sentado-{gesto}.mp4'; os.path.exists(q) and os.remove(q); corre(f'{D}/respira.py', R, clips, **E)
# tira para mirarlo: 12 momentos del gesto y las tres uniones
F = alisa.lee(ida); G = alisa.lee(q); V = alisa.lee(vuelta); c = lambda f: cv2.resize(f[int(f.shape[0] * .33):int(f.shape[0] * .93), int(f.shape[1] * .2):int(f.shape[1] * .8)], (300, 300)); W = [c(F[round(i)]) for i in np.linspace(0, len(F) - 1, 12)] + [c(F[-1]), c(G[0]), c(G[-1]), c(V[0])]
cv2.imwrite(f'{clips}/{sitio}_{quien}_{gesto}.jpg', cv2.cvtColor(np.vstack([np.hstack(W[:8]), np.hstack(W[8:])]).clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)); u = lambda a, b: round(float(np.abs(a.astype(np.float32) - b.astype(np.float32)).mean()), 2)
v = alisa.avance([cv2.resize(f, (480, 480)) for f in F[::2]]); print(sitio, quien, gesto, 'pico/media', round(float(v.max() / v.mean()), 2), 'uniones', u(F[-1], G[0]), u(G[-1], V[0]), flush=True)
