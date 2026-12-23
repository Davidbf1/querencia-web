# Pie, tobillo y alpargata en una sola superficie: la zapatilla es la propia piel un poco más gruesa, así que no puede quedar hueco ni descoserse.
# El tobillo lleva sus huesos y tendones en su sitio (medidas tomadas de un cuerpo humano escaneado) y gira por la articulación, dentro de su límite.
# Ejes del pie derecho: x hacia el dedo gordo, y arriba, z hacia la punta; el talón en z=0, el suelo en y=0 y el pie mide 1 de largo.
import os, numpy as np, cv2, numba as nb, mano3d as M
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter1d as gf, gaussian_filter as g3, distance_transform_edt as edt, map_coordinates as mc
NT = 240; H0 = .034; P = .0065; u = M.u; suave = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
O = np.array([-.33, -.05, -.10]); N = (102, 212, 190)                            # caja: x, y, z
# relieve del tobillo: centro, anchura y cuánto sale (o entra) la piel
RELIEVE = (((-.150, .268, .226), (.055, .042, .042), .030),                      # hueso de fuera (peroné): más bajo y más atrás
           ((.142, .325, .272), (.055, .046, .046), .017),                       # hueso de dentro (tibia): más alto y más adelante
           ((-.095, .315, .132), (.050, .080, .034), -.019), ((.090, .330, .140), (.050, .080, .036), -.013),   # surcos a los lados del tendón de Aquiles
           ((-.105, .232, .345), (.045, .032, .042), -.014), ((.105, .240, .385), (.040, .035, .050), -.007))   # huecos delante de los huesos
TENDON = (((.035, .56, .335), (.075, .25, .52), .016, .012), ((-.025, .46, .375), (-.055, .23, .58), .015, .007))   # tendones que levantan el pie
@nb.njit(cache=True)
def cruces(T, o, p, nx, ny, nz):
    D = np.zeros((nx + 1, ny, nz), np.uint8)
    for t in range(len(T)):
        a, b, c = T[t]; y0 = max(int(np.ceil((min(a[1], b[1], c[1]) - o[1]) / p)), 0); y1 = min(int((max(a[1], b[1], c[1]) - o[1]) / p), ny - 1); z0 = max(int(np.ceil((min(a[2], b[2], c[2]) - o[2]) / p)), 0); z1 = min(int((max(a[2], b[2], c[2]) - o[2]) / p), nz - 1); de = (b[1] - a[1]) * (c[2] - a[2]) - (c[1] - a[1]) * (b[2] - a[2])
        if abs(de) < 1e-14: continue
        for i in range(y0, y1 + 1):
            for j in range(z0, z1 + 1):
                y = o[1] + i * p - a[1]; z = o[2] + j * p - a[2]; v = (y * (c[2] - a[2]) - (c[1] - a[1]) * z) / de; w = ((b[1] - a[1]) * z - y * (b[2] - a[2])) / de
                if v >= 0 and w >= 0 and v + w <= 1: D[max(0, min(nx, int(np.ceil((a[0] + v * (b[0] - a[0]) + w * (c[0] - a[0]) - o[0]) / p)))), i, j] ^= 1
    for i in range(1, nx): D[i] ^= D[i - 1]
    return D[:nx]
