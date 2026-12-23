# De pie y tumbado, el pintor cambia a veces el color de la ropa o acorta el jersey. Aquí se le devuelve la ropa de la imagen de referencia (sentado) ANTES de poner manos y zapatillas:
# mismo color de camiseta y de pantalón, con sus pliegues, luces y sombras.
# Uso: python viste.py <carpeta con webp y json> <salida> <grupo…>
import json, os, sys, cv2, numpy as np
from recorte import alfa
T = 1024; lee = lambda f: cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); lab = lambda z: cv2.cvtColor(np.clip(z, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB); rgb = lambda z: np.clip(cv2.cvtColor(z.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255
suave = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); u = lambda v: v / max(np.hypot(*v), 1e-6)
def prendas(l, k):
    """Color de la camiseta, del pantalón y de la cara (mediana de cada zona)."""
    S, H = k[5:7].mean(0), k[11:13].mean(0); z = np.zeros((T, T), np.uint8); cv2.fillConvexPoly(z, np.int32([k[5] * .75 + k[6] * .25 + (H - S) * .2, k[6] * .75 + k[5] * .25 + (H - S) * .2, k[12] * .9 + k[11] * .1 - (H - S) * .3, k[11] * .9 + k[12] * .1 - (H - S) * .3]), 1)
    p = np.zeros((T, T), np.uint8); [cv2.line(p, tuple(np.int32(k[a] * .7 + k[b] * .3)), tuple(np.int32(k[a] * .25 + k[b] * .75)), 1, int(np.hypot(*(H - S)) * .14)) for a, b in ((11, 13), (12, 14))]
    c = np.zeros((T, T), np.uint8); cv2.circle(c, tuple(np.int32(k[0])), max(5, int(np.hypot(*(H - S)) * .09)), 1, -1); return [np.median(l[m > 0], 0) for m in (z, p, c)]
def viste(im, k, meta):
    l = lab(im); cs, cp, piel = prendas(l, k); ms, mp, _ = meta; a = np.clip(alfa(im, k * 480 / T), 0, 1); S, H = k[5:7].mean(0), k[11:13].mean(0); L = np.hypot(*(H - S)); e = u(H - S); y, x = np.mgrid[:T, :T].astype(np.float32); t = (x - H[0]) * e[0] + (y - H[1]) * e[1]; q = np.abs((x - H[0]) * e[1] - (y - H[1]) * e[0])
    dif = float(np.hypot(*(cs - cp)[1:])); f = lambda c: np.asarray(c)[1:] / (c[0] + 10); C = l[..., 1:] / (l[..., :1] + 10); D = lambda c: np.linalg.norm(C - f(c), axis=2); dc, dp, dk = D(cs), D(cp), D(piel); o = l.copy()
    baja = suave(t, -.10 * L, .12 * L) if dif < 16 else (suave(dc - dp, -.08, .08) if dif > 24 else suave(t, -.10 * L, .12 * L)) * suave(t, -.75 * L, -.55 * L)                         # dónde es pantalón: por el color y, si son parecidos, por la altura
    baja = np.where(t > .30 * L, np.where(q > .62 * L, baja, 1.), baja); r = np.full((T, T), 9e3, np.float32)
    for w, c in ((9, 7), (10, 8)): m = k[w] + u(k[w] - k[c]) * .22 * L; r = np.minimum(r, np.hypot(x - m[0], y - m[1]))                                                             # cerca de las manos, de los tobillos y del cuello manda el color; en lo demás, si es la persona, es ropa
    pie = min((k[15] - H) @ e, (k[16] - H) @ e); ho = np.minimum(np.hypot(*(np.stack([x, y]) - ((k[5] + k[6]) / 2 - e * .02 * L)[:, None, None])), 9e3); no_piel = suave(dk - np.minimum(dc, dp), -.06, .06)
    libre = suave(r, .30 * L, .40 * L) * suave(pie - .14 * L - t, 0, .1 * L) * suave(t, .02 * L, .12 * L); torso = suave(.34 * L - q, 0, .05 * L) * suave(t, -.78 * L, -.68 * L) * suave(-.30 * L - t, 0, .1 * L) * suave(r, .30 * L, .40 * L)
    ropa = np.maximum(no_piel, np.maximum(libre, torso)) * suave(a, .3, .8) * suave(t, -1.10 * L, -1.02 * L) * np.maximum(suave(t, -.99 * L, -.93 * L), suave(q, .20 * L, .27 * L))
    ropa = cv2.GaussianBlur(cv2.medianBlur((ropa * 255).astype(np.uint8), 5).astype(np.float32) / 255, (0, 0), 1.); baja = cv2.GaussianBlur(baja.astype(np.float32), (0, 0), 1.2)
    for c, m, w in ((cs, ms, ropa * (1 - baja)), (cp, mp, ropa * baja)):                                                                                                             # el matiz de la prenda buena, con la luz de esta escena
        lu = np.clip(m[0] / max(c[0], 5), .82, 1.35); g = np.stack([l[..., 0] * lu, *np.moveaxis((l[..., :1] * lu + 10) * (f(m) + (C - f(c)) * .6), 2, 0)], 2); o = o + (g - l) * w[..., None]
    o[..., 0] = o[..., 0].clip(0, 100); return rgb(o)
if __name__ == '__main__':
    en, sal = sys.argv[1:3]; os.makedirs(sal, exist_ok=True); K = lambda n: np.array(json.load(open(f'{en}/{n}.json'))['k'], float)[:, :2] * T / 480
    for g in sys.argv[3:]:
        meta = prendas(lab(lee(f'{en}/{g}_sentado.webp')), K(f'{g}_sentado'))
        for p in ('montana', 'tumbado', 'tumbado-vientre', 'torsion-tumbado', 'torsion-tumbado~'):
            n = f'{g}_{p}'
            if os.path.exists(f'{en}/{n}.webp'): cv2.imwrite(f'{sal}/{n}.webp', viste(lee(f'{en}/{n}.webp'), K(n), meta)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 95]); print(n, flush=True)
