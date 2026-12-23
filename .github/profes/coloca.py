# Pone manos humanas de verdad (mano3d.py) en las imágenes de los profesores: borra la que inventó el pintor, continúa la ropa o el fondo por debajo
# y coloca la nueva en la muñeca, con el gesto medido en vídeos reales y el tono y la luz de la piel de esa misma persona.
# Uso: python coloca.py <entrada> <salida> [imagen|grupo,…]   (LAMA=<lama.onnx>)
import re, sys, os, json, glob, numpy as np, cv2, mano3d as M, brazos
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
    if brazos.cual(n):                                                              # al subir las manos: el brazo articulado dice hacia dónde van el antebrazo y los dedos
        a, d, o, _ = brazos.mano(n); p, t = brazos.cual(n); j = p == 'rezo' and t >= 75
        if p == 'arriba': return dict(d=d, o=np.array(o, float), rel=0., c=0., s=0., f=0., g=dict(GESTO['abierta']), a=a)
        return dict(d=d, o=o, rel=0., c=float(j), s=.35 if j else .5, f=0. if j else 1., g=dict(GESTO['juntas' if j else 'cruzada']), a=a)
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
        T = [mira(q, 5) for q in T if min(np.linalg.norm(q - k[9]), np.linalg.norm(q - k[10])) > an * .45] + [mira(k[a] * (1 - t) + k[b] * t, 3) for a, b in ((5, 7), (6, 8)) for t in (.3, .5)]; T += [z for z in (mira(k[a] * (1 - t) + k[b] * t, 3) for a, b in ((7, 9), (8, 10)) for t in (.3, .5)) if min(np.linalg.norm(z - q) for q in T) < np.linalg.norm(z - f)]; T = [z for z in T if .09 < np.linalg.norm(z - f) < .5]; F = [f]
        for a, b in ((7, 9), (8, 10)):                                       # la propia mano, por si le da otra luz que a la cara
            e = u(k[b] - k[a]); B = [mira(k[b] + e * an * t + np.array([-e[1], e[0]]) * an * h, 2) for t in (.12, .2, .28) for h in (-.05, 0, .05)]; B = [z for z in B if np.linalg.norm(z - f) < .26 and all(np.linalg.norm(z - q) > 1. * np.linalg.norm(z - f) or np.linalg.norm(z - q) > .15 for q in T)]
            if len(B) > 3 and T: F.append(np.median(B, 0))
        d = np.min([np.linalg.norm(C - g, axis=2) for g in F], 0); p = 1 - suave(d, .14, .34)
        for z in T: dz = min(np.linalg.norm(z - g) for g in F); p = p * (suave(np.linalg.norm(C - z, axis=2) - d, -.25 * dz, .1 * dz) if dz > .07 else 1)   # la ropa y el fondo, si su color está cerca del de la piel
        casi = bool(T) and min(np.linalg.norm(z - f) for z in T) < .24
        if casi or np.linalg.norm(k[9] - k[10]) > 1.3 * an:                      # ropa de color casi piel: cada mano se recorta aprendiendo su color y el de lo que la rodea
            yy, xx = np.mgrid[:1024, :1024]; ima = cv2.cvtColor(im, cv2.COLOR_RGB2BGR)
            for a, b in ((7, 9), (8, 10)):
                e = u(k[b] - k[a]); h = an * .5; r = int(1.5 * h); x0, y0 = [int(np.clip(t, 0, 1024 - 2 * r)) for t in k[b] + e * .45 * h - r]; w = slice(y0, y0 + 2 * r), slice(x0, x0 + 2 * r); S = (xx[w] - k[b][0]) * e[0] + (yy[w] - k[b][1]) * e[1]; Q = np.abs((xx[w] - k[b][0]) * e[1] - (yy[w] - k[b][1]) * e[0]); D = np.hypot(S - .45 * h, Q)
                m = np.full(D.shape, cv2.GC_PR_BGD, np.uint8); m[D > 1.05 * h] = cv2.GC_BGD; m[(p[w] > .5) & (D < .95 * h)] = cv2.GC_PR_FGD; m[(S > .1 * h) & (S < .5 * h) & (Q < .16 * h)] = cv2.GC_PR_FGD; m[(S > .2 * h) & (S < .42 * h) & (Q < .05 * h)] = cv2.GC_FGD; m[(S < -.35 * h) & (p[w] < .5)] = cv2.GC_BGD
                if np.hypot(*(k[b] + e * .5 * h - k[0])) < 1.5 * h: continue
                o = min(np.linalg.norm(k[b] - k[c]) for c in (9, 10) if c != b)
                try: cv2.grabCut(cv2.resize(ima[w], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), mm := cv2.resize(m, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
                except cv2.error: continue
                g = cv2.resize(((mm == 1) | (mm == 3)).astype(np.float32), D.shape[::-1], interpolation=cv2.INTER_AREA); nc, et = cv2.connectedComponents((g > .5).astype(np.uint8)); v = np.bincount(et[(S > 0) & (S < .5 * h) & (Q < .2 * h)], minlength=nc); v[0] = 0; g = g * cv2.dilate((et == v.argmax()).astype(np.uint8), np.ones((3, 3), np.uint8)); ar = (g > .5).sum() / h / h
                if not casi: g = g * (S > -.08 * h)
                if .12 < ar < 1.1: z = p[w]; p[w] = np.where(D < 1.05 * h, np.maximum(g, z * (S < -.05 * h) if o > h else np.maximum(g, z)), z)
        return L, cv2.GaussianBlur(p.astype(np.float32), (0, 0), 1.), c
    def __call__(s, im, k, n, L, mira=False):
        k = np.asarray(k, float)[:, :2] * 1024 / 480; q = postura(n); lab, pi, cara = s.piel(im, k); mu = [k[10].copy(), k[9].copy()]; co = [k[8], k[7]]; yy, xx = np.mgrid[:1024, :1024].astype(np.float32); mano = np.zeros((1024, 1024), np.float32); zona = mano.copy(); eje = []
        if 'arriba' in n and '_50' in n and min(np.hypot(*(mu[i] + u(mu[i] - co[i]) * .5 * L - k[0])) for i in (0, 1)) < 1.1 * L: return s.cruza(s.tapa(im, k, pi), k, n, L)      # al pasar por la cabeza, las manos quedan detrás de la nuca: no se ven
        D = [s.brazo(im, pi, mu[i], u(mu[i] - co[i]), L) if q['c'] < .5 else None for i in (0, 1)]
        for i in (0, 1):
            if D[i]: im = s.misma_piel(im, cara, D[i], u(mu[i] - co[i]), .85, 1.2)
        lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
        for i in (0, 1):                                                     # la muñeca, centrada en la piel que se ve
            a = u(mu[i] - co[i]); p = np.array([-a[1], a[0]]); S = (xx - mu[i][0]) * a[0] + (yy - mu[i][1]) * a[1]; Q = (xx - mu[i][0]) * p[0] + (yy - mu[i][1]) * p[1]; w = pi * (np.abs(S - .05 * L) < .13 * L) * (np.abs(Q) < .34 * L)
            if D[i]: mu[i] = mu[i] + p * D[i]['c']
            elif w.sum() > 25 and q['c'] < .5: mu[i] = mu[i] + p * float(np.clip((w * Q).sum() / w.sum(), -.2 * L, .2 * L))
            eje.append(a); cen = mu[i] + a * .5 * L; zona = np.maximum(zona, (np.hypot(xx - cen[0], yy - cen[1]) < .85 * L) * 1.)
        c = (mu[0] + mu[1]) / 2
        if q['c'] > .3:
            w = pi * (np.abs(xx - c[0]) < .3 * L) * (yy < c[1]) * (yy > c[1] - .7 * L); c = np.array([(w * xx).sum() / max(w.sum(), 1), c[1]]) if w.sum() > 80 else c; zc = (np.abs(xx - c[0]) < (.17 + .52 * np.clip((yy - c[1]) / L + 1.4, 0, 1.4) / 1.4) * L + (yy > c[1] - .3 * L) * .4 * L) & (yy < c[1] + (.36 + .5 * (np.abs(xx - c[0]) < .45 * L) * (q['c'] > .5)) * L) & (yy > c[1] - 1.42 * L); zona = zona * (1 - (q['c'] > .5)) if q['c'] > .5 else zona; zona = np.maximum(zona, zc * 1.); zona = zona * (1 - (yy < k[0][1] + .50 * ((k[5][1] + k[6][1]) / 2 - k[0][1])))      # de la barbilla para arriba no se toca nada
            if q['c'] > .5:                                              # el antebrazo sale del centro del puño de la manga
                for i in (0, 1):
                    e = (1, -1)[i]; w = pi * zona * (yy > c[1] - .3 * L) * ((c[0] - xx) * e > .2 * L); w = w * (w > .5)
                    if w.sum() > 40: le = (c[0] - xx) * e; m2 = w * (le > np.percentile(le[w > .5], 75)); pu = np.array([(m2 * xx).sum(), (m2 * yy).sum()]) / m2.sum(); mu[i] = np.array([c[0] - e * .13 * L, c[1]]); co[i] = mu[i] + u(pu - mu[i]) * L; eje[i] = u(mu[i] - co[i])
        V = []
        for i in (0, 1):
            e = (1, -1)[i]; b2 = u(mu[i] - co[i]) * (e, -1); b = np.array([*b2, .25 + .2 * q['c']]) if 'a' not in q else np.array([*b2 * np.hypot(*q['a'][:2]), q['a'][2]]); d = q['d'] * (1 - q['rel']) + np.array([*b2, q['d'][2]]) * q['rel']; g = {f: ((v[0] * s.ab[f], *v[1:]) if f in s.ab else v) for f, v in q['g'].items()}
            v = s.m.pon(g, d, q['o'], b); ax = np.where(v @ u(b) < 0, v @ u(b), 0) + np.where(s.m.pesos[:, s.m.i['wrist'] + 0:].sum(1) > .5, .0, 0); h = (s.m.pesos[:, s.m.i['lowerarm01']] + s.m.pesos[:, s.m.i['lowerarm02']]); V.append((v * (e, 1, 1), np.where(h > .5, v @ u(b), np.maximum(v @ u(b), 0)), e))
        if q['c'] > 0:                                                       # palmas juntas: se tocan, no se atraviesan
            for i in (0, 1): v, _, e = V[i]; tope = np.percentile((v[:, 0] * e)[s.pulgar < .2], 99.7) * L; mu[i] = mu[i] * (1 - q['c']) + np.array([c[0] - e * tope, c[1] - .03 * L]) * q['c']
        Lm = L; ju = [(D[i]['s'] / L if D[i] else None) for i in (0, 1)]; an_ = [None, None]
        for i in (0, 1):
            if D[i]: v, ax, e = V[i]; p2 = np.array([-eje[i][1], eje[i][0]]); Q2 = np.stack([v[:, 0], -v[:, 1]], 1) @ p2; est = np.abs(ax - ju[i]) < .05; an_[i] = (Q2[est].min(), Q2[est].max(), D[i]['w'] / L / np.ptp(Q2[est]))
        if all(an_): Lm = L * float(np.clip(np.mean([a[2] for a in an_]) ** .5, 1, 1.12))                      # la mano acompaña al grosor de su brazo
        R = int(min(500, max(1.55 * L, np.ptp([mu[0][0], mu[1][0]]) / 2 + 1.45 * L))); ce = (mu[0] + mu[1]) / 2 + (0, -.45 * L * q['c']); x0, y0 = [int(np.clip(t - R, 0, 1024 - 2 * R)) for t in ce]; T = 2 * R * SS; P = []
        for i in (0, 1):
            v, ax, e = V[i]; f = s.m.f if e > 0 else s.m.f[:, ::-1]; X2 = np.stack([v[:, 0], -v[:, 1]], 1) * Lm; a2 = eje[i]; p2 = np.array([-a2[1], a2[0]]); S2, Q2 = X2 @ a2, X2 @ p2; est = np.abs(ax + .26) < .06; S = (xx - mu[i][0]) * a2[0] + (yy - mu[i][1]) * a2[1]; Q = (xx - mu[i][0]) * p2[0] + (yy - mu[i][1]) * p2[1]; w = (pi > .5) & (np.abs(S + .26 * L) < .07 * L) & (np.abs(Q) < .3 * L)
            if D[i]:                                                             # la muñeca nueva mide lo mismo que el brazo pintado y sale de su centro
                lo, hi, fa = an_[i]; fa = float(np.clip(fa * L / Lm, .85, 1.2 if D[i]['manga'] else 1.6)); cm = (lo + hi) / 2 * Lm; t = 1 - suave(ax, ju[i] + .02, ju[i] + .42); X2 = X2 + ((Q2 - cm) * (fa - 1) * t - cm * t)[:, None] * p2; dj = ax * Lm / L - ju[i]; fi = (dj > 0) * 1.
            else: dj = (ax - .1 * q['c'] + .42) * .5 - .10; fi = (ax > -.05) * 1.
            if not D[i] and w.sum() > .012 * L * L and q['c'] < .5:
                an = w.sum() / (.14 * L); am = np.ptp(Q2[est]); fa = float(np.clip(an / am, .75, 1.35)); de = float(np.clip(Q[w].mean() - (Q2[est].max() + Q2[est].min()) / 2, -.12 * L, .12 * L)); t = 1 - suave(ax, -.2, .12); X2 = X2 + (Q2 * (fa - 1) * t + de * t)[:, None] * p2
            v = np.stack([X2[:, 0] / L, -X2[:, 1] / L, v[:, 2]], 1); P.append((np.stack([(mu[i][0] - x0 + v[:, 0] * L) * SS, (mu[i][1] - y0 - v[:, 1] * L) * SS, (v[:, 2] * L - i * .2 * L * q['f']) * SS], 1), f, np.stack([ax, s.una, dj, fi], 1)))
        Z, I, B = M.traza(P, T); on = I >= 0; ax, un, dj, fi = (B[..., c_] for c_ in (3, 4, 5, 6)); h = sombrea(Z, I, B, L * SS / 75); s2 = slice(y0, y0 + 2 * R), slice(x0, x0 + 2 * R); z = im[s2].astype(np.float32); pz = pi[s2] * zona[s2]
        # la mano antigua: piel de la zona que no es antebrazo
        X, Y = xx[s2], yy[s2]; ant = np.zeros_like(pz)
        for i in (0, 1): S = (X - mu[i][0]) * eje[i][0] + (Y - mu[i][1]) * eje[i][1]; Q = np.abs((X - mu[i][0]) * eje[i][1] - (Y - mu[i][1]) * eje[i][0]); ant = np.maximum(ant, (S < (D[i]['s'] if D[i] else -.12 * L)) * (Q < (max(.3 * L, D[i]['w'] / 2 + .07 * L) if D[i] else .3 * L)))
        queda = np.zeros_like(pz)
        for i in (0, 1):
            if D[i]:
                d = D[i]; pe = np.array([-eje[i][1], eje[i][0]]); S = (X - d['m'][0]) * eje[i][0] + (Y - d['m'][1]) * eje[i][1]; Q = (X - d['m'][0]) * pe[0] + (Y - d['m'][1]) * pe[1]; g = cv2.remap(d['G'].astype(np.float32), ((Q + .62 * L) * d['E']).astype(np.float32), ((S + .95 * L) * d['E']).astype(np.float32), cv2.INTER_LINEAR); an = np.where(S > -.3 * L, d['w'] / 2 + (.015 if n in s.CINTURA else .06) * L, d['w'] / 2 + .015 * L if n in s.CINTURA else .6 * L); queda = np.maximum(queda, cv2.GaussianBlur(cv2.dilate((g > .5).astype(np.float32), np.ones((3, 3))), (0, 0), .8) * (np.abs(Q - d['c']) < an) * suave(d['s'] + .02 * L - S, 0, .05 * L))
        if q['c'] > .5:                                                          # palmas juntas: el antebrazo pintado se queda, desde el puño hasta el dorso de la muñeca nueva
            ant = ant * 0
            for i in (0, 1):
                e = (1, -1)[i]; le = (c[0] - X) * e; w = (pz > .5) & (Y > c[1] - .34 * L) & (le > .2 * L)
                if w.sum() < 40: continue
                l9 = np.percentile(le[w], 88); arr = Y[w & (np.abs(le - l9) < .05 * L)]; aba = np.percentile(arr, 97) if len(arr) else c[1] + .12 * L; arr = np.percentile(arr, 3) if len(arr) else c[1] - .1 * L; t = np.clip((le - .19 * L) / max(l9 - .19 * L, 1), 0, 1.3); li = (c[1] - .17 * L) * (1 - t) + arr * t - .05 * L * np.sin(np.pi * np.clip(t, 0, 1)) * -1; ant = np.maximum(ant, suave(le, .13 * L, .17 * L) * suave(Y - li, -1.5, 1.5) * suave((c[1] + .1 * L) * (1 - t) + aba * t + .02 * L - Y, -1.5, 1.5))
        vieja = ((pz * (1 - ant)) > .3).astype(np.uint8); nc, et, st, _ = cv2.connectedComponentsWithStats(vieja); vieja = np.isin(et, [j for j in range(1, nc) if st[j][4] > .012 * L * L]).astype(np.uint8); hu = np.zeros_like(vieja); nc, et = cv2.connectedComponents(cv2.dilate(vieja, np.ones((3, 3), np.uint8))); [cv2.fillConvexPoly(hu, cv2.convexHull(np.argwhere((et == j) & (vieja > 0))[:, ::-1].astype(np.int32)), 1) for j in range(1, nc)]; vieja = np.maximum(vieja, hu * (1 - ant.astype(np.uint8)) * (q['c'] < .5)); borra = cv2.dilate(vieja, cv2.getStructuringElement(2, (int((.24 if 'arriba' in n else .13 if q['s'] > .1 else .2) * L) | 1,) * 2)) * (1 - (ant * (pz < .3)).astype(np.uint8)); base = z.copy()
        if borra.any(): r = s.lama(z, borra); m = cv2.GaussianBlur(borra.astype(np.float32), (0, 0), 1.2)[..., None]; base = r * m + z * (1 - m)
        if 'tumbado-vientre' in n and s.limpia is not None: base, borra = s.debajo(z, s2, borra, k, n)
        if getattr(s, 'gem', None) and 'sentado' in n and (q['c'] < .95 or n.endswith('_75')) and not re.search(r'arriba(_50|_75|$)', n):
            tronco = '__' in n and re.search('arriba|pecho|rezo', n)
            brazo = np.zeros_like(pz)
            for i in (0, 1): S = (X - mu[i][0]) * eje[i][0] + (Y - mu[i][1]) * eje[i][1]; Q = np.abs((X - mu[i][0]) * eje[i][1] - (Y - mu[i][1]) * eje[i][0]); brazo = np.maximum(brazo, (S < -.05 * L) * (Q < .42 * L))
            disco = np.zeros_like(pz)
            for i in (0, 1): cen = mu[i] + eje[i] * .5 * L; disco = np.maximum(disco, np.hypot(X - cen[0], Y - cen[1]) < (.8 if '__' not in n or not re.search('arriba|pecho|rezo', n) else 1.15) * L)
            m = borra * (1 - (ant > .5)).astype(np.uint8) if q['c'] > .95 else borra * (1 - (ant > .5) * (pz < .3)).astype(np.uint8) if tronco else np.maximum(borra * (1 - (ant > .5) * (pz < .3)), (disco * (1 - brazo)) > .5).astype(np.uint8); mejor = None
            for nt, (gi, gk) in s.gem.items():                                   # ni las manos ni los antebrazos de la gemela pueden caer donde se copia
                if nt == n: continue
                su = np.zeros_like(pz)
                for w, c0 in ((9, 7), (10, 8)): a = u(gk[w] - gk[c0]); S = (X - gk[w][0]) * a[0] + (Y - gk[w][1]) * a[1]; Q = np.abs((X - gk[w][0]) * a[1] - (Y - gk[w][1]) * a[0]); su = np.maximum(su, ((S < 0) & (S > -np.linalg.norm(gk[w] - gk[c0])) & (Q < .3 * L)) | (np.hypot(X - gk[w][0] - a[0] * .5 * L, Y - gk[w][1] - a[1] * .5 * L) < .6 * L))
                if (su * m).sum() > .004 * L * L: continue
                if tronco and q['c'] < .95:
                    s.debajo(z, s2, m, k, n, gi); lz = lab[s2][..., 1:]; lb = cv2.cvtColor((np.clip(s.ult, 0, 255) / 255).astype(np.float32), cv2.COLOR_RGB2LAB)[..., 1:]; dz = np.linalg.norm(lz - lb, axis=2); re_ = ((dz > 9) & (np.linalg.norm(lz - cara[1:], axis=2) < dz) & (disco > 0) & (brazo < .5)).astype(np.uint8); re_ = cv2.dilate(cv2.morphologyEx(re_, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((9, 9), np.uint8)) * (brazo < .5); m1 = np.maximum(m, re_.astype(np.uint8))
                else: m1 = m
                o = s.debajo(z, s2, m1, k, n, gi); ani = (cv2.dilate(m1, np.ones((21, 21), np.uint8)) - cv2.dilate(m1, np.ones((5, 5), np.uint8))) > 0; e = float(np.abs(s.ult[ani] - z[ani]).mean())
                if mejor is None or e < mejor[0]: mejor = (e, nt, o)
            s.dice = f'nada {mejor and mejor[0]}'
            if mejor and mejor[0] < 26: base, borra = mejor[2]; s.dice = f'{mejor[1]} {mejor[0]:.1f}'
        base = base * (1 - queda[..., None]) + z * queda[..., None]
        if 'sentado' in n:                                                       # con las manos ya borradas, el pantalón ancho cae sobre los pies cruzados (como en la vida real vistos de frente)
            im = im.copy(); im[s2] = np.clip(base, 0, 255).astype(np.uint8); im = s.cruza(s.tapa(im, k, pi), k, n, L); base = im[s2].astype(np.float32)
        if n in s.CINTURA and 'vientre' not in n:                                       # siempre vestidos: si se ve la cintura, la camiseta llega hasta el pantalón
            im = im.copy(); im[s2] = np.clip(base, 0, 255).astype(np.uint8); im = s.cintura(im, k, n); base = im[s2].astype(np.float32)
        # tono: la misma escala de sombra a luz que tiene su piel
        l = lab[s2]; w = (cv2.erode(vieja, np.ones((3, 3), np.uint8)) > 0) & (pz > .2); w = l[w] if w.sum() > 120 else None; hacia = lambda t: viva(t, cara); f0 = lab[int(k[0][1]) - 14:int(k[0][1]) + 14, int(k[0][0]) - 12:int(k[0][0]) + 12].reshape(-1, 3); w = f0 if w is None else w; w = w[np.argsort(w[:, 0])]; w = w[len(w) // 8:]; pc = np.linspace(.04, .985, 14); C = np.array([np.median(w[max(0, int(p * len(w)) - max(4, len(w) // 40)):int(p * len(w)) + max(4, len(w) // 40)], 0) for p in pc]); C = cv2.GaussianBlur(C.astype(np.float32)[None], (5, 1), 0)[0]; C = curva(hacia(w.mean(0)), pc)
        hp = np.quantile(h[on & (ax > -.15)], pc); col = np.stack([np.interp(h, hp, C[:, j]) for j in range(3)], 2).astype(np.float32); dif = np.clip(h - hp[-1], 0, .3); col[..., 0] += dif * 14 + un * 4; col[..., 1:] *= (1 - .12 * un)[..., None]; col[..., 0] = np.maximum(col[..., 0] - np.clip(hp[0] - h, 0, .3) * 26, 1); me = on & (ax > -.1); col += (hacia(w.mean(0)) - col[me].mean(0)) * np.array([.9, 1, 1], np.float32)
        if np.linalg.norm(mu[0] - mu[1]) > 1.7 * L:                              # manos separadas: cada una con la luz que le daba a la suya
            Xg = (np.arange(T) + .5) / SS + x0; m0 = np.abs(Xg - mu[0][0]) < np.abs(Xg - mu[1][0]); vv = (cv2.erode(vieja, np.ones((3, 3), np.uint8)) > 0) & (pz > .2)
            for i in (0, 1):
                a1 = vv & (((np.abs(X - mu[0][0]) < np.abs(X - mu[1][0])) if i == 0 else (np.abs(X - mu[0][0]) >= np.abs(X - mu[1][0])))); b1 = me & (m0 if i == 0 else ~m0)[None]
                if a1.sum() > 150 and b1.any(): t = l[a1]; t = t[t[:, 0] > np.percentile(t[:, 0], 12)]; col += (np.clip(hacia(t.mean(0)) - col[b1].mean(0), -14, 14) * np.array([.9, 1, 1])).astype(np.float32) * (m0 if i == 0 else ~m0)[None, :, None]
        col[..., 0] = np.clip(col[..., 0], 1, 98); rgb = cv2.cvtColor(col.astype(np.float32), cv2.COLOR_LAB2RGB) * 255
        al = on * suave(dj, -.10, -.02); red = lambda t: cv2.resize(t.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_AREA); a = red(al); c3 = red(rgb * al[..., None]) / np.maximum(a, 1e-4)[..., None]; du = red(on * fi); tela = 0 if q['c'] > .5 else suave(cv2.GaussianBlur(1 - cv2.dilate(np.maximum(pi[s2] * (pz > .3), vieja).astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), .8), .35, .75); 
        desnudo = [False, False]
        for i in (0, 1):                                                         # brazo descubierto: no hay puño que respetar, la muñeca nueva se funde con la pintada
            S = (X - mu[i][0]) * eje[i][0] + (Y - mu[i][1]) * eje[i][1]; Q = np.abs((X - mu[i][0]) * eje[i][1] - (Y - mu[i][1]) * eje[i][0]); w1 = (S > -.6 * L) & (S < -.2 * L) & (Q < .09 * L); w2 = (S > -.36 * L) & (S < -.16 * L) & (Q < .09 * L)
            w3 = (S > 0) & (S < .14 * L) & (Q < .09 * L); ho = k[6 - i]; hx, hy = [int(np.clip(t, 6, 1017)) for t in ho * .55 + co[i] * .45]; te = np.median(lab[hy - 4:hy + 5, hx - 4:hx + 5].reshape(-1, 3), 0); w4 = (S > -.45 * L) & (S < -.2 * L) & (Q < .08 * L)
            if w4.any() and w3.any(): br = np.median(lab[s2][w4], 0); desnudo[i] = q['c'] < .5 and np.linalg.norm(br - np.median(lab[s2][w3], 0)) < .6 * np.linalg.norm(br - te)
            if D[i]: tela = tela * (1 - (S > D[i]['j0'] + .04 * L) * (Q < .4 * L) * (S < .5 * L)) if not D[i]['manga'] else tela; desnudo[i] = not D[i]['manga']; continue
            if desnudo[i] or q['c'] < .5 and w1.any() and pi[s2][w1].mean() > .5 and pi[s2][w2].mean() > .5: tela = tela * (1 - (np.hypot(S, Q) < .6 * L) * (Q < .3 * L) * 1.)
        a = a * (1 - tela * (1 - du))
        axr = red(np.where(on, ax, 0) * 1.) / np.maximum(red(on * 1.), 1e-3); djr = red(np.where(on, dj, 0) * 1.) / np.maximum(red(on * 1.), 1e-3); lc = cv2.cvtColor(np.clip(c3 / 255, 0, 1).astype(np.float32), cv2.COLOR_RGB2LAB)
        for i in (0, 1):                                                         # en la muñeca, el tono nuevo nace del que ya tenía el antebrazo
            m1 = (np.hypot(X - mu[i][0], Y - mu[i][1]) < (.95 if np.linalg.norm(mu[0] - mu[1]) < 1.7 * L else .75) * L) & (red((I == i) * 1.) >= red((I == 1 - i) * 1.)); w1 = m1 & (red(on * 1.) > .9) & (axr < -.2) & (axr > -.42) & ((pi[s2] > .4) | desnudo[i])
            if D[i]:
                S = (X - mu[i][0]) * eje[i][0] + (Y - mu[i][1]) * eje[i][1]; w1 = m1 & (red(on * 1.) > .9) & (djr > -.09) & (djr < .05) & (S > D[i]['j0'] + .01 * L) & ((pi[s2] > .3) | (S > D[i]['j0'] + .05 * L))
                if w1.sum() > 12: dt = np.clip(np.median(lab[s2][w1], 0) - np.median(lc[w1], 0), (-16, -8, -9), (16, 8, 9)); lc = lc + (dt * (1 - suave(djr, .0, .7))[..., None] * m1[..., None]).astype(np.float32)
                sj, ho = D[i]['s'], D[i]['s'] - max(D[i]['j0'], -.5 * L)
                if ho > .06 * L:                                                 # la luz que recorre el antebrazo de lado a lado sigue por la muñeca y se apaga hacia los nudillos
                    p2 = np.array([-eje[i][1], eje[i][0]]); Q = (X - mu[i][0]) * p2[0] + (Y - mu[i][1]) * p2[1]; qn = np.clip(Q / (D[i]['w'] / 2 + np.clip(S - sj, 0, None) * .45), -.9, .9) * D[i]['w'] / 2; lb = cv2.cvtColor((base / 255).astype(np.float32), cv2.COLOR_RGB2LAB)
                    fi_ = np.mean([cv2.remap(lb, (mu[i][0] - x0 + eje[i][0] * t + p2[0] * qn).astype(np.float32), (mu[i][1] - y0 + eje[i][1] * t + p2[1] * qn).astype(np.float32), cv2.INTER_LINEAR) for t in np.linspace(sj - min(.14 * L, ho - .02 * L), sj - .01 * L, 6)], 0); ma = (red(on * 1.) > .5).astype(np.float32) * m1; bl = cv2.GaussianBlur(lc * ma[..., None], (0, 0), .07 * L) / np.maximum(cv2.GaussianBlur(ma, (0, 0), .07 * L), .05)[..., None]
                    lc = lc + (np.clip(fi_ - bl, (-22, -9, -10), (22, 9, 10)) * ((1 - suave(djr, .02, .62)) * ma * (suave(cv2.GaussianBlur(ma, (0, 0), .06 * L), .45, .8) if q['f'] and i else 1.))[..., None]).astype(np.float32)      # de la mano de detrás solo asoma un poco: ahí no hay luz que seguir
                continue
            if q['c'] < .5 and w1.sum() > .01 * L * L: dt = np.clip(np.median(lab[s2][w1], 0) - np.median(lc[w1], 0), (-24, -12, -12), (24, 12, 12)); lc = lc + (dt * (1 - suave(axr, -.3, .28))[..., None] * m1[..., None]).astype(np.float32)
        if q['f']: de = red((I == 1) * 1.); lc[..., 0] = np.maximum(lc[..., 0] - 26 * de * suave(cv2.GaussianBlur(red((I == 0) * 1.), (0, 0), .05 * L), .08, .7), 2)      # la mano de delante le da sombra a la de detrás
        c3 = np.clip(cv2.cvtColor(lc.astype(np.float32), cv2.COLOR_LAB2RGB), 0, 1) * 255
        so = cv2.GaussianBlur(np.roll(a, int(.05 * L), 0), (0, 0), .07 * L) * q['s'] + cv2.GaussianBlur(a, (0, 0), .025 * L) * q['s'] * .6; so = np.clip(so, 0, .75) * (1 - queda) * (1 - (np.maximum(ant, 0) > .5) * (pz > .3)) * suave(cv2.GaussianBlur((borra > 0).astype(np.float32), (0, 0), .2 * L), .02, .3); r = base * (1 - so[..., None]) * (1 - a[..., None]) + c3 * a[..., None]; out = im.astype(np.float32).copy(); out[s2] = r; out = np.clip(out, 0, 255).astype(np.uint8)
        return (out, dict(x0=x0, y0=y0, R=R, borra=borra, base=base)) if mira else out
    def brazo(s, im, pi, m, a, L, tope=.08):
        """El brazo pintado, visto a lo largo: dónde acaba (el pliegue de la muñeca o el puño de la manga), su centro y su ancho ahí."""
        E = 3; p = np.array([-a[1], a[0]]); sa = np.arange(-.95 * L, .22 * L, 1 / E); qa = np.arange(-.62 * L, .62 * L, 1 / E); SS_, QQ = np.meshgrid(sa, qa, indexing='ij'); mx = (m[0] + SS_ * a[0] + QQ * p[0]).astype(np.float32); my = (m[1] + SS_ * a[1] + QQ * p[1]).astype(np.float32)
        P = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); K = cv2.remap(pi.astype(np.float32), mx, my, cv2.INTER_LINEAR); lin = np.abs(QQ) < .07 * L
        g = np.full(P.shape[:2], cv2.GC_PR_BGD, np.uint8); g[np.abs(QQ) < .24 * L] = cv2.GC_PR_FGD; g[np.abs(QQ) > .46 * L] = cv2.GC_BGD; g[lin & (SS_ < -.12 * L)] = cv2.GC_FGD; g[SS_ > .1 * L] = cv2.GC_PR_FGD
        try: cv2.grabCut(cv2.cvtColor(P, cv2.COLOR_RGB2BGR), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
        except cv2.error: return None
        G = (g == 1) | (g == 3); piel = (K > .45); eje_piel = np.array([piel[i][lin[i]].mean() for i in range(len(sa))]) > .6; c0 = len(qa) // 2; T = []
        def tramo(fila):
            c = c0 if fila[c0] else (lambda w: w[np.abs(w - c0).argmin()] if len(w) else None)(np.flatnonzero(fila))
            if c is None or abs(c - c0) > .2 * L * E: return np.nan, np.nan
            return qa[c - np.argmax(~fila[c::-1]) if (~fila[c::-1]).any() else 0], qa[c + np.argmax(~fila[c:]) if (~fila[c:]).any() else len(qa) - 1]
        T = [tramo(f) for f in G]; pr = np.array([t for t, x in zip(T, sa) if -.4 * L < x < -.12 * L]); wp = np.nanmedian(pr[:, 1] - pr[:, 0]) if len(pr) and (~np.isnan(pr[:, 0])).any() else np.nan; cp = np.nanmedian(pr.mean(1)) if wp == wp else 0.
        for i in range(len(sa)):
            if sa[i] < -.12 * L or wp != wp: continue
            a0 = T[i]; b0 = tramo(piel[i]) if eje_piel[i] else (np.nan, np.nan); da = a0[1] - a0[0]; db = b0[1] - b0[0]
            if not da < 1.2 * wp or da < .5 * wp: T[i] = b0 if .62 * wp < db < 1.1 * wp else (cp - .5 * wp, cp + .5 * wp) if sa[i] < .06 * L else a0
        T = np.array(T); W = T[:, 1] - T[:, 0]; W[(W < .2 * L) | (W > .75 * L)] = np.nan; C = T.mean(1); v = np.flatnonzero(eje_piel & (sa > -.6 * L)); j0 = -.6 * L                 # hasta dónde llega la manga
        if len(v):
            u1 = [i for i in v if eje_piel[i:i + int(.08 * L * E)].mean() > .8]; j0 = sa[u1[0]] if u1 else sa[v[0]]
        else: j0 = 0.
        zo = (sa > max(-.3 * L, j0 + .02 * L)) & (sa < tope * L) & ~np.isnan(W)
        if zo.sum() > 4: w = cv2.GaussianBlur(np.where(zo, W, np.nanmax(W[zo]))[:, None].astype(np.float32), (0, 0), .03 * L * E)[:, 0]; w[~zo] = 1e9; j = int(np.argmin(w)); j = max(i for i in np.flatnonzero(zo) if w[i] < w[j] * (1.04 if tope > 0 else 1.0) + .3); manga = False
        else:                                                                    # la manga llega a la mano: la muñeca sale del centro del puño
            zo = (sa > min(j0, .1 * L) - .22 * L) & (sa < min(j0, .1 * L) - .03 * L) & ~np.isnan(W)
            if zo.sum() < 4: return None
            j = int(np.flatnonzero(zo)[-1]); manga = True
        ce = (sa > sa[j] - .08 * L) & (sa < sa[j] + .03 * L) & ~np.isnan(W); return dict(m=np.array(m, float), G=G, E=E, L=L, s=float(min(max(sa[j], j0 if not manga else min(j0, .1 * L)), .14 * L)), c=float(np.median(C[ce])), w=float(np.median(W[ce])) * (.8 if manga else 1.), manga=manga, j0=float(j0), mira=(P, G, piel, T, sa, qa))
    def misma_piel(s, im, cara, d, a, lo, hi):
        """La piel que asoma entre la ropa y la mano (o el pie) toma el color de la cara; conserva sus luces y sombras."""
        p = np.array([-a[1], a[0]]); L, E = d['L'], d['E']; yy, xx = np.mgrid[:1024, :1024].astype(np.float32); S = (xx - d['m'][0]) * a[0] + (yy - d['m'][1]) * a[1]; Q = (xx - d['m'][0]) * p[0] + (yy - d['m'][1]) * p[1]
        g = cv2.remap(cv2.GaussianBlur(d['G'].astype(np.float32), (0, 0), 1.5), ((Q + .62 * L) * E).astype(np.float32), ((S + .95 * L) * E).astype(np.float32), cv2.INTER_LINEAR); an = (d['w'] or .5 * L) / 2 + .14 * L; g = g * suave(an - np.abs(Q - d['c']), 0, .05 * L) * suave(S, d['j0'] + .01 * L, d['j0'] + .05 * L) * suave(S, -.95 * L, -.8 * L) * (S < d['s'] + .12 * L); w = g > .9
        if w.sum() < 25: return im
        l = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2LAB); pr = (np.abs(Q - d['c']) < .12 * L) & (S < d['s'] + .03 * L) & (S > max(d['s'] - .10 * L, d['j0'] + .03 * L)); te = (np.abs(Q - d['c']) < .12 * L) & (S < -.62 * L) & (S > -.95 * L); ce = np.median(l[pr if pr.sum() > 15 else w], 0); te = np.median(l[te], 0); no = lambda c: cv2.GaussianBlur(np.linalg.norm((l - c) * (.5, 1, 1), axis=2), (0, 0), 1.2)
        ga = ((no(ce) / (no(ce) + no(te) + 1e-3) < .45) & (g > .1)).astype(np.uint8); ga = cv2.morphologyEx(cv2.morphologyEx(ga, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (int(.16 * L) | 1,) * 2)), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); ga = np.where((S > d['j0'] + .04 * L) & (d['j0'] > -.6 * L) & (S > d['s'] - .25 * L), 1, ga)
        g = g * cv2.GaussianBlur(ga.astype(np.float32), (0, 0), 1.6) if np.linalg.norm((te - ce) * (.5, 1, 1)) > 7 else g * suave(S, d['s'] - .16 * L, d['s'] - .08 * L); w = g > .8
        if w.sum() < 25: return im
        m = np.median(l[w], 0); obj = viva(m, cara, lo, hi); f = np.clip(l[..., :1] / max(m[0], 1), .3, 1.6); l = l + g[..., None] * np.concatenate([np.full_like(f, np.clip(obj[0] - m[0], -12, 14)) * np.clip(f, .6, 1.2), (obj[1:] - m[1:]) * np.clip(f, .5, 1.3)], 2); l[..., 0] = np.clip(l[..., 0], 0, 100)
        return np.clip(np.where(g[..., None] > 0, cv2.cvtColor(l.astype(np.float32), cv2.COLOR_LAB2RGB) * 255, im), 0, 255).astype(np.uint8)
    def tobillo(s, im, m, a, F, base=-.07):
        """La pierna pintada junto al tobillo: dónde acaba el pantalón, y el centro y el ancho de lo que sigue."""
        E, L = 3, 1.2 * F; p = np.array([-a[1], a[0]]); sa = np.arange(-.95 * L, .22 * L, 1 / E); qa = np.arange(-.62 * L, .62 * L, 1 / E); SS_, QQ = np.meshgrid(sa, qa, indexing='ij'); mx = (m[0] + SS_ * a[0] + QQ * p[0]).astype(np.float32); my = (m[1] + SS_ * a[1] + QQ * p[1]).astype(np.float32); P = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        g = np.full(P.shape[:2], cv2.GC_PR_BGD, np.uint8); g[np.abs(QQ) < .24 * L] = cv2.GC_PR_FGD; g[np.abs(QQ) > .46 * L] = cv2.GC_BGD; g[(np.abs(QQ) < .07 * L) & (SS_ < .02 * L)] = cv2.GC_FGD
        try: cv2.grabCut(cv2.cvtColor(P, cv2.COLOR_RGB2BGR), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
        except cv2.error: return None
        G = (g == 1) | (g == 3); c0 = len(qa) // 2; lin = np.abs(qa) < .06 * L; co = cv2.GaussianBlur(np.median(cv2.cvtColor(P.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)[:, lin], 1).astype(np.float32), (1, 5), 0); te = np.median(co[sa < -.6 * L], 0); pl = np.median(co[(sa > -.02 * L) & (sa < .12 * L)], 0); pe = np.array([.45, 1, 1]); es = np.linalg.norm((co - te) * pe, axis=1) < np.linalg.norm((co - pl) * pe, axis=1); j0 = sa[np.flatnonzero(es & (sa < .1 * L))[-1]] if es.any() and np.linalg.norm((te - pl) * pe) > 8 else -.9 * L
        def tramo(f):
            c = c0 if f[c0] else (lambda w: w[np.abs(w - c0).argmin()] if len(w) else None)(np.flatnonzero(f))
            return (np.nan, np.nan) if c is None or abs(c - c0) > .2 * L * E else (qa[c - np.argmax(~f[c::-1]) if (~f[c::-1]).any() else 0], qa[c + np.argmax(~f[c:]) if (~f[c:]).any() else len(qa) - 1])
        T = np.array([tramo(f) for f in G]); sj = float(np.clip(max(base * F, j0 + .04 * F), -.2 * F, .1 * F)); ce = (np.abs(sa - sj) < .035 * F) & ~np.isnan(T[:, 0]); al = (sa > j0 + .02 * F) & (sa < sj) & ~np.isnan(T[:, 0]); W = T[:, 1] - T[:, 0]
        if not ce.any(): return None
        w, c = float(np.median(W[ce])), float(np.median(T[ce].mean(1)))
        if al.sum() > 6 and w > 1.25 * np.median(W[al]): w, c = float(np.median(W[al])) * 1.05, float(np.median(T[al].mean(1)))
        if not .2 * F < w < .62 * F: return dict(m=np.array(m, float), G=G * 0, E=E, L=L, s=sj, c=0., w=None, j0=float(j0), manga=False, mira=(P, G, G, T, sa, qa))
        return dict(m=np.array(m, float), G=G, E=E, L=L, s=sj, c=c, w=w, j0=float(j0), manga=False, mira=(P, G, G, T, sa, qa))
    # ---- pies ----
    ZONA = np.array([(.12, .54), (.27, .37), (.42, .26), (.58, .26), (.73, .37), (.88, .54), (.86, .67), (.72, .71), (.28, .71), (.14, .67)])
    # las tres imágenes pintadas con la cintura al aire: contorno de lo que hay que cubrir, desde la cadera (píxeles de 1024)
    CINTURA = {'m1_awa_montana': [(-44, -66), (-26, -72), (0, -78), (22, -72), (44, -68), (50, -58), (30, -48), (0, -44), (-30, -48), (-50, -56)], 'm1_awa_tumbado': [(-63, -85), (-30, -90), (0, -92), (72, -93), (76, -64), (66, -62), (33, -56), (5, -53), (-25, -57), (-68, -63)], 'm1_awa_tumbado-vientre': [(-62, -106), (0, -108), (71, -108), (74, -58), (60, -44), (-60, -44), (-68, -60)]}
    limpia = None
    def debajo(s, z, s2, borra, k, n, g=None):
        """La ropa que hay bajo las manos, sacada de la imagen gemela: se encaja al píxel y se iguala el tono en el borde."""
        g0 = g; g = (s.limpia if g is None else g).astype(np.float32); m = borra.copy()
        if n in s.CINTURA:
            w = np.zeros((1024, 1024), np.uint8); cv2.fillPoly(w, [np.int32(np.array(s.CINTURA[n]) + (k[11] + k[12]) / 2)], 1)
            for c, h in ((7, 9), (8, 10)): cv2.line(w, tuple(int(t) for t in k[c]), tuple(int(t) for t in k[h]), 0, 37)
            m = np.maximum(m, w[s2])
        gr = lambda t: cv2.GaussianBlur(cv2.cvtColor(np.clip(t, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), (0, 0), 1.5).astype(np.float32); lejos = (cv2.dilate(m, np.ones((25, 25), np.uint8)) == 0).astype(np.uint8); W = np.eye(2, 3, dtype=np.float32)
        try: _, W = cv2.findTransformECC(gr(z), gr(g[s2]), W, cv2.MOTION_EUCLIDEAN, (3, 60, 1e-5), lejos, 5)
        except cv2.error: pass
        if abs(W[:, 2]).max() > 25: W = np.eye(2, 3, dtype=np.float32)
        b = cv2.warpAffine(g[s2], W, z.shape[1::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        if g0 is not None:
            fl = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(np.clip(gr(z), 0, 255).astype(np.uint8), np.clip(gr(b), 0, 255).astype(np.uint8), None); fu = (cv2.dilate(m, np.ones((7, 7), np.uint8)) == 0).astype(np.float32) * (np.abs(fl).max(2) < 14); gx = cv2.Sobel(gr(z), cv2.CV_32F, 1, 0); gy = cv2.Sobel(gr(z), cv2.CV_32F, 0, 1); fu = fu * (np.hypot(gx, gy) + 1); si = 11; fl = cv2.GaussianBlur(fl * fu[..., None], (0, 0), si) / np.maximum(cv2.GaussianBlur(fu, (0, 0), si), 1e-4)[..., None]; YY, XX = np.mgrid[:z.shape[0], :z.shape[1]].astype(np.float32); b = cv2.remap(b, XX + fl[..., 0], YY + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        s.ult = b; an = (cv2.dilate(m, np.ones((15, 15), np.uint8)) - cv2.dilate(m, np.ones((3, 3), np.uint8))).astype(np.float32); an *= (np.abs(gr(z) - gr(b)) < 25); D = cv2.GaussianBlur(an[..., None] * (z - b), (0, 0), 14) / np.maximum(cv2.GaussianBlur(an, (0, 0), 14), 1e-3)[..., None]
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
    # el calzado: d, hacia dónde va la punta; o, hacia dónde mira el empeine; t, tamaño respecto a la mano
    PIES = {'montana': dict(d=(-.46, -.25, .85), o=(0, .96, .28), t=(.70, .84)), 'tumbado': dict(d=(-.26, -.66, .70), o=(-.10, .70, .70), t=(.76, .90))}
    ALBEDO = dict(lia=70, awa=42, kofi=36, hugo=72, wei=66, freya=72)            # claridad de cada piel a plena luz: dice cuánta luz hay en la escena
    sit = None
    def tela(s, lab, k):
        """Color de la zapatilla: el del pantalón (o el de la camiseta, si el pantalón es neutro), un punto más claro u oscuro."""
        me = lambda p, r: np.median(lab[int(p[1]) - r:int(p[1]) + r + 1, int(p[0]) - r:int(p[0]) + r + 1].reshape(-1, 3), 0); te = np.median([me(k[11 + i] * x + k[13 + i] * (1 - x), 7) for i in (0, 1) for x in (.5, .3)], 0); to = me((k[5] + k[6] + k[11] + k[12]) / 4, 9); pa = te; te = to if np.hypot(*te[1:]) < 13 and np.hypot(*to[1:]) > np.hypot(*te[1:]) + 3 else te
        lona = np.array([np.clip(te[0] + (4 if te[0] < 48 else -12), 17, 68), te[1], te[2]]); lona[1:] *= np.clip((lona[0] / max(te[0], 6)) ** .8, .85, 1.4); lona[1:] *= min(1, 62 / max(np.hypot(*lona[1:]), 1)); return lona, pa
    def dibuja(s, out, legs, F, lona, luz, tinte, meta, suelo=True, queda=None, tubo=None, solo=False, corta=None, fin=(.16, .50), bajo=None):
        """Dibuja las dos piernas a la vez, con su profundidad: pie de verdad, zapatilla y, sentado, el bajo del pantalón."""
        import calzado as Z3; z3 = s.__dict__.setdefault('z3', None) or Z3.Calzado(); s.z3 = z3
        for l in legs: l.pop('i', None)
        ce = np.mean([l['c'] for l in legs], 0); R = int(min(500, np.ptp([l['c'][0] for l in legs]) / 2 + 1.5 * F)); x0, y0 = [int(np.clip(t - R, 0, 1024 - 2 * R)) for t in ce + (0, .1 * F)]; s2 = slice(y0, y0 + 2 * R), slice(x0, x0 + 2 * R); T = 2 * R * SS; yy, xx = np.mgrid[y0:y0 + 2 * R, x0:x0 + 2 * R].astype(np.float32); red = lambda t: cv2.resize(t.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_AREA); pz = []; su = np.zeros((2 * R, 2 * R), np.uint8)
        for l in legs:
            e, c, zc = l['e'], np.asarray(l['c'], float), l.get('z', 0.); f_ = lambda f: f if e > 0 else f[:, ::-1]; Rm = l['R']; b = l['b']; a2 = np.array([-b[0] * e, b[1]]); a2 = u(a2); p2 = np.array([-a2[1], a2[0]]); pie3 = z3.pierna3(Rm, u(b)) * F * (e, 1, 1); fa, cm, sj = 1., 0., l.get('sj')
            px = lambda v: np.stack([c[0] + v[:, 0], c[1] - v[:, 1]], 1)
            if sj is not None:                                                   # el tobillo mide lo mismo que la pierna pintada y sale de su centro
                q = px(pie3) - l['a']; s1, q1 = q @ a2, q @ p2; est = np.abs(s1 - sj) < .04 * F
                if est.any(): lo, hi = q1[est].min(), q1[est].max(); fa = float(np.clip(l['w'] / (hi - lo), .7, 1.35)); cm = (lo + hi) / 2
            def pon(v, tipo, f, at):
                x = px(v); s1 = np.zeros(len(v))
                if sj is not None: q = x - l['a']; s1, q1 = q @ a2, q @ p2; t = 1 - suave(s1, sj + .02 * F, max(sj + .22 * F, l['h'] + .02 * F)); x = x + ((q1 - cm) * (fa - 1) * t - cm * t)[:, None] * p2
                pz.append((np.stack([(x[:, 0] - x0) * SS, (x[:, 1] - y0) * SS, (v[:, 2] + zc) * SS], 1), f_(f), np.column_stack([at[:, :3], s1 / F]))); l.setdefault('i', {})[tipo] = len(pz) - 1; return x
            if not solo:
                v, f, at = z3.suela(); x = pon((v - z3.tob) @ Rm.T * F * (e, 1, 1), 0, f, at); cv2.fillPoly(su, [cv2.convexHull((x - (x0, y0)).astype(np.float32)).astype(np.int32)], 1)
                fu = (z3.v - z3.tob) @ z3.pierna > (tubo[0] + .14 if tubo else corta or 9); pon(pie3, 3, z3.f[~fu[z3.f].any(1)], np.stack([z3.g, z3.lar, z3.v[:, 1]], 1))
            if tubo:                                                             # bajo del pantalón: un tubo con sus pliegues y su dobladillo
                g = np.linspace(0, 2 * np.pi, 72, endpoint=False); B3 = u(b); n1 = u(np.cross(B3, (0, 0, 1.))); n2 = np.cross(n1, B3); A = []; sz = (z3.v - z3.tob) @ z3.pierna; ce_ = np.array([(pie3 / F * (e, 1, 1))[np.abs(sz - x) < .05].mean(0) for x in np.linspace(.3, .92, 10)]); co = [np.polyfit(np.linspace(.3, .92, 10), ce_[:, j], 1) for j in range(3)]; ej = lambda x: np.array([np.polyval(t, x) for t in co])
                for x in np.r_[tubo[0] + .03, tubo[0], tubo[0], np.linspace(tubo[0] + .012, tubo[1], 46)]:
                    j = len(A); r_ = .200 + .115 * suave(x, tubo[0], 1.45) - (.03 if j == 0 else .008 if j == 1 else 0) + .016 * np.sin(x * 13 + 1.5 * np.sin(g * 1.0 + l['e']) + .8 * np.sin(g * 2.3 + 2 * l['e'])) * suave(x, tubo[0] + .06, tubo[0] + .3) * (.5 + .5 * np.sin(g * 1.7 + 1 + l['e'])); A.append((ej(x) + (n1[None] * np.cos(g)[:, None] + n2[None] * np.sin(g)[:, None]) * np.reshape(r_, (-1, 1))) * F * (e, 1, 1))
                xs = np.repeat(np.r_[tubo[0], tubo[0], tubo[0], np.linspace(tubo[0] + .012, tubo[1], 46)], 72); v, f = Z3.tira(np.array(A)); f = f if solo else f[(xs[f] < tubo[0] + .2).all(1)]; pon(v, 4, f, np.column_stack([0 * xs, np.tile(np.cos(g) * n1[2] + np.sin(g) * n2[2], 49), xs]))
        Z, I, B = M.traza(pz, T); on = I >= 0; h = sombrea(Z, I, B, .03 * F * SS); tipo = np.full(I.shape, -1); quien = np.zeros(I.shape, int)
        for j, l in enumerate(legs):
            for t, q in l['i'].items(): tipo[I == q] = t; quien[I == q] = j
        tipo = np.where((tipo == 3) & (B[..., 3] > .0125), 1, np.where((tipo == 3) & (B[..., 3] > .0005), 2, tipo))
        col = Z3.pinta(B, np.where(tipo < 3, tipo, -1), h, lona, luz, tinte); al = on.astype(np.float32); sk = tipo == 3; S1 = B[..., 6] * F
        if sk.any():
            hm = cv2.GaussianBlur((h * sk).astype(np.float32), (0, 0), .035 * F * SS) / np.maximum(cv2.GaussianBlur(sk.astype(np.float32), (0, 0), .035 * F * SS), .05); h = np.where(sk, .8 * h + .2 * hm, h); pc = np.linspace(.04, .985, 14); C = curva(meta, pc); hp = np.quantile(h[sk], pc); lc = np.stack([np.interp(h, hp, C[:, j]) for j in range(3)], 2).astype(np.float32)
            if tubo or corta:                                                    # sentado: el bajo del pantalón y el regazo dan sombra al tobillo
                xs_ = B[..., 6]; t0 = tubo[0] if tubo else corta - .14; ta = 1 - .26 * suave(xs_, t0 - .13, t0 + .02); f0 = np.zeros((T, T), np.float32); f0[tipo == 4] = 1; f1 = np.zeros((T, T), np.float32); f1[sk & (quien == 0)] = 1; ta = ta * np.where(quien == 1, 1, 1) * (1 - .30 * np.clip(cv2.GaussianBlur(np.where(sk & (quien == 1), 1, 0).astype(np.float32), (0, 0), .05 * F * SS) * (quien == 0) * 1.6, 0, 1)); fy = np.flatnonzero(sk.any(1)); al_ = np.clip((fy.max() - np.arange(T)) / max(np.ptp(fy), 1), 0, 1)[:, None]; ta = ta * (1.05 - .13 * al_); lc = lc * np.where(sk, ta, 1)[..., None] ** np.array([1, .75, .75])
            for j, l in enumerate(legs):
                if l.get('sj') is None: continue
                m = sk & (quien == j); ma = red(m); lp = red(lc * m[..., None]) / np.maximum(ma, 1e-3)[..., None]; s1 = (xx - l['a'][0]) * l['eje'][0] + (yy - l['a'][1]) * l['eje'][1]; q1 = (xx - l['a'][0]) * l['pe'][0] + (yy - l['a'][1]) * l['pe'][1]; fi = np.mean([cv2.remap(l['lab'], (l['a'][0] + l['eje'][0] * t + l['pe'][0] * np.clip(q1, -.44 * l['w'], .44 * l['w'])).astype(np.float32), (l['a'][1] + l['eje'][1] * t + l['pe'][1] * np.clip(q1, -.44 * l['w'], .44 * l['w'])).astype(np.float32), cv2.INTER_LINEAR) for t in l['filas']], 0)
                md = np.median(fi[ma > .5], 0) if (ma > .5).any() else np.median(fi.reshape(-1, 3), 0); fi = viva(md, l['cara'], .82, 1.08) + np.clip(fi - md, (-14, -4, -4), (5, 2, 2)); bl = cv2.GaussianBlur(lp * ma[..., None], (0, 0), .06 * F) / np.maximum(cv2.GaussianBlur(ma, (0, 0), .06 * F), .05)[..., None]; dl = np.clip(fi - bl, (-26, -10, -12), (26, 10, 12)) * (1 - .55 * suave(s1, l['sj'] + .05 * F, l['sj'] + .45 * F))[..., None]; lc = lc + cv2.resize(dl.astype(np.float32), (T, T), interpolation=cv2.INTER_LINEAR) * m[..., None]; al = np.where(m, al * suave(S1, l['sj'] - .05 * F, l['sj'] + .01 * F), al)
            lc = lc.astype(np.float32); lc[..., 1:] *= np.clip(lc[..., :1] / (.8 * meta[0]), .45, 1); col = np.where(sk[..., None], cv2.cvtColor(np.clip(lc, (1, -60, -60), (98, 70, 80)).astype(np.float32), cv2.COLOR_LAB2RGB) * 255, col)
        tu = tipo == 4
        if tu.any():
            lt = np.zeros((*I.shape, 3), np.float32); x = B[..., 5]
            for j, l in enumerate(legs):                                         # el pantalón sigue con la misma luz de lado a lado que tiene pintada la espinilla
                w = tu & (quien == j); qy, qx = np.nonzero(w); px_, py_ = x0 + qx / SS, y0 + qy / SS; e2 = u(np.array([-l['b'][0] * l['e'], -l['b'][1]])) * np.array([-1, 1]) if False else u(np.array([l['b'][0] * l['e'], -l['b'][1]])); n2_ = np.array([-e2[1], e2[0]]); n2_ = n2_ * np.sign(n2_[1]); q_ = ((px_ - l['c'][0]) * n2_[0] + (py_ - l['c'][1]) * n2_[1]) / F - .02; k_ = np.clip(q_ / (.200 + .115 * suave(x[w], tubo[0], 1.45)), -.92, .92); lt[w] = np.stack([np.interp(k_, np.linspace(-1, 1, len(l['tela'])), l['tela'][:, i]) for i in range(3)], 1)
            e_ = np.clip(lt[..., 0] / 46, .5, 1.2); hb = cv2.GaussianBlur((h * tu).astype(np.float32), (0, 0), .11 * F * SS) / np.maximum(cv2.GaussianBlur(tu.astype(np.float32), (0, 0), .11 * F * SS), .05); lt[..., 0] += 46 * e_ * (h - hb) - 5 * (np.abs(x - tubo[0] - .035) < .005); den = suave(-B[..., 4], -.02, .12) * tu; lt[..., 0] = lt[..., 0] * (1 - den) + den * np.median(lt[tu][:, 0]) * .42; col = np.where(tu[..., None], cv2.cvtColor(np.clip(lt, (1, -90, -90), (97, 90, 90)).astype(np.float32), cv2.COLOR_LAB2RGB) * 255, col); al = np.where(tu, al * (1 - suave(x, tubo[0] + fin[0], tubo[0] + fin[1]) if solo else 1 - suave(x, tubo[0] + .08, tubo[0] + .18)), al)
        a = red(al); c3 = red(col * al[..., None]) / np.maximum(a, 1e-4)[..., None]; su = su.astype(np.float32); ro = lambda q, r: cv2.GaussianBlur(np.roll(q, int(r * F), 0), (0, 0), r * .9 * F); so = .60 * ro(su, .024) + .32 * ro(su, .08) if suelo else .5 * ro(red(on & (tipo < 4)), .05); so = so if not solo else 0 * so if bajo is None else .5 * bajo[s2] * np.maximum(ro(a, .05), .8 * ro(a, .10)); so = np.clip(so, 0, .8) * (1 - (queda[s2] if queda is not None else 0))
        b = out[s2] * (1 - so[..., None] * np.array([.94, 1, 1])); out[s2] = b * (1 - a[..., None]) + c3 * a[..., None]; return out
    def calza(s, im, k, n, L):
        """De pie o tumbado: borra el pie pintado y pone el de verdad con su alpargata; la pierna pintada sigue hasta el tobillo."""
        po = cual(n.split('_', 2)[2].split('-')[0]); q = s.PIES[po]; pie = s.de_pie = po == 'montana'; k = np.asarray(k, float)[:, :2] * 1024 / 480; lab, pi, cara = s.piel(im, k); yy, xx = np.mgrid[:1024, :1024].astype(np.float32); F0 = 2.45 * L / s.m.largo; fs = []
        for i in (0, 1):                                                         # tamaño: el del pie que ya estaba pintado, sin salirse de lo humano
            a = k[16 - i]; w = ((pi > .5) & (np.abs(xx - a[0]) < .45 * F0) & (yy > a[1]) & (yy < a[1] + 1.1 * F0)).astype(np.uint8); nc, et, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(w, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))); fs += [(st[j][1] + st[j][3] - a[1]) / (.52 if pie else .95) / F0 for j in range(1, nc) if st[j][4] > .03 * F0 * F0 and abs(st[j][1] - a[1]) < .12 * F0][:1]
        F = F0 * float(np.clip(np.mean(fs), *q['t']) if fs else np.mean(q['t'])); base = -.16 if not pie else -.07; D = []
        for i in (0, 1):
            a = k[16 - i]; eje = u(a - k[14 - i]); d = s.tobillo(im, a, eje, F, base); D.append(d)
            if d and d['w']: im = s.misma_piel(im, cara, d, eje, .82, 1.2)
        out = im.astype(np.float32).copy(); lab = cv2.cvtColor(out / 255, cv2.COLOR_RGB2LAB); legs = []; borra = np.zeros((1024, 1024), np.float32); queda = borra.copy(); bajos = []
        for i in (0, 1):
            a = k[16 - i].copy(); eje = u(a - k[14 - i]); pe = np.array([-eje[1], eje[0]]); d = D[i]; sj, w = (d['s'], d['w'] or .25 * F) if d else (base * F, .25 * F); S0 = (xx - a[0]) * eje[0] + (yy - a[1]) * eje[1]; Q0 = (xx - a[0]) * pe[0] + (yy - a[1]) * pe[1]
            if d: a = a + pe * d['c']
            S = (xx - a[0]) * eje[0] + (yy - a[1]) * eje[1]; Q = (xx - a[0]) * pe[0] + (yy - a[1]) * pe[1]; su = s.viejo(im, a, eje, F, sj, S, Q, pi); borra = np.maximum(borra, cv2.dilate(su, cv2.getStructuringElement(2, (int(.27 * F) | 1,) * 2)) * (S > sj - .02 * F)); v = yy[(su > 0) & (S > sj)]; bajos.append(np.percentile(v, 99.5) if len(v) > 60 else a[1] + .5 * F)
            if d and d['w']: g = cv2.remap(d['G'].astype(np.float32), ((Q0 + .62 * d['L']) * d['E']).astype(np.float32), ((S0 + .95 * d['L']) * d['E']).astype(np.float32), cv2.INTER_LINEAR); queda = np.maximum(queda, cv2.GaussianBlur((g > .5).astype(np.float32), (0, 0), .8) * (np.abs(Q) < w / 2 + .12 * F) * suave(sj + .02 * F - S, 0, .04 * F))
            lo = max(d['j0'] + .045 * F, sj - .06 * F) if d else sj; legs.append(dict(e=(1, -1)[i], a=a, eje=eje, pe=pe, sj=sj, w=float(np.clip(w, .19 * F, .36 * F)), filas=[lo, lo + .02 * F, lo + .04 * F], cara=cara))
        ce = (legs[0]['a'] + legs[1]['a']) / 2; R = int(np.clip(np.abs(legs[0]['a'] - legs[1]['a']).max() / 2 + 1.5 * F, 1, 510)); x0, y0 = [int(np.clip(t - R, 0, 1024 - 2 * R)) for t in ce]; s2 = slice(y0, y0 + 2 * R), slice(x0, x0 + 2 * R); z = out[s2]; bo = (borra[s2] > 0).astype(np.uint8); rr = s.lama(z, bo); m = cv2.GaussianBlur(bo.astype(np.float32), (0, 0), 1.2)[..., None]; q0 = queda[s2][..., None]; orig = lab.copy(); out[s2] = (rr * m + z * (1 - m)) * (1 - q0) + z * q0
        lona, _ = s.tela(lab, k); fon = lab[s2][(bo == 0) & (q0[..., 0] < .1)]; tinte = np.clip(.22 * fon[:, 1:].mean(0), -7, 7); luz = float(np.clip(cara[0] / s.ALBEDO[n.split('_')[1]], .45, 1.)); import calzado as Z3; z3 = s.__dict__.setdefault('z3', None) or Z3.Calzado(); s.z3 = z3; Rm = marco2(q['d'], q['o']); hon = -((z3.suela()[0] - z3.tob) @ Rm.T)[:, 1].min() * F
        if pie: v = [float(np.clip(bajos[i] - k[16 - i][1], .36 * F, .60 * F)) for i in (0, 1)]; v = np.mean(v) if abs(v[0] - v[1]) < .1 * F else min(v); bajos = [k[16 - i][1] + v for i in (0, 1)]
        for i, l in enumerate(legs): h_ = (bajos[i] + .015 * F - hon - l['a'][1]) / max(l['eje'][1], .5) if pie else .02 * F; h_ = float(np.clip(h_, l['sj'] + .02 * F, l['sj'] + .46 * F)); l.update(h=h_, c=l['a'] + l['eje'] * h_, R=Rm, b=np.array([-l['eje'][0] * l['e'], l['eje'][1], 0.]), lab=np.where(queda[..., None] > .5, lab, orig))
        return np.clip(s.dibuja(out, legs, F, lona, luz, tinte, viva(cara * (.92, 1, 1), cara, .8, 1.1), pie, queda), 0, 255).astype(np.uint8)
    @staticmethod
    def suelo(im, k):
        """Fila donde la pierna de abajo toca la esterilla (media de los dos lados del cruce)."""
        lab = cv2.cvtColor(cv2.GaussianBlur(im, (0, 0), 2.5).astype(np.float32) / 255, cv2.COLOR_RGB2LAB); ro = (k[13] + k[14]) / 2; d = abs(k[13, 0] - k[14, 0]) / 2; y0 = int(ro[1]); r = []; h = np.arange(110)
        for sg in (-1, 1):
            c = np.stack([lab[y0:y0 + 110, int(ro[0] + sg * d * t)] for t in np.linspace(.30, .62, 14)]); g = np.zeros((14, 110))
            for q in range(12, 100): g[:, q] = np.linalg.norm((c[:, q + 2:q + 10].mean(1) - c[:, q - 9:q - 1].mean(1)) * (1, 1.2, 1.2), axis=1)
            r.append(int(np.argmax(np.median(g, 0) * np.exp(-((h - .31 * d) / (.095 * d)) ** 2 / 2))))
        return y0 + np.mean(r)
    def asiento(s, en, g, L):
        """Lo que no cambia de una postura a otra en el mismo profesor sentado: dónde se cruzan los pies, el suelo, los colores y la luz."""
        import glob; from PIL import Image; N = sorted(os.path.basename(f)[:-5] for f in glob.glob(f'{en}/{g}_sentado*.json')); K = {x: np.asarray(json.load(open(f'{en}/{x}.json'))['k'], float)[:, :2] * 1024 / 480 for x in N}; ca = np.median([(k[15] + k[16]) / 2 for k in K.values()], 0); N = [x for x in N if '__' not in x][:9]; I = {x: np.array(Image.open(f'{en}/{x}.webp').convert('RGB')) for x in N}; su = float(np.median([s.suelo(I[x], K[x]) for x in N])); b = g + '_sentado'; lab, _, cara = s.piel(I[b], K[b]); lona, pa = s.tela(lab, K[b]); me = lambda p: np.median(lab[int(p[1]) - 6:int(p[1]) + 7, int(p[0]) - 9:int(p[0]) + 10].reshape(-1, 3), 0); d = abs(K[b][13, 0] - K[b][14, 0]) / 2
        F = 2.45 * L / s.m.largo * 1.02; ps = np.array([*lab[(s.piel(I[b], K[b])[1] > .6) & (np.hypot(*(np.mgrid[:1024, :1024] - np.array([su - .1 * d, ca[0]])[:, None, None])) < .3 * d)]] or [cara * .6]); ro = float(np.clip(np.median(ps[:, 0]) / cara[0], .60, .86)); lona = lona * (.45 + .55 * ro, .6 + .4 * ro, .6 + .4 * ro)
        return dict(C=ca, suelo=su, cara=cara, piel=viva(cara * np.clip(ro * 1.22, .88, 1.), cara, .88, 1.) * (1, .80, .74), lona=lona, lab=lab, d=d, est=me((ca[0], min(1010, su + .10 * d)))[1:])
    SIT = dict(b=(-.955, .24, -.17), de=(29, 48, 12), at=(0, 50, 8), sube=(.075, .0), sale=(.08, .18), T0=.22)   # pierna de delante y de detrás: hacia dónde mira la espinilla, punta e inclinación del pie
    def cruza(s, im, k, n, L):
        """Sentado: los tobillos se cruzan por delante y cada pie, calzado, sale bajo la pierna contraria. Igual en todas las posturas del mismo profesor."""
        import calzado as Z3; z3 = s.__dict__.setdefault('z3', None) or Z3.Calzado(); s.z3 = z3; a = s.sit; F = 2.45 * L / s.m.largo * 1.02; q = s.SIT; cara = a['cara']; legs = []
        for i in (0, 1): e = (1, -1)[i]; d, o, b = tobillo(q['b'], *q[('de', 'at')[i]]); Rm = marco2(d, o); hon = -((z3.suela()[0] - z3.tob) @ Rm.T)[:, 1].min() * F; y = a['suelo'] + .06 * F - hon; legs.append(dict(e=e, c=np.array([a['C'][0] + e * q['sale'][i] * F, y - q['sube'][i] * F]), z=0., R=Rm, b=b)); l = legs[-1]; x_ = 1.55; m_ = l['c'] + np.array([b[0] * e, -b[1]]) * x_ * F; l['tela'] = cv2.GaussianBlur(np.stack([np.median(a['lab'][int(m_[1] + t * .315 * F) - 1:int(m_[1] + t * .315 * F) + 2, int(m_[0]) - 14:int(m_[0]) + 15].reshape(-1, 3), 0) for t in np.linspace(-.92, .92, 21)]).astype(np.float32), (1, 5), 0)
        # por capas, de atrás adelante: pernera y pie de la pierna de detrás, y encima la de delante, que cruza y lo tapa en parte
        luz = float(np.clip(cara[0] / s.ALBEDO[n.split('_')[1]], .45, 1.)); ti = np.clip(.2 * a['est'], -7, 7); at, de = legs[1:], legs[:1]; T0 = q['T0']; o0 = s.dibuja(im.astype(np.float32).copy(), at, F, a['lona'], luz, ti, a['piel'], False, None, (T0, 1.8), True, fin=(.95, 1.45)); o1 = s.dibuja(o0.copy(), at, F, a['lona'], luz, ti, a['piel'] * (.50, .55, .55), True, None, None, corta=T0 + .14); ba = cv2.GaussianBlur(suave(np.abs(o1 - o0).max(2), 5, 40).astype(np.float32), (0, 0), .03 * F)
        out = s.dibuja(o1, de, F, a['lona'], luz, ti, a['piel'], False, None, (T0, 1.8), True, fin=(.95, 1.45), bajo=ba); out = s.dibuja(out, de, F, a['lona'], luz, ti, a['piel'], True, None, (T0, 1.8)); return np.clip(out, 0, 255).astype(np.uint8)
    def viejo(s, im, a, eje, F, sj, S, Q, pi):
        """El pie pintado que hay que borrar: su silueta exacta (GrabCut) más la piel suelta de alrededor."""
        su = ((S > sj) & (S < .6 * F) & (np.abs(Q) < (.34 + .28 * np.clip((S - sj) / (.3 * F), 0, 1)) * F)).astype(np.uint8); r1 = int(1.25 * F); ox, oy = [int(np.clip(t, 0, 1024 - 2 * r1)) for t in a + eje * .3 * F - r1]; w2 = slice(oy, oy + 2 * r1), slice(ox, ox + 2 * r1); g = np.full((2 * r1, 2 * r1), cv2.GC_BGD, np.uint8); Sw, Qw = S[w2], np.abs(Q[w2])
        g[(Sw > sj - .25 * F) & (Sw < 1.0 * F) & (Qw < .85 * F)] = cv2.GC_PR_BGD; g[(Sw > sj) & (Sw < .62 * F) & (Qw < .2 * F + .45 * np.clip(Sw - sj, 0, .5 * F))] = cv2.GC_PR_FGD; g[(Sw > sj - .2 * F) & (Sw < .2 * F) & (Qw < .08 * F)] = cv2.GC_FGD; g[(Sw < sj) & (Qw > .3 * F)] = cv2.GC_BGD
        try:
            mm = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST); cv2.grabCut(cv2.resize(cv2.cvtColor(im[w2], cv2.COLOR_RGB2BGR), None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC), mm, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK); g = cv2.morphologyEx(cv2.resize(((mm == 1) | (mm == 3)).astype(np.uint8), g.shape[::-1], interpolation=cv2.INTER_AREA), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); nc, et = cv2.connectedComponents(g); l = et[(Sw > sj - .1 * F) & (Sw < .2 * F) & (Qw < .1 * F)]; g = et == np.bincount(l[l > 0]).argmax()
            if .2 < (g & (Sw > sj)).sum() / F / F < 1.1: su = np.zeros_like(su); su[w2] = g & (Sw > sj)
        except (cv2.error, ValueError): pass
        mas = ((pi > .3) & (np.hypot(S - .4 * F, Q) < .95 * F) & (S > .1 * F)).astype(np.uint8); nc, et = cv2.connectedComponents(np.maximum(mas, cv2.dilate(su, np.ones((5, 5), np.uint8)))); l = et[su > 0]; mas = (et == np.bincount(l[l > 0]).argmax()) & (mas > 0) if (l > 0).any() else mas > 0
        fu = np.sign(Q[int(a[1]), min(1023, int(a[0]) + 9)]) * np.sign(a[0] - 512); ha = np.radians(32); p, q = S - .40 * F, fu * Q - .42 * F; su = np.maximum(su, (((p * np.sin(ha) + q * np.cos(ha)) / (.52 * F)) ** 2 + ((p * np.cos(ha) - q * np.sin(ha)) / (.20 * F)) ** 2 < 1).astype(np.uint8) * (S > sj)) if F < 100 * 1.25 and s.de_pie else su
        return np.maximum(su, mas.astype(np.uint8)) if (mas & (su == 0)).sum() < .22 * F * F else su
    @staticmethod
    def tinta(h, on, ax, un, l, w, corte, al, R, abre=1., resto=None, meta=None):
        """Sombra → color, con la escala y el tono medio de la piel que había en ese mismo sitio."""
        w = l[w] if w.sum() > 60 else np.asarray(resto, np.float32); w = w[np.argsort(w[:, 0])]; pc = np.linspace(.04, .985, 14); d = max(4, len(w) // 40); C = np.array([np.median(w[max(0, int(p * len(w)) - d):int(p * len(w)) + d], 0) for p in pc]); C = cv2.GaussianBlur(C.astype(np.float32)[None], (5, 1), 0)[0]; C[:, 0] = C[:, 0].mean() + (C[:, 0] - C[:, 0].mean()) * 1.1; me = on & (ax > corte); an = np.ptp(C[:, 0]) / max(C[:, 0].mean(), 1); C = C.mean(0) + (C - C.mean(0)) * min(1, (.75 if abre < 1 else 9) / max(an, 1e-3))
        if meta is not None: C = curva(meta, pc)
        hp = np.quantile(h[me], pc); col = np.stack([np.interp(h, hp, C[:, j]) for j in range(3)], 2).astype(np.float32); col[..., 0] += np.clip(h - hp[-1], 0, .3) * 40 * abre + un * 5 - np.clip(hp[0] - h, 0, .3) * 45; col[..., 1:] *= (1 - .12 * un)[..., None]; col += ((w.mean(0) if meta is None else meta) - col[me].mean(0)) * np.array([.9, 1, 1], np.float32); col[..., 0] = np.clip(col[..., 0], 1, 98); rgb = cv2.cvtColor(col.astype(np.float32), cv2.COLOR_LAB2RGB) * 255
        red = lambda t: cv2.resize(t.astype(np.float32), (2 * R, 2 * R), interpolation=cv2.INTER_AREA); a = red(al); return a, red(rgb * al[..., None]) / np.maximum(a, 1e-4)[..., None]
def viva(t, cara, lo=.9, hi=1.12):
    """Tono de una mano viva: el de la cara de esa persona, algo más oscuro si está en penumbra, pero nunca gris ni apagado."""
    t = np.asarray(t, np.float32); c = np.asarray(cara, np.float32); return np.array([np.clip(t[0], lo * c[0], hi * c[0]), t[1] * .2 + c[1] * .8, t[2] * .2 + c[2] * .8], np.float32)
def curva(m, pc):
    """De sombra a luz sobre piel: contraste suave y sombras que tiran a rojo cálido, como cuando la luz atraviesa la piel."""
    e = float(np.clip(m[0] / 45, .55, 1.1)); x = (np.asarray(pc) - .5) * 2; return np.stack([m[0] + 12.5 * e * x - 1.5 * e * x ** 2, m[1] - 2.2 * x, m[2] + 1.6 * x], 1).astype(np.float32)
def tobillo(b, gira, planta, inv=0.):
    """Pie posible para una pierna que sube hacia b: el tobillo solo dobla en su plano (planta: grados de punta, de -15 a 50) y se inclina un poco hacia dentro (inv, hasta 30).
    gira: hacia dónde mira la espinilla, 0 al espectador y 90 al techo."""
    planta, inv = np.clip(planta, -15, 50), np.clip(inv, -10, 30); b = u(np.asarray(b, float)); z = u(np.array([0, 0, 1.]) - b * b[2]); y = np.cross(z, b); y = y * np.sign(y[1]); g, t, i = np.radians([gira, 90 + planta, inv]); f = z * np.cos(g) + y * np.sin(g)
    d = np.cos(t) * b + np.sin(t) * f; o = np.sin(t) * b - np.cos(t) * f; m = np.cross(o, d); m = m * np.sign(m[1]); return d, np.cos(i) * o - np.sin(i) * m, b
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
        if os.environ.get('SIGUE') and os.path.exists(f'{sal}/{n}.webp'): continue
        t0 = time.time(); L = t.get(g + ('t' if 'tumbado' in n else 'm' if 'montana' in n and '__' not in n else ''), t[g]); k = json.load(open(f[:-5] + '.json'))['k']; s.limpia = None
        if n.endswith('tumbado-vientre') and os.path.exists(f[:-13] + '.webp'):
            s.limpia = np.array(Image.open(f[:-13] + '.webp').convert('RGB')); m = n[:-8]
            if m in s.CINTURA: s.limpia = s.cintura(s.limpia, np.asarray(json.load(open(f[:-13] + '.json'))['k'], float)[:, :2] * 1024 / 480, m)
        if 'sentado' in n and getattr(s, 'de', '') != g:                          # las gemelas del grupo, con los pies ya tapados
            s.de, s.gem = g, {}; s.sit = s.asiento(en, g, L); K = lambda x: np.asarray(json.load(open(f'{en}/{x}.json'))['k'], float)[:, :2] * 1024 / 480; ks = K(g + '_sentado'); to = np.linalg.norm((ks[5] + ks[6] - ks[11] - ks[12]) / 2)
            for x in ('sentado__sentado-arriba_50', 'sentado-rezo', 'sentado-rodillas', 'sentado', 'sentado-vientre'):
                x = f'{g}_{x}'
                if not os.path.exists(f'{en}/{x}.webp') or np.abs(K(x)[[5, 6, 11, 12, 13, 14]] - ks[[5, 6, 11, 12, 13, 14]]).max() > .22 * to: continue
                gi = np.array(Image.open(f'{en}/{x}.webp').convert('RGB')); _, gp, _ = s.piel(gi, K(x)); gi = s.tapa(gi, K(x), gp); s.gem[x] = (gi, K(x))
        s.dice = ''; im = s(np.array(Image.open(f).convert('RGB')), k, n, L); im = s.calza(im, k, n, L) if '__' not in n and cual(n.split('_', 2)[2].split('-')[0]) in s.PIES else im; Image.fromarray(im).save(f'{sal}/{n}.webp', quality=94); print(n, round(L), round(time.time() - t0, 1), s.dice, flush=True)