def une(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
class Calzado:
    def __init__(s):
        fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calzado.npz')
        if os.path.exists(fn) and os.path.getmtime(fn) > os.path.getmtime(os.path.abspath(__file__)): s.__dict__.update({k: v for k, v in np.load(fn).items()}); return
        p = M.Pieza('pie', 2); v = p.M @ p.v; f = p.f; tr = p.pesos[:, [p.i['lowerleg01'], p.i['lowerleg02']]].sum(1); pie = v[tr < .3]; b = pie[pie[:, 1] < pie[:, 1].min() + .5]
        a = np.radians(np.arange(-20, 20.5, .5)); an = [np.ptp(b[:, 0] * np.cos(t) - b[:, 2] * np.sin(t)) for t in a]; t = a[int(np.argmin(an))]; Ry = np.array([[np.cos(t), 0, -np.sin(t)], [0, 1, 0], [np.sin(t), 0, np.cos(t)]])   # el pie, recto
        v = v @ Ry.T; pie = v[tr < .3]; b = pie[pie[:, 1] < pie[:, 1].min() + .5]; ta = b[b[:, 2] < b[:, 2].min() + .5]; l = np.ptp(pie[:, 2]); o = np.array([ta[:, 0].mean(), pie[:, 1].min(), pie[:, 2].min()]); v = (v - o) / l
        g = lambda q: (np.asarray(q, float) @ Ry.T - o) / l; s.tob = g(p.h[p.i['foot']]); s.pierna = u(g(p.h[p.i['lowerleg01']]) - s.tob); s.horma(v[(tr < .3) & (v[:, 1] < .16)][:, [0, 2]]); s.cuerpo(v, f)
        np.savez(fn, **{k: s.__dict__[k] for k in ('tob', 'pierna', 'H', 'v', 'f', 'g', 'lar', 'hue')})
    def horma(s, q):
        """Contorno de la suela: el de la planta, sin los huecos entre los dedos."""
        q = q[ConvexHull(q).vertices]; q = np.vstack([q, q[:1]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; c = np.stack([np.interp(np.linspace(0, l[-1], 2001)[:-1], l, q[:, j]) for j in (0, 1)], 1); c = gf(c, 95, axis=0, mode='wrap'); c = c + s.normal(c) * (.006 + .012 * suave(c[:, 1], .7, 1.))[:, None]
        i0 = int(np.argmin(c[:, 1])); c = np.roll(c, -i0, 0); c = c if c[60, 0] > c[0, 0] else np.roll(c[::-1], 1, 0); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]; s.H = np.stack([np.interp(np.linspace(0, l[-1], NT + 1)[:-1], l, np.r_[c[:, j], c[0, j]]) for j in (0, 1)], 1)
    @staticmethod
    def normal(c):
        t = np.roll(c, -1, 0) - np.roll(c, 1, 0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); return n * np.sign((n * (c - c.mean(0))).sum())
    @staticmethod
    def boca(x, y, z):
        """Cuánto falta para el borde de la zapatilla (positivo, dentro): sube en el talón y el empeine y pasa por debajo de los dos huesos."""
        q = z - .245; a = .196 + np.where(q < 0, .050 * (q / .215) ** 2, .052 * (np.minimum(q, .6) / .285) ** 2) - .008 * suave(-x, .0, .11) * np.exp(-(q / .12) ** 2); return a - y
    def cuerpo(s, v, f):
        from skimage.measure import marching_cubes as mcu
        D = cruces(v[f].astype(float) + 1.3e-5, O, P, *N) > 0; D[:, :, 0] = D[:, :, -1] = 0; ds = lambda B: ((edt(~B) - edt(B)) * P).astype(np.float32); d = ds(D); X, Y, Z = [O[i] + P * np.arange(N[i]).reshape([-1 if j == i else 1 for j in range(3)]) for i in range(3)]
        ce = ds(ds(D) < .055) + .055; w = suave(Z, .52, .66).astype(np.float32); d = np.where(w > 0, np.minimum(d, ce * w + d * (1 - w)), d); d = g3(d, 2.3)   # la puntera cubre los dedos, sin marcarlos
        for c, a, k in RELIEVE: d = d - k * np.exp(-(((X - c[0]) / a[0]) ** 2 + ((Y - c[1]) / a[1]) ** 2 + ((Z - c[2]) / a[2]) ** 2) / 2)
        for p, q, a, k in TENDON:
            p, q = np.array(p), np.array(q); r = q - p; t = np.clip(((X - p[0]) * r[0] + (Y - p[1]) * r[1] + (Z - p[2]) * r[2]) / (r @ r), 0, 1); d = d - k * np.exp(-((X - p[0] - t * r[0]) ** 2 + (Y - p[1] - t * r[1]) ** 2 + (Z - p[2] - t * r[2]) ** 2) / 2 / a ** 2) * np.sin(np.pi * np.clip(t, .02, .98)) ** .6
        m = np.zeros((N[0], N[2]), np.uint8); cv2.fillPoly(m, [np.round((s.H[:, ::-1] - (O[2], O[0])) / P * 16).astype(np.int32)], 1, shift=4); ho = ((edt(m == 0) - edt(m > 0)) * P); ho = g3(ho, 2.)[:, None]; ho = np.maximum(ho + .004 + .20 * np.maximum(Y - H0, 0), Y - .055); G = s.boca(X, Y, Z); de = suave(G, .0, .05)
        d = d * (1 - de) + une(d, ho.astype(np.float32), .045) * de; d = d - .0085 * suave(G, -.001, .007) - .0040 * np.exp(-((G - .0065) / .0050) ** 2); d = np.maximum(d, H0 * .7 - Y); d = g3(d.astype(np.float32), .7)
        q, fa, _, _ = mcu(d[:, :-4].astype(np.float32), 0); q = q * P + O; e = q[fa]; fa = fa if (np.einsum('ij,ij->i', e[:, 0], np.cross(e[:, 1], e[:, 2]))).sum() > 0 else fa[:, ::-1]; s.v, s.f = q, fa.astype(np.int64); s.g = s.boca(*q.T)
        lar = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.H, axis=0), axis=1))]; i = np.argmin(((q[:, None, [0, 2]] - s.H[None, ::2]) ** 2).sum(-1), 1) * 2; tg = np.roll(s.H, -1, 0) - s.H; s.lar = lar[i] + ((q[:, [0, 2]] - s.H[i]) * tg[i]).sum(1) / np.linalg.norm(tg[i], axis=1)
        s.hue = sum((np.exp(-(((q - np.array(c)) / (np.array(a) * .8)) ** 2).sum(1) / 2) * np.sign(k) for c, a, k in RELIEVE[:4]))
    def suela(s):
        """Suela de esparto: un cordón que sigue el contorno. Atributos: (sin uso, a lo largo, a lo alto)."""
        lar = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.H, axis=0), axis=1))]; n = s.normal(s.H); v = np.linspace(0, 1, 12); su = .014 * suave(s.H[:, 1], .74, 1.); an = lambda c, y: np.stack([c[:, 0], y, c[:, 1]], 1); ab = lambda x: .017 * np.sin(np.pi * np.clip(x, .1, .9)) ** .5 - (.006 if x in (0, 1) else 0)
        A = np.array([an(s.H * .02 + s.H.mean(0) * .98, su * .3)] + [an(s.H + n * ab(x), H0 * x + su * (1 - .6 * x)) for x in v] + [an(s.H - n * .03, H0 * .98 + su * .4)]); w = np.r_[0, v, 1]; return *tira(A), np.stack([np.zeros(A.shape[:2]), np.broadcast_to(lar, A.shape[:2]), np.broadcast_to(w[:, None], A.shape[:2])], -1).reshape(-1, 3)
    def pierna3(s, R, b):
        """Pie girado por R y pierna subiendo hacia b (en cámara). Gira por la articulación: los huesos del tobillo van rígidos con la pierna, y la piel de delante y de detrás se estira o se dobla poco a poco."""
        q = s.v - s.tob; a = R @ s.pierna; b = u(b); co = float(np.clip(a @ b, -1, 1)); an = np.arccos(co)
        if an < 1e-4: return q @ R.T
        ej = u(np.cross(a, b)); t = np.clip((s.v[:, 1] - .185) / (.12 + .20 * suave(s.v[:, 2], .22, .52)), 0, 1); t = t * t * (3 - 2 * t); r = q @ R.T; gi = lambda t: r * np.cos(t) + np.cross(ej[None], r) * np.sin(t) + ej[None] * (r @ ej)[:, None] * (1 - np.cos(t))
        fr = suave(s.v[:, 2], .18, .48)[:, None]; return gi(t[:, None] * an) * (1 - fr) + (r * (1 - t[:, None]) + gi(an) * t[:, None]) * fr   # delante la piel va tensa y recta; detrás se pliega
