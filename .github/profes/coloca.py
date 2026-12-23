# Pone manos humanas de verdad (mano3d.py) en las imágenes de los profesores: borra la que inventó el pintor, continúa la ropa o el fondo por debajo
# y coloca la nueva en la muñeca, con el gesto medido en vídeos reales y el tono y la luz de la piel de esa misma persona.
# Uso: python coloca.py <entrada> <salida> [imagen|grupo,…]   (LAMA=<lama.onnx>)
import sys, os, json, glob, numpy as np, cv2, mano3d as M
u = M.u; SS = 5
# Dedo → (cuánto se arrima al corazón 0-1, nudillo, media, punta); pulgar → (opone, junta, nudillo, punta). En grados.
GESTO = {
 'reposo':  {'2': (.55, 14, 24, 10), '3': (0, 18, 28, 12), '4': (.6, 22, 32, 14), '5': (.55, 26, 34, 16), 'pulgar': (12, 14, 8, 12)},
 'rodilla': {'2': (.45, 18, 24, 12), '3': (0, 20, 27, 14), '4': (.6, 23, 29, 14), '5': (.5, 26, 32, 16), 'pulgar': (10, 12, 6, 10)},
 'juntas':  {'2': (.98, -2, 2, 1), '3': (0, -2, 2, 1), '4': (.98, -2, 2, 1), '5': (.95, -2, 3, 1), 'pulgar': (-34, 20, 4, 4)},
 'cruzada': {'2': (.75, 20, 18, 8), '3': (0, 22, 20, 8), '4': (.8, 24, 22, 10), '5': (.75, 26, 26, 12), 'pulgar': (6, 16, 6, 10)},
 'abierta': {'2': (.7, 3, 6, 4), '3': (0, 4, 7, 4), '4': (.75, 6, 9, 5), '5': (.6, 8, 12, 6), 'pulgar': (6, 20, 4, 6)},
 'cuelga':  {'2': (.7, 16, 26, 12), '3': (0, 22, 32, 14), '4': (.7, 28, 36, 16), '5': (.65, 32, 38, 18), 'pulgar': (2, 24, 10, 14)},
}
# Mano derecha de la persona (la izquierda es su espejo). d: hacia dónde van los dedos; o: hacia dónde mira el dorso; x derecha, y arriba, z hacia quien mira.
# rel: los dedos siguen la línea del antebrazo; c: palmas juntas en el centro; s: sombra sobre lo que toca; f: la izquierda queda detrás.
P0 = dict(rel=0., c=0., s=.5, f=0.)
POSE = {
 'rodillas': dict(d=(-.42, -.62, .66), o=(-.12, .62, .78), g='rodilla'), 'cuello': dict(d=(-.42, -.62, .66), o=(-.12, .62, .78), g='rodilla'),
 'sentado': dict(d=(.50, -.80, .34), o=(-.30, .20, .93), g='cruzada', f=1.), 'vientre': dict(d=(.95, -.24, .16), o=(-.10, .22, .97), g='cruzada', f=1.),
 'rezo': dict(d=(.13, 1, -.08), o=(-1, .13, .14), g='juntas', c=1., s=.35), 'pecho': dict(d=(.13, 1, -.08), o=(-1, .13, .14), g='juntas', c=1., s=.35),
 'arriba': dict(d=(-.04, 1, .08), o=(-.70, .05, -.70), g='abierta', rel=.5, s=0.), 'montana': dict(d=(.04, -1, .12), o=(-.86, 0, .50), g='cuelga', rel=.5, s=.25),
 'tumbado': dict(d=(-.14, -1, .06), o=(-.42, .06, .90), g='reposo', rel=.6)}
def cual(n): return next((c for c in ('vientre', 'rezo', 'pecho', 'arriba', 'rodillas', 'cuello', 'montana', 'tumbado') if c in n), 'sentado')
def postura(n):
    """Una postura o el punto intermedio entre dos."""
    n = n.split('_', 2)[2] if n.count('_') >= 2 else n
    if '__' in n: a, r = n.split('__'); b, t = r.rsplit('_', 1); w = [(cual(a), 1 - int(t) / 100), (cual(b), int(t) / 100)]
    else: w = [(cual(n), 1.)]
    q = {c: sum(np.asarray({**P0, **POSE[p]}[c], float) * x for p, x in w) for c in ('d', 'o', 'rel', 'c', 's', 'f')}; q['g'] = {f: tuple(sum(np.asarray(GESTO[POSE[p]['g']][f], float) * x for p, x in w)) for f in ('2', '3', '4', '5', 'pulgar')}
    q['f'] = 1. if any(POSE[p].get('f') for p, x in w if x > .2) else 0.; return q
