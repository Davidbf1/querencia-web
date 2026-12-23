# Un solo escenario por profesor: se recorta a la persona de cada postura y se coloca sobre el mismo lugar (el de «sentado»), para que al pasar
# de una a otra solo se mueva ella: ni barrotes, ni cuadros, ni velas que aparecen y desaparecen. También iguala el color de su ropa.
# Uso: LAMA=<lama.onnx> python fondo.py <entrada con manos ya puestas> <esqueletos> <salida> <grupo…>
import cv2, glob, json, os, sys, time, numpy as np
from recorte import alfa
import coloca as C
T = 1024; lee = lambda f: cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); lab = lambda z: cv2.cvtColor(np.clip(z, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB); rgb = lambda z: np.clip(cv2.cvtColor(z.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255
elip = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1,) * 2); suave = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def cuerpo(k, amp=1.):
    """Zona generosa alrededor del esqueleto: lo recortado fuera de ella (una vela, una planta) no es la persona."""
    z = np.zeros((T, T), np.uint8); L = np.hypot(*(k[5:7].mean(0) - k[11:13].mean(0))); q = lambda p: tuple(int(t) for t in p)
    for i, j, r in ((5, 7, .32), (7, 9, .32), (6, 8, .32), (8, 10, .32), (5, 6, .4), (5, 11, .42), (6, 12, .42), (11, 13, .45), (12, 14, .45), (13, 15, .42), (14, 16, .42), (11, 12, .45)): cv2.line(z, q(k[i]), q(k[j]), 1, int(2 * r * L * amp))
    cv2.circle(z, q(k[0] + (k[0] - k[5:7].mean(0)) * .25), int(.72 * L * amp), 1, -1)
    for w, c in ((9, 7), (10, 8)): e = k[w] - k[c]; e = e / max(np.hypot(*e), 1); cv2.circle(z, q(k[w] + e * .25 * L), int(.4 * L * amp), 1, -1)
    for w, c in ((15, 13), (16, 14)): cv2.circle(z, q(k[w]), int(.45 * L * amp), 1, -1)
    return z
def persona(im, k):
    a = np.clip(alfa(im, k * 480 / T), 0, 1); z = cuerpo(k); a = a * cv2.GaussianBlur(z.astype(np.float32), (0, 0), 3); n, L, st, _ = cv2.connectedComponentsWithStats((a > .4).astype(np.uint8)); g = 1 + int(np.argmax(st[1:, 4])); ok = (L == g)
    for i in range(1, n):
        if i != g and st[i, 4] > 60 and (cv2.dilate((L == i).astype(np.uint8), elip(14)) > 0)[ok].any(): ok |= L == i      # un dedo separado por una sombra sigue siendo suyo
    return a * cv2.GaussianBlur(cv2.dilate(ok.astype(np.float32), elip(4)), (0, 0), 1.5)
def rellena(s, im, m):
    """Quita a la persona y deja el lugar como si no estuviera."""
    y, x = np.nonzero(m); c = ((x.min() + x.max()) // 2, (y.min() + y.max()) // 2); r = int(min(512, max(np.ptp(x), np.ptp(y)) / 2 + 90)); x0, y0 = [int(np.clip(t - r, 0, T - 2 * r)) for t in c]; q = slice(y0, y0 + 2 * r), slice(x0, x0 + 2 * r)
    b = s.lama(im[q].astype(np.float32), m[q].astype(np.uint8)); w = cv2.GaussianBlur(m[q].astype(np.float32), (0, 0), 2)[..., None]; o = im.astype(np.float32).copy(); o[q] = b * w + o[q] * (1 - w); return o
def limpio(im, a):
    """El color propio de la persona en su borde, sin el fondo viejo mezclado."""
    d = (a > .96).astype(np.float32); f = im.astype(np.float32); B = cv2.GaussianBlur(f * d[..., None], (0, 0), 2.2) / np.maximum(cv2.GaussianBlur(d, (0, 0), 2.2), 1e-3)[..., None]; hay = cv2.GaussianBlur(d, (0, 0), 2.2) > .02; w = (suave(a, .55, .97) + ~hay).clip(0, 1)[..., None]; return f * w + B * (1 - w)
def ropa(im, a, k):
    """Color de la camiseta y del pantalón (sin piel)."""
    l = lab(im); S = k[5:7].mean(0); H = k[11:13].mean(0); m = lambda p, r=9: np.median(l[int(p[1]) - r:int(p[1]) + r, int(p[0]) - r:int(p[0]) + r].reshape(-1, 3), 0)
    return m(S * .55 + H * .45, 12), np.mean([m(k[11] * .5 + k[13] * .5), m(k[12] * .5 + k[14] * .5)], 0), m(k[0], 8)
def igual_ropa(im, a, k, meta, que):
    """Lleva el tono de la prenda al de la imagen de referencia conservando pliegues, luces y sombras."""
    l = lab(im); cs, cp, piel = ropa(im, a, k); ms, mp, _ = meta; o = l.copy(); H = k[11:13].mean(0); S = k[5:7].mean(0); e = (H - S) / np.hypot(*(H - S)); y, x = np.mgrid[0:T, 0:T].astype(np.float32); t = (x - H[0]) * e[0] + (y - H[1]) * e[1]; L = np.hypot(*(H - S))
    for c, m, zona, n in ((cs, ms, 1 - suave(t, -.02 * L, .06 * L), 'camiseta'), (cp, mp, suave(t, -.02 * L, .06 * L), 'pantalon')):
        if n not in que: continue
        d = np.hypot(l[..., 1] - c[1], l[..., 2] - c[2]); dp = np.hypot(l[..., 1] - piel[1], l[..., 2] - piel[2]); w = cv2.GaussianBlur((suave(d, 26, 14) if False else 1 - suave(d, 14, 26)) * suave(dp - d, -4, 4), (0, 0), 1.2) * zona * a
        cr = np.hypot(*m[1:]) / max(np.hypot(*c[1:]), 6); g = np.stack([l[..., 0] * np.clip(m[0] / max(c[0], 5), .6, 1.7), m[1] + (l[..., 1] - c[1]) * min(cr, 1.3), m[2] + (l[..., 2] - c[2]) * min(cr, 1.3)], 2); o = o * (1 - w[..., None]) + g * w[..., None]
    o[..., 0] = o[..., 0].clip(0, 100); return rgb(o)
def grupo(s, en, esq, sal, g):
    K = lambda n: np.array(json.load(open(f'{esq}/{n}.json'))['k'])[:, :2] * T / 480; F = sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{en}/{g}_*.webp')); b = f'{g}_sentado'; os.makedirs(sal, exist_ok=True)
    A = {}
    def al(n):
        if n not in A:
            f = f'{sal}/alfa/{n}.png'; os.makedirs(f'{sal}/alfa', exist_ok=True)
            if not os.path.exists(f): im = lee(f'{en}/{n}.webp'); cv2.imwrite(f, (persona(im, K(n)) * 255).astype(np.uint8))
            A[n] = cv2.imread(f, 0).astype(np.float32) / 255
        return A[n]
    base = lee(f'{en}/{b}.webp'); m = cv2.dilate((al(b) > .08).astype(np.uint8), elip(9)); lugar = rellena(s, base, m); cv2.imwrite(f'{sal}/alfa/{g}_lugar.webp', lugar[..., ::-1].clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95])
    for n in F:
        if os.path.exists(f'{sal}/{n}.webp'): continue
        t = time.time(); p = n[len(g) + 1:]; im = lee(f'{en}/{n}.webp').astype(np.float32); k = K(n)
        if p.startswith('sentado') and n != b: a = al(n); a = suave(a, .08, .92); o = limpio(im, a) * a[..., None] + lugar * (1 - a[..., None])
        else: o = im
        cv2.imwrite(f'{sal}/{n}.webp', o[..., ::-1].clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95]); print(n, round(time.time() - t, 1), flush=True)
if __name__ == '__main__':
    s = C.Colocador(os.environ['LAMA'])
    for g in sys.argv[4:]: grupo(s, *sys.argv[1:4], g)
