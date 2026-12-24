# Movimiento de verdad entre dos posturas, como en una película: un solo plano, siempre nítido, con los brazos moviéndose.
# Los tramos (17 fotogramas cada uno, de guía a guía) los calcula .github/movimiento/mueve.py sobre el recorte del gesto; aquí se unen,
# se quita lo repetido, se reparte el tiempo para que arranque y frene con suavidad, y se pone sobre el escenario vivo.
# Uso: python pelicula.py <base.webp> <guía final.png> <salida.mp4> <segundos> <tramo.npy|tramo.npy@2,3,4 (fotogramas que se saltan)> …
import cv2, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clips import FPS, QUIETO, T, Video, rife, suave
from recorte import alfa
from vida import Vida
X0, Y0, L = 254, 392, 512   # el recorte del gesto dentro de la foto de 1024
# cambia de hombros a caderas; la cabeza, el cielo y las zapatillas son siempre los de la foto
HOMBROS, CARA = int(os.environ.get('HOMBROS', 98)), int(os.environ.get('CARA', 258))
BANDA = np.zeros((L, L), np.float32); BANDA[HOMBROS:430, 8:-8] = 1; cv2.ellipse(BANDA, (CARA, HOMBROS), (46, 31), 0, 0, 360, 0, -1); BANDA = cv2.GaussianBlur(BANDA, (0, 0), 4.5)
lee = lambda f: cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB).astype(np.float32)
def recorte(im): return im[Y0:Y0 + L, X0:X0 + L]
def tono(a, b):
    """Lleva el recorte calculado al color de la foto, midiendo donde no se mueve nada (cabeza y zapatillas)."""
    q = np.r_[0:92, 440:L]; m, d = a[q].reshape(-1, 3), b[q].reshape(-1, 3); return (a - m.mean(0)) * (d.std(0) / (m.std(0) + 1e-3)) + d.mean(0)
def une(tramos):
    fr = []
    for t in tramos:
        f, _, fuera = t.partition('@'); a = np.load(f); no = {int(x) for x in fuera.split(',') if x}
        fr += [a[i].astype(np.float32) for i in range(len(a)) if i not in no and (i or not fr)]
    return fr
def ritmo(fr, n):
    """Reparte los fotogramas por cuánto se mueven los brazos: arranca y frena despacio, sin parones en las uniones."""
    g = [cv2.GaussianBlur(cv2.cvtColor(f.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 2)[150:410] for f in fr]
    d = np.array([np.sqrt(np.mean((b - a) ** 2)) for a, b in zip(g, g[1:])]); d = np.maximum(d - np.percentile(d, 8) * .8, .02 * d.mean()); s = np.r_[0, np.cumsum(d)]; s /= s[-1]
    t = np.linspace(0, 1, n); return np.interp(.25 * (3 * t * t - 2 * t ** 3) + .75 * suave(t), s, np.arange(len(fr)))
def compone(base, x):
    o = base.copy(); z = BANDA[..., None]; r = recorte(o); r[:] = x * z + r * (1 - z); return o
def figura(im): return cv2.GaussianBlur(cv2.dilate(np.clip(alfa(im, np.array([[150, 60], [330, 60], [70, 440], [410, 440]])), 0, 1), np.ones((5, 5))), (0, 0), 1.5)
def pelicula(base, guia, sal, seg, tramos, semilla=1, vuelta=None):
    A = lee(base); A = cv2.resize(A, (T, T)) if A.shape[0] != T else A; bA = recorte(A).copy(); B = compone(A, cv2.resize(lee(guia), (L, L), interpolation=cv2.INTER_AREA))
    fr = une(tramos); fr = [tono(cv2.resize(f, (L, L), interpolation=cv2.INTER_CUBIC), bA) for f in fr]; fr[0], fr[-1] = bA, recorte(B).copy()
    # RITMO=fijo: la toma ya viene con el tiempo repartido (movimiento/alisa.py)
    n = int(seg * FPS); u = np.linspace(0, len(fr) - 1, n) if os.environ.get('RITMO') == 'fijo' else ritmo(fr, n); S = []
    for v in u:
        j = min(int(v), len(fr) - 2); r = v - j; S.append(fr[j] if r < .06 else fr[j + 1] if r > .94 else rife(fr[j], fr[j + 1], r))
    # el detalle fino que se pierde al calcular el movimiento se recupera con un enfoque leve, que entra y sale con el gesto
    e = lambda x, k: x + k * (x - cv2.GaussianBlur(x, (0, 0), 1.1)); S = [e(x, .55 * min(1, 6 * min(i, n - 1 - i) / n)) for i, x in enumerate(S)]
    fA, fB = figura(A), figura(B); C = [compone(A, x) for x in S]; dif = [cv2.GaussianBlur(cv2.dilate((np.abs(c - A).max(-1) > 14).astype(np.float32), np.ones((9, 9))), (0, 0), 3) for c in C]
    tapa = np.maximum(np.maximum(fA, fB), np.max(dif, 0)); vida = Vida(A, QUIETO, semilla, tapa=tapa, llamas=False)
    for f, orden in ((sal, C), (vuelta, C[::-1])):
        if not f: continue
        w = Video(f)
        for i, c in enumerate(orden):
            k = i / n if f == sal else i / n; d = dif[i] if f == sal else dif[n - 1 - i]; z = np.clip(np.maximum(np.minimum(fA, fB) if 0 < i < n - 1 else (fA if (i == 0) == (f == sal) else fB), d), 0, 1)[..., None]
            w.pon(c * z + vida(k) * (1 - z))
        w.fin()
    return A, B
if __name__ == '__main__':
    a = sys.argv; pelicula(a[1], a[2], a[3], float(a[4]), a[5:], vuelta=os.environ.get('VUELTA'))