def tira(A):
    n, m = A.shape[:2]; i = np.arange(n - 1)[:, None] * m + np.arange(m)[None]; j = np.arange(n - 1)[:, None] * m + (np.arange(m)[None] + 1) % m; f = np.stack([i, j, j + m, i + m], -1).reshape(-1, 4); return A.reshape(-1, 3), np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
def pinta(B, I, h, lona, luz=1., tinte=(0, 0)):
    """Color de cada píxel (0 esparto, 1 lona, 2 ribete): h es la luz que recibe, lona el color Lab de la tela, luz cuánta hay en la escena."""
    x, y = B[..., 4], B[..., 5]; lona = np.asarray(lona, float); t = np.asarray(tinte, float); C = np.zeros((*I.shape, 3)); c = h - .60; ruido = cv2.resize(np.random.default_rng(7).normal(0, 1, (I.shape[0] // 3 + 1,) * 2).astype(np.float32), I.shape[::-1], interpolation=cv2.INTER_LINEAR)
    k = I == 1; e = float(np.clip(lona[0] / 46, .55, 1.25)); pun = (np.abs(y - H0 - .017) < .0032) & ((x / .034) % 1 < .58); C[k] = (lona + np.stack([48 * e * c + .8 * ruido, *(np.clip(.9 * c, -.4, .3) * lona[j] for j in (1, 2))], -1) + pun[..., None] * np.array([12 * e, 0, 3.]))[k]
    k = I == 0; tr = np.sin(2 * np.pi * (x / .028 + y * 1.1)); fi = np.cos(2 * np.pi * y * 2.5); C[k] = np.stack([71 * luz + 40 * luz * c + (5 * tr + 4 * fi) * luz, (5. + t[0]) * luz - 1.5 * c, (17.5 + t[1]) * luz + 0 * c], -1)[k]
    k = I == 2; C[k] = np.stack([lona[0] * .84 + 34 * e * c, .92 * lona[1] + 0 * c, .92 * lona[2] + 0 * c], -1)[k]; C[..., 0] = np.clip(C[..., 0], 2, 97); return cv2.cvtColor(C.astype(np.float32), cv2.COLOR_LAB2RGB) * 255
def tipos(I, B, pieza_suela, pieza_cuerpo):
    """0 esparto, 1 lona, 2 ribete, 3 piel; el borde lo decide cada píxel, sin escalones."""
    g = B[..., 3]; return np.where(I == pieza_suela, 0, np.where(I == pieza_cuerpo, np.where(g > .0125, 1, np.where(g > .0005, 2, 3)), -1))
if __name__ == '__main__':
    import coloca as Co, time; t0 = time.time(); Q = []; Z3 = Calzado(); print(len(Z3.v), len(Z3.f), round(time.time() - t0, 1))
    for h in np.arange(.26, .52, .04): m = (np.abs(Z3.v[:, 1] - h) < .006); q = Z3.v[m]; print(round(h, 2), 'x', q[:, 0].min().round(3), q[:, 0].max().round(3), 'z', q[:, 2].min().round(3), q[:, 2].max().round(3))
    for d, o, lona, b in (((-.45, -.24, .86), (0, .96, .27), (62, 18, 66), (0, 1, 0)), ((-.26, -.66, .70), (-.10, .70, .70), (38, 6, -34), (0, 1, 0)), ((-.98, -.12, .1), (0, .99, .1), (42, 44, 26), (0, 1, 0)), ((.98, -.05, .1), (0, .99, .1), (42, 44, 26), (0, 1, 0)), ((0, -.1, -1), (0, 1, 0), (52, 4, 8), (0, 1, 0)), ((.96, -.22, -.05), (.1, .45, .89), (45, -18, 22), (-.80, .16, -.58))):
        T = 1200; E = 860; R = Co.marco2(d, o); a = lambda q: np.stack([q[:, 0] * E + T / 2, T * .46 - q[:, 1] * E, q[:, 2] * E], 1); v, f, at = Z3.suela(); q = Z3.pierna3(R, np.array(b, float)); pz = [(a((v - Z3.tob) @ R.T), f, at), (a(q), Z3.f, np.stack([Z3.g, Z3.lar, Z3.v[:, 1]], 1))]
        Z, I, B = M.traza(pz, T); h = Co.sombrea(Z, I, B, E * .03); ti = tipos(I, B, 0, 1); c = pinta(B, ti, h, lona); sk = cv2.cvtColor(np.stack([62 + 46 * (h - .5), 20 + 0 * h, 26 + 0 * h], -1).astype(np.float32), cv2.COLOR_LAB2RGB) * 255; c = np.where((ti == 3)[..., None], sk, c); im = np.where((I >= 0)[..., None], c, 150); Q.append(cv2.resize(im.astype(np.float32), (600, 600), interpolation=cv2.INTER_AREA))
    cv2.imwrite('alp.jpg', np.clip(np.vstack([np.hstack(Q[:3]), np.hstack(Q[3:])])[..., ::-1], 0, 255).astype(np.uint8), [1, 92])
