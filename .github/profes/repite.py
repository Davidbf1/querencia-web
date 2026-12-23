# De los cinco momentos pintados de cada ejercicio a su vídeo: la repetición completa, ida y vuelta, en bucle sin corte.
# El gimnasio y los aparatos son una sola imagen fija con su propia vida (plantas, luces); la persona se mueve encima y el material va pegado a sus manos.
# Uso: python repite.py <carpeta de pintadas> <salida> <trozo> <trozos> [ejercicios,por,comas]   → <salida>/gym/gym-<ejercicio>.mp4
import cv2, json, os, sys, time, numpy as np
import gym, material
from clips import FPS, T, Video, lee, pecho, rife, suave
from material import silueta
from vida import Vida
REPITE = 3.5; TT = (0, 25, 50, 75, 100)
def manos(f):
    """Articulaciones de verdad (medidas en lo pintado) si se fían; si no, las previstas. El material sigue a las manos pintadas."""
    d = json.load(open(f + '.json')); k, p = np.array(d['k'], float), np.array(d['p'], float); o = p.copy()
    for i in range(17):
        c = np.hypot(*(k[i][:2] - p[i][:2]))
        if (len(k[i]) < 3 or k[i][2] > .35) and c < 26: o[i][:2] = k[i][:2]
    return o
def entre(K, u):
    """Las articulaciones entre dos momentos, con curva suave (Catmull-Rom) para que nada vaya a tirones."""
    j = min(int(u), len(K) - 2); f = u - j; a, b, c, d = K[max(j - 1, 0)], K[j], K[j + 1], K[min(j + 2, len(K) - 1)]
    r = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3); return r
def ejercicio(P, ej, sal, semilla):
    fs = [f'{P}/gym-{ej}_{t}' for t in TT if os.path.exists(f'{P}/gym-{ej}_{t}.json')]; I = [lee(f)[0] for f in fs]; K = [manos(f) for f in fs]
    plano = cv2.cvtColor(cv2.imread(f'{P}/gym-{ej}_plano.webp'), cv2.COLOR_BGR2RGB).astype(np.float32); tin = material.tinte(plano); N = int(REPITE * FPS); m2 = N // 2; Z = lambda k, mas=0: cv2.GaussianBlur(cv2.resize(silueta(k, mas).astype(np.float32), (T, T)), (0, 0), 6)
    pr = [np.array(json.load(open(f + '.json'))['p'], float) for f in fs]; parado = max(np.hypot(*(a[:, :2] - pr[0][:, :2]).T).max() for a in pr) < 7; todo = np.max([Z(k, 10) for k in pr], 0); vida = Vida(plano, REPITE, semilla, motas=12, tapa=np.clip(todo, 0, 1)); w = Video(sal); S = []
    dif = lambda x, so: cv2.GaussianBlur(np.clip(np.abs(x - plano * so).max(2) / 26 - .25, 0, 1), (0, 0), 1.6)
    if parado:                                                                                            # aguantar también es moverse: respira
        x, y, dx, dy = pecho(K[0]); N = 4 * FPS; z = Z(pr[0]); so = material.sombra(pr[0], ej); a = dif(I[0], so) * z
        for i in range(N):
            b = .5 - .5 * np.cos(2 * np.pi * i / N); g = lambda q: cv2.remap(q, (x - .7 * dx * b).astype(np.float32), (y - .7 * dy * b).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); q = z[..., None]; w.pon(material.viste(g(I[0]) * q + vida(i / N) * so * (1 - q), K[0], a, ej, tin))
        return w.fin()
    for i in range(m2 + 1):
        u = suave(np.clip((i / m2 - .06) / .88, 0, 1)) * (len(I) - 1); j = min(int(u), len(I) - 2); f = u - j; im = I[j] if f < .015 else I[j + 1] if f > .985 else rife(I[j], I[j + 1], f); kp = entre(pr, u); z = Z(kp); so = material.sombra(kp, ej); S.append((im.astype(np.uint8), z, entre(K, u), dif(im, so) * z, so))
    for i in range(N):
        im, z, k, a, so = S[i if i <= m2 else N - i]; q = z[..., None]; w.pon(material.viste(im * q + vida(i / N) * so * (1 - q), k, a, ej, tin))
    w.fin()
if __name__ == '__main__':
    P, SAL, n, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); solo = set(sys.argv[5].split(',')) if len(sys.argv) > 5 and sys.argv[5] else None; T0 = time.time(); hechos = set(open('clips-hechos.txt').read().split()) if os.path.exists('clips-hechos.txt') else set()
    for ej in [e for e in gym.EJ if (not solo or e in solo) and all(os.path.exists(f'{P}/gym-{e}_{t}.json') for t in ((0, 100) if solo else TT))][n::N]:
        s = f'gym/gym-{ej}'
        if s in hechos or time.time() - T0 > float(os.environ.get('MINUTOS', 300)) * 60: continue
        t = time.time(); ejercicio(P, ej, f'{SAL}/{s}.mp4', sum(map(ord, ej))); print(ej, round(time.time() - t), 's', flush=True)