suave = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
class Colocador:
    def __init__(s, lama):
        import onnxruntime as ort; o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get('HILOS', 4)); s.l = ort.InferenceSession(lama, o, providers=['CPUExecutionProvider']); s.m = m = M.Mano(2)
        q = lambda f: (lambda v: u(v - m.dorso * (v @ m.dorso)))(m.t[m.i[f'finger{f}-1']] - m.h[m.i[f'finger{f}-1']]); b = q('3'); s.ab = {f: float(np.degrees(np.arctan2(np.cross(q(f), b) @ m.dorso, q(f) @ b))) for f in '2345'}
        s.pulgar = m.pesos[:, [m.i[f'finger1-{j}'] for j in (1, 2, 3)]].sum(1); r = m.M @ m.v; N = M.normales(r, m.f); s.una = np.zeros(len(r))                                                    # uñas: el dorso de cada punta
        for f in '12345':
            i = m.i[f'finger{f}-3']; e = m.t[i] - m.h[i]; t = (r - m.h[i]) @ e / (e @ e); lado = np.linalg.norm(r - m.h[i] - t[:, None] * e, axis=1) / np.linalg.norm(e); do = u(m.dorso * .5 + m.radial * .6) if f == '1' else m.dorso; s.una = np.maximum(s.una, (m.pesos[:, i] > .8) * suave(t, .45, .55) * (1 - suave(t, .98, 1.08)) * suave(N @ do, .62, .85))
        s.palmas()
    def palmas(s):
        """Palmas juntas: se abre o cierra cada dedo hasta que su yema toca a la de la otra mano."""
        p = POSE['rezo']; g = {f: list(v) for f, v in GESTO['juntas'].items()}; w = {f: s.m.pesos[:, s.m.i[f'finger{f}-3']] > .8 for f in '2345'}; palma = s.m.pesos[:, [s.m.i[b] for b in ('wrist', 'metacarpal1', 'metacarpal2', 'metacarpal3', 'metacarpal4')]].sum(1) > .8; lo, hi = ({f: x for f in '2345'} for x in (-25., 35.))
        for _ in range(9):
            for f in '2345': g[f][1] = (lo[f] + hi[f]) / 2
            v = s.m.pon({f: ((x[0] * s.ab[f], *x[1:]) if f in s.ab else x) for f, x in g.items()}, p['d'], p['o'], (.9, .3, .3)); t = np.percentile(v[palma, 0], 99.5)
            for f in '2345': (hi if v[w[f], 0].max() > t else lo)[f] = g[f][1]
        GESTO['juntas'] = {f: tuple(v) for f, v in g.items()}
    def lama(s, z, mk):
        a = cv2.resize(z.astype(np.float32), (512, 512), interpolation=cv2.INTER_CUBIC).clip(0, 255); b = (cv2.resize(mk.astype(np.float32), (512, 512)) > .15).astype(np.float32); n = [i.name for i in s.l.get_inputs()]
        r = s.l.run(None, {n[0]: a.transpose(2, 0, 1)[None] / 255, n[1]: b[None, None]})[0][0].transpose(1, 2, 0); r = r * (255 if r.max() < 2 else 1); return cv2.resize(np.clip(r, 0, 255).astype(np.float32), z.shape[1::-1], interpolation=cv2.INTER_AREA)
    @staticmethod
    def piel(im, k):
        """Cuánto se parece cada punto a la piel de la cara, sea cual sea la luz que le dé."""
        L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2LAB); x, y = k[0]; r = max(9, abs(k[1][0] - k[2][0]) * .8); yy, xx = np.mgrid[:1024, :1024]; c = L[np.hypot(xx - x, (yy - y) / 1.1) < r]; l = np.percentile(c[:, 0], [35, 90]); c = np.median(c[(c[:, 0] > l[0]) & (c[:, 0] < l[1])], 0)
        C = L[..., 1:] / (L[..., :1] + 8); f = c[1:] / (c[0] + 8); an = np.linalg.norm(k[5] - k[6]); ho, ca = (k[5] + k[6]) / 2, (k[11] + k[12]) / 2; T = []
        def mira(q, r): x, y = [int(np.clip(t, 6, 1017)) for t in q]; return np.median(C[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 2), 0)
        for t in (.22, .35, .5, .65, .85): T += [ho + (ca - ho) * t + (e * an * .22, 0) for e in (-1, 0, 1)]
        T += [(k[a] * (1 - t) + k[b] * t) for a, b in ((11, 13), (12, 14)) for t in (.35, .6)] + [k[9] + (an * .75, 0), k[10] - (an * .75, 0)]
        T = [mira(q, 5) for q in T if min(np.linalg.norm(q - k[9]), np.linalg.norm(q - k[10])) > an * .45] + [mira(k[a] * (1 - t) + k[b] * t, 3) for a, b in ((5, 7), (6, 8), (7, 9), (8, 10)) for t in (.3, .5)]; T = [z for z in T if .09 < np.linalg.norm(z - f) < .5]; F = [f]
        for a, b in ((7, 9), (8, 10)):                                       # la propia mano, por si le da otra luz que a la cara
            e = u(k[b] - k[a]); B = [mira(k[b] + e * an * t + np.array([-e[1], e[0]]) * an * h, 2) for t in (.12, .2, .28) for h in (-.05, 0, .05)]; B = [z for z in B if np.linalg.norm(z - f) < .26 and all(np.linalg.norm(z - q) > 1. * np.linalg.norm(z - f) or np.linalg.norm(z - q) > .15 for q in T)]
            if len(B) > 3 and T: F.append(np.median(B, 0))
        d = np.min([np.linalg.norm(C - g, axis=2) for g in F], 0); p = 1 - suave(d, .14, .34)
        for z in T: dz = min(np.linalg.norm(z - g) for g in F); p = p * (suave(np.linalg.norm(C - z, axis=2) - d, -.25 * dz, .1 * dz) if dz > .07 else 1)   # la ropa y el fondo, si su color está cerca del de la piel
        if T and min(np.linalg.norm(z - f) for z in T) < .24:                    # ropa de color casi piel: cada mano se recorta aprendiendo su color y el de lo que la rodea
            yy, xx = np.mgrid[:1024, :1024]; ima = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
            for a, b in ((7, 9), (8, 10)):
                e = u(k[b] - k[a]); h = an * .5; r = int(1.5 * h); x0, y0 = [int(np.clip(t, 0, 1024 - 2 * r)) for t in k[b] + e * .45 * h - r]; w = slice(y0, y0 + 2 * r), slice(x0, x0 + 2 * r); S = (xx[w] - k[b][0]) * e[0] + (yy[w] - k[b][1]) * e[1]; Q = np.abs((xx[w] - k[b][0]) * e[1] - (yy[w] - k[b][1]) * e[0]); D = np.hypot(S - .45 * h, Q)
                m = np.full(D.shape, cv2.GC_PR_BGD, np.uint8); m[D > 1.05 * h] = cv2.GC_BGD; m[(p[w] > .5) & (D < .95 * h)] = cv2.GC_PR_FGD; m[(S > .1 * h) & (S < .5 * h) & (Q < .16 * h)] = cv2.GC_PR_FGD; m[(S > .2 * h) & (S < .42 * h) & (Q < .05 * h)] = cv2.GC_FGD; m[(S < -.35 * h) & (p[w] < .5)] = cv2.GC_BGD
                o = min(np.linalg.norm(k[b] - k[c]) for c in (9, 10) if c != b)
                try: cv2.grabCut(cv2.resize(ima[w], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), mm := cv2.resize(m, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
                except cv2.error: continue
                g = cv2.resize(((mm == 1) | (mm == 3)).astype(np.float32), D.shape[::-1], interpolation=cv2.INTER_AREA); nc, et = cv2.connectedComponents((g > .5).astype(np.uint8)); v = np.bincount(et[(S > 0) & (S < .5 * h) & (Q < .2 * h)], minlength=nc); v[0] = 0; g = g * cv2.dilate((et == v.argmax()).astype(np.uint8), np.ones((3, 3), np.uint8)); ar = (g > .5).sum() / h / h
                if .12 < ar < 1.1: z = p[w]; p[w] = np.where(D < 1.05 * h, np.maximum(g, z * (S < -.05 * h) if o > h else np.maximum(g, z)), z)
        return L, cv2.GaussianBlur(p.astype(np.float32), (0, 0), 1.), c
    def __call__(s, im, k, n, L, mira=False):
        k = np.asarray(k, float)[:, :2] * 1024 / 480; q = postura(n); lab, pi, cara = s.piel(im, k); mu = [k[10].copy(), k[9].copy()]; co = [k[8], k[7]]; yy, xx = np.mgrid[:1024, :1024].astype(np.float32); mano = np.zeros((1024, 1024), np.float32); zona = mano.copy(); eje = []
        for i in (0, 1):                                                     # la muñeca, centrada en la piel que se ve
            a = u(mu[i] - co[i]); p = np.array([-a[1], a[0]]); S = (xx - mu[i][0]) * a[0] + (yy - mu[i][1]) * a[1]; Q = (xx - mu[i][0]) * p[0] + (yy - mu[i][1]) * p[1]; w = pi * (np.abs(S - .05 * L) < .13 * L) * (np.abs(Q) < .34 * L)
            if w.sum() > 25 and q['c'] < .5: mu[i] = mu[i] + p * float(np.clip((w * Q).sum() / w.sum(), -.2 * L, .2 * L))
            eje.append(a); cen = mu[i] + a * .5 * L; zona = np.maximum(zona, (np.hypot(xx - cen[0], yy - cen[1]) < .85 * L) * 1.)
        c = (mu[0] + mu[1]) / 2
        if q['c'] > .3:
            w = pi * (np.abs(xx - c[0]) < .3 * L) * (yy < c[1]) * (yy > c[1] - .7 * L); c = np.array([(w * xx).sum() / max(w.sum(), 1), c[1]]) if w.sum() > 80 else c; zc = (np.abs(xx - c[0]) < (.17 + .52 * np.clip((yy - c[1]) / L + 1.4, 0, 1.4) / 1.4) * L + (yy > c[1] - .3 * L) * .4 * L) & (yy < c[1] + .36 * L) & (yy > c[1] - 1.42 * L); zona = zona * (1 - (q['c'] > .5)) if q['c'] > .5 else zona; zona = np.maximum(zona, zc * 1.)
            if q['c'] > .5:                                              # el antebrazo sale del centro del puño de la manga
                for i in (0, 1):
                    e = (1, -1)[i]; w = pi * zona * (yy > c[1] - .3 * L) * ((c[0] - xx) * e > .2 * L); w = w * (w > .5)
                    if w.sum() > 40: le = (c[0] - xx) * e; m2 = w * (le > np.percentile(le[w > .5], 75)); pu = np.array([(m2 * xx).sum(), (m2 * yy).sum()]) / m2.sum(); mu[i] = np.array([c[0] - e * .13 * L, c[1]]); co[i] = mu[i] + u(pu - mu[i]) * L; eje[i] = u(mu[i] - co[i])
        V = []
        for i in (0, 1):
            e = (1, -1)[i]; b2 = u(mu[i] - co[i]) * (e, -1); b = np.array([*b2, .25 + .2 * q['c']]); d = q['d'] * (1 - q['rel']) + np.array([*b2, q['d'][2]]) * q['rel']; g = {f: ((v[0] * s.ab[f], *v[1:]) if f in s.ab else v) for f, v in q['g'].items()}
            v = s.m.pon(g, d, q['o'], b); ax = np.where(v @ u(b) < 0, v @ u(b), 0) + np.where(s.m.pesos[:, s.m.i['wrist'] + 0:].sum(1) > .5, .0, 0); h = (s.m.pesos[:, s.m.i['lowerarm01']] + s.m.pesos[:, s.m.i['lowerarm02']]); V.append((v * (e, 1, 1), np.where(h > .5, v @ u(b), np.maximum(v @ u(b), 0)), e))
        if q['c'] > 0:                                                       # palmas juntas: se tocan, no se atraviesan
            for i in (0, 1): v, _, e = V[i]; tope = np.percentile((v[:, 0] * e)[s.pulgar < .2], 99.7) * L; mu[i] = mu[i] * (1 - q['c']) + np.array([c[0] - e * tope, c[1] - .03 * L]) * q['c']
        R = int(min(500, max(1.55 * L, np.ptp([mu[0][0], mu[1][0]]) / 2 + 1.45 * L))); ce = (mu[0] + mu[1]) / 2 + (0, -.45 * L * q['c']); x0, y0 = [int(np.clip(t - R, 0, 1024 - 2 * R)) for t in ce]; T = 2 * R * SS; P = []
        for i in (0, 1):
            v, ax, e = V[i]; f = s.m.f if e > 0 else s.m.f[:, ::-1]; X2 = np.stack([v[:, 0], -v[:, 1]], 1) * L; a2 = eje[i]; p2 = np.array([-a2[1], a2[0]]); S2, Q2 = X2 @ a2, X2 @ p2; est = np.abs(ax + .26) < .06; S = (xx - mu[i][0]) * a2[0] + (yy - mu[i][1]) * a2[1]; Q = (xx - mu[i][0]) * p2[0] + (yy - mu[i][1]) * p2[1]; w = (pi > .5) & (np.abs(S + .26 * L) < .07 * L) & (np.abs(Q) < .3 * L)
            if w.sum() > .012 * L * L and q['c'] < .5:
                an = w.sum() / (.14 * L); am = np.ptp(Q2[est]); fa = float(np.clip(an / am, .75, 1.35)); de = float(np.clip(Q[w].mean() - (Q2[est].max() + Q2[est].min()) / 2, -.12 * L, .12 * L)); t = 1 - suave(ax, -.2, .12); X2 = X2 + (Q2 * (fa - 1) * t + de * t)[:, None] * p2
            v = np.stack([X2[:, 0] / L, -X2[:, 1] / L, v[:, 2]], 1); P.append((np.stack([(mu[i][0] - x0 + v[:, 0] * L) * SS, (mu[i][1] - y0 - v[:, 1] * L) * SS, (v[:, 2] * L - i * .2 * L * q['f']) * SS], 1), f, np.stack([ax, s.una], 1)))
        Z, I, B = M.traza(P, T); on = I >= 0; ax, un = B[..., 3], B[..., 4]; h = sombrea(Z, I, B, L * SS / 75); s2 = slice(y0, y0 + 2 * R), slice(x0, x0 + 2 * R); z = im[s2].astype(np.float32); pz = pi[s2] * zona[s2]
        # la mano antigua: piel de la zona que no es antebrazo
        X, Y = xx[s2], yy[s2]; ant = np.zeros_like(pz)
        for i in (0, 1): S = (X - mu[i][0]) * eje[i][0] + (Y - mu[i][1]) * eje[i][1]; Q = np.abs((X - mu[i][0]) * eje[i][1] - (Y - mu[i][1]) * eje[i][0]); ant = np.maximum(ant, (S < -.12 * L) * (Q < .3 * L))
        if q['c'] > .5:                                                          # palmas juntas: el antebrazo pintado se queda, desde el puño hasta el dorso de la muñeca nueva
            ant = ant * 0
            for i in (0, 1):
                e = (1, -1)[i]; le = (c[0] - X) * e; w = (pz > .5) & (Y > c[1] - .34 * L) & (le > .2 * L)
                if w.sum() < 40: continue
                l9 = np.percentile(le[w], 88); arr = Y[w & (np.abs(le - l9) < .05 * L)]; arr = np.percentile(arr, 3) if len(arr) else c[1] - .1 * L; t = np.clip((le - .19 * L) / max(l9 - .19 * L, 1), 0, 1.3); li = (c[1] - .17 * L) * (1 - t) + arr * t - .05 * L * np.sin(np.pi * np.clip(t, 0, 1)) * -1; ant = np.maximum(ant, suave(le, .13 * L, .17 * L) * suave(Y - li, -1.5, 1.5))
        vieja = ((pz * (1 - ant)) > .3).astype(np.uint8); nc, et, st, _ = cv2.connectedComponentsWithStats(vieja); vieja = np.isin(et, [j for j in range(1, nc) if st[j][4] > .012 * L * L]).astype(np.uint8); hu = np.zeros_like(vieja); nc, et = cv2.connectedComponents(cv2.dilate(vieja, np.ones((3, 3), np.uint8))); [cv2.fillConvexPoly(hu, cv2.convexHull(np.argwhere((et == j) & (vieja > 0))[:, ::-1].astype(np.int32)), 1) for j in range(1, nc)]; vieja = np.maximum(vieja, hu * (1 - ant.astype(np.uint8)) * (q['c'] < .5)); borra = cv2.dilate(vieja, cv2.getStructuringElement(2, (int((.13 if q['s'] > .1 else .2) * L) | 1,) * 2)) * (1 - (ant * (pz < .3)).astype(np.uint8)); base = z.copy()
        if borra.any(): r = s.lama(z, borra); m = cv2.GaussianBlur(borra.astype(np.float32), (0, 0), 1.2)[..., None]; base = r * m + z * (1 - m)
        if 'tumbado-vientre' in n and s.limpia is not None: base, borra = s.debajo(z, s2, borra, k, n)
        if 'sentado' in n:                                                       # con las manos ya borradas, el pantalón ancho cae sobre los pies cruzados (como en la vida real vistos de frente)
            im = im.copy(); im[s2] = np.clip(base, 0, 255).astype(np.uint8); im = s.tapa(im, k, pi); base = im[s2].astype(np.float32)
        if n in s.CINTURA and 'vientre' not in n:                                       # siempre vestidos: si se ve la cintura, la camiseta llega hasta el pantalón
            im = im.copy(); im[s2] = np.clip(base, 0, 255).astype(np.uint8); im = s.cintura(im, k, n); base = im[s2].astype(np.float32)
        # tono: la misma escala de sombra a luz que tiene su piel
        l = lab[s2]; w = (cv2.erode(vieja, np.ones((3, 3), np.uint8)) > 0) & (pz > .2); w = l[w] if w.sum() > 120 else None; f0 = lab[int(k[0][1]) - 14:int(k[0][1]) + 14, int(k[0][0]) - 12:int(k[0][0]) + 12].reshape(-1, 3); w = f0 if w is None else w; w = w[np.argsort(w[:, 0])]; pc = np.linspace(.04, .985, 14); C = np.array([np.median(w[max(0, int(p * len(w)) - max(4, len(w) // 40)):int(p * len(w)) + max(4, len(w) // 40)], 0) for p in pc]); C = cv2.GaussianBlur(C.astype(np.float32)[None], (5, 1), 0)[0]; C[:, 0] = C[:, 0].mean() + (C[:, 0] - C[:, 0].mean()) * 1.12
        hp = np.quantile(h[on & (ax > -.15)], pc); col = np.stack([np.interp(h, hp, C[:, j]) for j in range(3)], 2).astype(np.float32); dif = np.clip(h - hp[-1], 0, .3); col[..., 0] += dif * 40 + un * 5 + 0; col[..., 1:] *= (1 - .12 * un)[..., None]; col[..., 0] = np.maximum(col[..., 0] - np.clip(hp[0] - h, 0, .3) * 45, 1); me = on & (ax > -.1); col += (w.mean(0) - col[me].mean(0)) * np.array([.9, 1, 1], np.float32); col[..., 0] = np.clip(col[..., 0], 1, 98); rgb = cv2.cvtColor(col.astype(np.float32), cv2.COLOR_LAB2RGB) * 255
        al = on * suave(ax, -.42 + .1 * q['c'], -.16 + .1 * q['c']); red = lambda t: cv2.resize(t.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_AREA); a = red(al); c3 = red(rgb * al[..., None]) / np.maximum(a, 1e-4)[..., None]; du = red(on * (ax > -.05) * 1.); tela = 0 if q['c'] > .5 else suave(cv2.GaussianBlur(1 - cv2.dilate(np.maximum(pi[s2] * (pz > .3), vieja).astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), .8), .35, .75); a = a * (1 - tela * (1 - du))
        axr = red(np.where(on, ax, 0) * 1.) / np.maximum(red(on * 1.), 1e-3); lc = cv2.cvtColor(np.clip(c3 / 255, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)
        for i in (0, 1):                                                         # en la muñeca, el tono nuevo nace del que ya tenía el antebrazo
            m1 = (np.hypot(X - mu[i][0], Y - mu[i][1]) < .75 * L) & (np.hypot(X - mu[i][0], Y - mu[i][1]) < np.hypot(X - mu[1 - i][0], Y - mu[1 - i][1])); w1 = m1 & (red(on * 1.) > .9) & (axr < -.2) & (axr > -.42) & (pi[s2] > .6)
            if q['c'] < .5 and w1.sum() > .01 * L * L: dt = np.clip(np.median(lab[s2][w1], 0) - np.median(lc[w1], 0), (-16, -9, -9), (16, 9, 9)); lc = lc + (dt * (1 - suave(axr, -.3, .28))[..., None] * m1[..., None]).astype(np.float32)
        c3 = np.clip(cv2.cvtColor(lc.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255
        so = cv2.GaussianBlur(np.roll(a, int(.05 * L), 0), (0, 0), .07 * L) * q['s'] + cv2.GaussianBlur(a, (0, 0), .025 * L) * q['s'] * .6; so = np.clip(so, 0, .75) * suave(cv2.GaussianBlur((borra > 0).astype(np.float32), (0, 0), .2 * L), .02, .3); r = base * (1 - so[..., None]) * (1 - a[..., None]) + c3 * a[..., None]; out = im.astype(np.float32).copy(); out[s2] = r; out = np.clip(out, 0, 255).astype(np.uint8)
        return (out, dict(x0=x0, y0=y0, R=R, borra=borra, base=base)) if mira else out
    # ---- pies ----
    ZONA = np.array([(.12, .54), (.27, .37), (.42, .26), (.58, .26), (.73, .37), (.88, .54), (.86, .67), (.72, .71), (.28, .71), (.14, .67)])
    # las tres imágenes pintadas con la cintura al aire: contorno de lo que hay que cubrir, desde la cadera (píxeles de 1024)
    CINTURA = {'m1_awa_montana': None, 'm1_awa_tumbado': [(-63, -85), (-30, -90), (0, -92), (72, -93), (76, -64), (66, -62), (33, -56), (5, -53), (-25, -57), (-68, -63)], 'm1_awa_tumbado-vientre': [(-62, -106), (0, -108), (71, -108), (74, -58), (60, -44), (-60, -44), (-68, -60)]}
    limpia = None
    def debajo(s, z, s2, borra, k, n):
        """La ropa que hay bajo las manos, sacada de la imagen gemela: se encaja al píxel y se iguala el tono en el borde."""
        g = s.limpia.astype(np.float32); m = borra.copy()
        if n in s.CINTURA:
            w = np.zeros((1024, 1024), np.uint8); cv2.fillPoly(w, [np.int32(np.array(s.CINTURA[n]) + (k[11] + k[12]) / 2)], 1)
            for c, h in ((7, 9), (8, 10)): cv2.line(w, tuple(int(t) for t in k[c]), tuple(int(t) for t in k[h]), 0, 37)
            m = np.maximum(m, w[s2])
        gr = lambda t: cv2.GaussianBlur(cv2.cvtColor(np.clip(t, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), (0, 0), 1.5).astype(np.float32); lejos = (cv2.dilate(m, np.ones((25, 25), np.uint8)) == 0).astype(np.uint8); W = np.eye(2, 3, dtype=np.float32)
        try: _, W = cv2.findTransformECC(gr(z), gr(g[s2]), W, cv2.MOTION_EUCLIDEAN, (3, 60, 1e-5), lejos, 5)
        except cv2.error: pass
        if abs(W[:, 2]).max() > 25: W = np.eye(2, 3, dtype=np.float32)
        b = cv2.warpAffine(g[s2], W, z.shape[1::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE); an = (cv2.dilate(m, np.ones((15, 15), np.uint8)) - cv2.dilate(m, np.ones((3, 3), np.uint8))).astype(np.float32); an *= (np.abs(gr(z) - gr(b)) < 25); D = cv2.GaussianBlur(an[..., None] * (z - b), (0, 0), 14) / np.maximum(cv2.GaussianBlur(an, (0, 0), 14), 1e-3)[..., None]
        m2 = cv2.GaussianBlur(cv2.dilate(m, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.6)[..., None]; return np.clip(b + np.clip(D, -20, 20), 0, 255) * m2 + z * (1 - m2), m
    def cintura(s, im, k, n):
        """Siempre vestidos: la camiseta llega hasta el pantalón."""
        k = np.asarray(k, float)[:, :2]; ca = (k[11] + k[12]) / 2; w = np.zeros((1024, 1024), np.uint8); im = im.copy()
        if s.CINTURA[n]:
            cv2.fillPoly(w, [np.int32(np.array(s.CINTURA[n]) + ca)], 1)
            if 'vientre' in n:
                for c, m in ((7, 9), (8, 10)): cv2.line(w, tuple(int(t) for t in k[c]), tuple(int(t) for t in k[m]), 0, 33)
        else:
            _, pi, _ = s.piel(im, k); yy, xx = np.mgrid[:1024, :1024]; ho = (k[5] + k[6]) / 2; an = abs(k[5][0] - k[6][0]); al = ca[1] - ho[1]; w = ((pi > .3) & (np.abs(xx - (ho[0] + ca[0]) / 2) < .52 * an) & (yy > ho[1] + .42 * al) & (yy < ca[1] + .12 * al)).astype(np.uint8); w = cv2.morphologyEx(cv2.morphologyEx(w, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        z = im.astype(np.float32); q = z.copy(); c = np.nonzero(w.any(0))[0]; tapa = {x: np.nonzero(w[:, x])[0].min() for x in c}; xs = np.arange(c.min(), c.max() + 1); t = cv2.GaussianBlur(np.interp(xs, sorted(tapa), [tapa[x] for x in sorted(tapa)]).astype(np.float32)[None], (9, 1), 0)[0]
        if 'vientre' in n: t = np.minimum(t, np.interp(xs, *np.array([p for p in np.array(s.CINTURA[n])[:3] + ca]).T))
        for x, t0 in zip(xs, t):
            y = np.arange(int(t0) - 6, min(1023, np.nonzero(w[:, x])[0].max() + 6 if w[:, x].any() else int(t0))); src = np.clip(t0 - 7 - np.abs(y - t0 + 6) * .6, 0, 1022); a = src.astype(int); f = (src - a)[:, None]; q[y, x] = z[a, x] * (1 - f) + z[a + 1, x] * f
        m = w.copy()
        for x, t0 in zip(xs, t): m[int(t0) - 5:int(t0) + 2, x] = w[int(t0) + 3, x] if 'vientre' not in n else 1
        return np.clip(z + (cv2.GaussianBlur(q, (0, 0), .7) - z) * cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.1)[..., None], 0, 255).astype(np.uint8)
    def tapa(s, im, k, pi):
        r = 130; x, y = [int(np.clip(t, r, 1024 - r)) for t in (k[15] + k[16]) / 2]; s2 = slice(y - r, y + r), slice(x - r, x + r); m = np.zeros((2 * r, 2 * r), np.uint8); cv2.fillPoly(m, [(s.ZONA * 2 * r).astype(np.int32)], 1); g = np.zeros_like(m); cv2.ellipse(g, (r, int(r * .98)), (int(r * .86), int(r * .58)), 0, 0, 360, 1, -1)
        m = np.maximum(m, cv2.dilate((pi[s2] > .4).astype(np.uint8), np.ones((9, 9), np.uint8)) * g); z = im[s2].astype(np.float32); b = s.lama(z, m); w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)[..., None]; im = im.copy(); im[s2] = np.clip(b * w + z * (1 - w), 0, 255); return im
    PIES = {'montana': dict(d=(-.60, -.17, .78), o=(0, .97, .24), s=.6, t=(.68, .86)), 'tumbado': dict(d=(-.20, -.88, .42), o=(-.12, .42, .90), s=.4, t=(.78, .98))}
    def pies(s, im, k, n, L):
        """Pies descalzos que se ven enteros (de pie o tumbado): el derecho y su espejo, a la misma escala que las manos."""
        q = s.PIES[cual(n.split('_', 2)[2].split('-')[0])]; p = s.__dict__.setdefault('pie', None) or M.Pieza('pie', 2); s.pie = p; k = np.asarray(k, float)[:, :2] * 1024 / 480; lab, pi, cara = s.piel(im, k); yy, xx = np.mgrid[:1024, :1024].astype(np.float32); E = L / s.m.largo; F = 2.45 * E; out = im.astype(np.float32).copy()
        H = lambda b: p.h[p.i[b]]; o = H('foot'); v0 = p.M @ p.v - o; ro = u(H('lowerleg01') - o); tr = p.pesos[:, [p.i['lowerleg01'], p.i['lowerleg02']]].sum(1); una = np.zeros(len(v0)); N = M.normales(v0, p.f)
        for f in '12345': i = p.i['toe1-2' if f == '1' else f'toe{f}-3']; e = p.t[i] - p.h[i]; t = (v0 + o - p.h[i]) @ e / (e @ e); una = np.maximum(una, (p.pesos[:, i] > .75) * suave(t, .35, .5) * (1 - suave(t, .95, 1.1)) * suave(N[:, 1], .5, .8))
        Rm = marco2(q['d'], q['o']); hondo = -(v0 @ Rm.T)[tr < .3][:, 1].min(); fs = []                                    # tamaño: el del pie que ya estaba pintado, sin salirse de lo humano
        for i in (0, 1):
            a = k[16 - i]; w = (pi > .5) & (np.abs(xx - a[0]) < .45 * F) & (yy > a[1]) & (yy < a[1] + 1.1 * F); w = cv2.morphologyEx(w.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); nc, et, st, ce = cv2.connectedComponentsWithStats(w); j = [j for j in range(1, nc) if st[j][4] > .03 * F * F and abs(st[j][1] - a[1]) < .12 * F]; fs += [(st[j[0]][1] + st[j[0]][3] - a[1]) / hondo / E] if j else []
        E *= float(np.clip(np.mean(fs), *q['t'])) if fs else np.mean(q['t']); F = 2.45 * E
        for i in (0, 1):
            e = (1, -1)[i]; a, kn = k[16 - i].copy(), k[14 - i]; eje = u(a - kn); pe = np.array([-eje[1], eje[0]]); S = (xx - a[0]) * eje[0] + (yy - a[1]) * eje[1]; Q = (xx - a[0]) * pe[0] + (yy - a[1]) * pe[1]; w = pi * (np.abs(S + .1 * F) < .1 * F) * (np.abs(Q) < .3 * F)
            if w.sum() > 25: a = a + pe * float(np.clip((w * Q).sum() / w.sum(), -.15 * F, .15 * F))
            zona = (np.hypot(xx - a[0], (yy - a[1] - .4 * F * eje[1]) ) < .85 * F) & (S > -.25 * F); R = int(1.25 * F); x0, y0 = [int(np.clip(t - R, 0, 1024 - 2 * R)) for t in a + (0, .25 * F)]; s2 = slice(y0, y0 + 2 * R), slice(x0, x0 + 2 * R); T = 2 * R * SS; X, Y = xx[s2], yy[s2]
            b = np.array([-eje[0] * e, eje[1], .05]); Rl = M.lleva(Rm @ ro, b) @ Rm; v = (v0 @ Rm.T) * (1 - tr[:, None]) + (v0 @ Rl.T) * tr[:, None]; v = v * E * (e, 1, 1); alto = v0 @ ro * E
            pz = pi[s2] * zona[s2]; S2 = (X - a[0]) * eje[0] + (Y - a[1]) * eje[1]; vieja = ((pz > .3) & (S2 > -.02 * F)).astype(np.uint8); nc, et, st, _ = cv2.connectedComponentsWithStats(vieja); vieja = np.isin(et, [j for j in range(1, nc) if st[j][4] > .02 * F * F]).astype(np.uint8)
            if vieja.sum() < 60: continue
            Q2 = (X - a[0]) * pe[0] + (Y - a[1]) * pe[1]; dob = -9 * F                                              # dónde acaba el pantalón
            for t in np.arange(.12, -.5, -.02) * F:
                w = (np.abs(S2 - t) < .015 * F) & (np.abs(Q2) < .1 * F)
                if w.any() and pi[s2][w].mean() < .5: dob = t; break
            lo = max(dob + 1, -.22 * F); me = lo + .06 * F                                             # la piel del tobillo se funde con la nueva justo debajo del dobladillo
            bajo = np.percentile(Y[vieja > 0], 99.5); dy = float(np.clip(bajo - (a[1] - v[:, 1].min()), -.16 * F, .16 * F)); px = np.stack([a[0] - x0 + v[:, 0], a[1] + dy - y0 - v[:, 1]], 1); rel = px - (a - (x0, y0)); s1, q1 = rel @ eje, rel @ pe; est = np.abs(s1 - me) < .04 * F; w = (pi[s2] > .5) & (np.abs(S2 - me) < .04 * F) & (np.abs((X - a[0]) * pe[0] + (Y - a[1]) * pe[1]) < .3 * F)
            if w.sum() > 20 and est.any(): an = w.sum() / (.08 * F); fa = float(np.clip(an / np.ptp(q1[est]), .75, 1.4)); t = 1 - suave(s1, me + .02 * F, me + .24 * F); px = px + (q1 * (fa - 1) * t)[:, None] * pe
            Z, I, B = M.traza([(np.stack([px[:, 0] * SS, px[:, 1] * SS, v[:, 2] * SS], 1), p.f if e > 0 else p.f[:, ::-1], np.stack([s1 / F, una], 1))], T); on = I >= 0; h = sombrea(Z, I, B, L * SS / 75); z = out[s2]
            cerca = cv2.dilate(cv2.resize(on.astype(np.uint8), (2 * R, 2 * R), interpolation=cv2.INTER_AREA), cv2.getStructuringElement(2, (int((.3 if q['s'] > .5 else .6) * F) | 1,) * 2)); borra = (cv2.dilate(vieja * cerca, cv2.getStructuringElement(2, (int(.07 * F) | 1,) * 2)) * (S2 > lo + .1 * F)).astype(np.uint8); borra = np.maximum(borra, (cv2.dilate(cv2.resize(on.astype(np.uint8), (2 * R, 2 * R), interpolation=cv2.INTER_AREA), cv2.getStructuringElement(2, (int(.16 * F) | 1,) * 2)) * (S2 > .06 * F)).astype(np.uint8)); r = s.lama(z, borra); m = cv2.GaussianBlur(borra.astype(np.float32), (0, 0), 1.2)[..., None]; base = r * m + z * (1 - m)
            a1, c3 = s.tinta(h, on, B[..., 3], B[..., 4], lab[s2], (vieja * cerca > 0) & (pz > .35), -.05, on, R, .3); a1 = a1 * suave(S2, lo, lo + .13 * F); so = cv2.GaussianBlur(np.roll(a1, int(.04 * F), 0), (0, 0), .035 * F) * q['s'] + cv2.GaussianBlur(a1, (0, 0), .012 * F) * q['s'] * .6; so = np.clip(so, 0, .8) * suave(S2, -.02 * F, .12 * F); out[s2] = base * (1 - so[..., None]) * (1 - a1[..., None]) + c3 * a1[..., None]
        return np.clip(out, 0, 255).astype(np.uint8)
    @staticmethod
    def tinta(h, on, ax, un, l, w, corte, al, R, abre=1.):
        """Sombra → color, con la escala y el tono medio de la piel que había en ese mismo sitio."""
        w = l[w]; w = w[np.argsort(w[:, 0])]; pc = np.linspace(.04, .985, 14); d = max(4, len(w) // 40); C = np.array([np.median(w[max(0, int(p * len(w)) - d):int(p * len(w)) + d], 0) for p in pc]); C = cv2.GaussianBlur(C.astype(np.float32)[None], (5, 1), 0)[0]; C[:, 0] = C[:, 0].mean() + (C[:, 0] - C[:, 0].mean()) * 1.1; me = on & (ax > corte); an = np.ptp(C[:, 0]) / max(C[:, 0].mean(), 1); C = C.mean(0) + (C - C.mean(0)) * min(1, (.75 if abre < 1 else 9) / max(an, 1e-3))
        hp = np.quantile(h[me], pc); col = np.stack([np.interp(h, hp, C[:, j]) for j in range(3)], 2).astype(np.float32); col[..., 0] += np.clip(h - hp[-1], 0, .3) * 40 * abre + un * 5 - np.clip(hp[0] - h, 0, .3) * 45; col[..., 1:] *= (1 - .12 * un)[..., None]; col += (w.mean(0) - col[me].mean(0)) * np.array([.9, 1, 1], np.float32); col[..., 0] = np.clip(col[..., 0], 1, 98); rgb = cv2.cvtColor(col.astype(np.float32), cv2.COLOR_LAB2RGB) * 255
        red = lambda t: cv2.resize(t.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_AREA); a = red(al); return a, red(rgb * al[..., None]) / np.maximum(a, 1e-4)[..., None]
def marco2(d, o):                                                              # el pie mira hacia z y su empeine hacia y
    d = u(d); o = u(np.asarray(o, float) - d * (np.asarray(o, float) @ d)); return np.stack([np.cross(o, d), o, d], 1)
def sombrea(Z, I, B, e=5., luz=(-.35, .55, .75)):
    N = B[..., :3]; N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6); d = np.clip((N @ u(luz) + .35) / 1.35, 0, 1); ci = np.clip(N[..., 1] * .5 + .5, 0, 1); borde = (1 - np.clip(N[..., 2], 0, 1)) ** 3; z = np.where(I >= 0, Z, Z[I >= 0].min() - 8 * e).astype(np.float32); ao = np.zeros_like(d)
    for r in (.8 * e, 2 * e, 4.5 * e): ao += np.clip((cv2.GaussianBlur(z, (0, 0), r) - z) / (r * 1.6), 0, 1)
    h = np.maximum(N @ u(u(luz) + np.array([0, 0, 1])), 0) ** 28; return np.clip(.18 + .62 * d + .16 * ci + .04 * borde + .10 * h - .30 * ao, 0, 1.1)
def talla(F):
    """Largo de la mano de cada profesor, igual en todas sus imágenes: la proporción humana con su tronco."""
    G = {}
    for f in F:
        n = os.path.basename(f)[:-5]
        if '__' in n or 'arriba' in n: continue
        k = np.array(json.load(open(f[:-5] + '.json'))['k'])[:, :2] * 1024 / 480; G.setdefault('_'.join(n.split('_')[:2]) + ('t' if 'tumbado' in n else 'm' if 'montana' in n else ''), []).append(np.linalg.norm((k[5] + k[6] - k[11] - k[12]) / 2) * .40)
    return {g: float(np.median(v)) for g, v in G.items()}
if __name__ == '__main__':
    from PIL import Image; import time
    en, sal, que = sys.argv[1], sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else None; os.makedirs(sal, exist_ok=True); T = sorted(glob.glob(f'{en}/*.webp')); t = talla(T); s = Colocador(os.environ['LAMA'])
    for f in T:
        n = os.path.basename(f)[:-5]; g = '_'.join(n.split('_')[:2])
        if que and n not in que and g not in que: continue
        t0 = time.time(); L = t.get(g + ('t' if 'tumbado' in n else 'm' if 'montana' in n and '__' not in n else ''), t[g]); k = json.load(open(f[:-5] + '.json'))['k']; s.limpia = None
        if n.endswith('tumbado-vientre') and os.path.exists(f[:-13] + '.webp'):
            s.limpia = np.array(Image.open(f[:-13] + '.webp').convert('RGB')); m = n[:-8]
            if m in s.CINTURA: s.limpia = s.cintura(s.limpia, np.asarray(json.load(open(f[:-13] + '.json'))['k'], float)[:, :2] * 1024 / 480, m)
        im = s(np.array(Image.open(f).convert('RGB')), k, n, L); im = s.pies(im, k, n, L) if '__' not in n and cual(n.split('_', 2)[2].split('-')[0]) in s.PIES else im; Image.fromarray(im).save(f'{sal}/{n}.webp', quality=94); print(n, round(L), round(time.time() - t0, 1), flush=True)
