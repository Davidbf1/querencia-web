# Manos y pies humanos de verdad (modelo abierto CC0 de MakeHuman) puestos en la postura exacta que hace falta.
# Ejes de cámara: x a la derecha de la imagen, y hacia arriba, z hacia quien mira. La mano izquierda es la derecha en espejo.
import os, numpy as np, cv2
from scipy.sparse import csr_matrix
A = os.path.dirname(os.path.abspath(__file__)); u = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v))
def gira(eje, g):
    x, y, z = u(eje); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); a = np.radians(g); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def lleva(a, b):
    a, b = u(a), u(b); v = np.cross(a, b); s = np.linalg.norm(v); return np.eye(3) if s < 1e-7 else gira(v, np.degrees(np.arctan2(s, a @ b)))
def marco(a, d): a = u(a); d = u(d - a * (d @ a)); return np.stack([a, d, np.cross(a, d)], 1)
def subdivide(f, n):
    """Catmull-Clark: devuelve la matriz que pasa de los puntos de la malla a los de la malla fina, y sus caras."""
    E = {}; q = []
    for a in f:
        for i in range(4):
            e = (min(a[i], a[(i + 1) % 4]), max(a[i], a[(i + 1) % 4]))
            if e[0] != e[1]: E.setdefault(e, []).append(len(q))
        q.append(a)
    ne = {e: n + len(f) + i for i, e in enumerate(E)}; R, C, X = [], [], []
    def pon(r, d):
        for c, x in d.items(): R.append(r); C.append(c); X.append(x)
    cara = []
    for i, a in enumerate(f): s = list(dict.fromkeys(a)); d = {int(c): 1 / len(s) for c in s}; cara.append(d); pon(n + i, d)
    borde = {}; vec = {}; cv = {}
    for (a, b), c in E.items():
        d = {}
        if len(c) == 2:
            for k in (a, b): d[k] = d.get(k, 0) + .25
            for k in c:
                for g, x in cara[k].items(): d[g] = d.get(g, 0) + x / 4
        else: d = {a: .5, b: .5}; borde.setdefault(a, []).append(b); borde.setdefault(b, []).append(a)
        pon(ne[a, b], d); vec.setdefault(a, set()).add(b); vec.setdefault(b, set()).add(a)
    for i, a in enumerate(f):
        for v in set(a): cv.setdefault(int(v), []).append(i)
    for v in range(n):
        if v in borde: d = {v: .75}; [d.__setitem__(b, d.get(b, 0) + .25 / len(borde[v])) for b in borde[v]]
        elif v not in cv: d = {v: 1.}
        else:
            m = len(cv[v]); d = {v: (m - 2) / m}
            for b in vec[v]: d[b] = d.get(b, 0) + 1 / m ** 2
            for c in cv[v]:
                for g, x in cara[c].items(): d[g] = d.get(g, 0) + x / m ** 2
        pon(v, d)
    F = []
    for i, a in enumerate(f):
        for j in range(4):
            p, s, t = a[j - 1], a[j], a[(j + 1) % 4]
            if s == t: continue
            e1 = ne.get((min(p, s), max(p, s))); e2 = ne[min(s, t), max(s, t)]
            if e1 is None: p = a[j - 2]; e1 = ne[min(p, s), max(p, s)]
            F.append((s, e2, n + i, e1))
    N = n + len(f) + len(E); return csr_matrix((X, (R, C)), (N, n)), np.array(F)
class Pieza:
    def __init__(self, nombre, veces=2):
        d = np.load(f'{A}/{nombre}.npz'); self.v, self.w, self.h, self.t, self.p, self.b = d['v'].astype(float), d['w'], d['h'], d['t'], d['p'], [x[:-2] for x in d['b']]; self.i = {b: i for i, b in enumerate(self.b)}
        f = d['f']; n = len(self.v); M = None
        for _ in range(veces): m, f = subdivide(f, n); M = m if M is None else m @ M; n = m.shape[0]
        self.M, self.f = M, np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); self.pesos = M @ self.w
class Mano(Pieza):
    def __init__(self, veces=2):
        super().__init__('mano', veces); H = lambda b: self.h[self.i[b]]; self.o = H('wrist'); self.largo = np.linalg.norm(self.t[self.i['finger3-3']] - self.o)
        self.dedos = u(H('finger3-1') - self.o); r = H('finger2-1') - H('finger5-1'); self.radial = u(r - self.dedos * (r @ self.dedos)); self.dorso = np.cross(self.dedos, self.radial); self.dorso *= -1 if DORSO_AL_REVES else 1
        self.brazo = u(self.o - H('lowerarm01'))
    def pon(self, g, dedos, dorso, brazo=None):
        """g: gesto en grados → {'2': (abre, nudillo, media, punta), …, 'pulgar': (opone, junta, nudillo, punta)}; positivo = cierra hacia la palma."""
        P = -self.dorso; L = {i: np.eye(3) for i in range(len(self.b))}
        for f in '2345':
            a, *c = g[f]
            for j, x in enumerate(c, 1):
                i = self.i[f'finger{f}-{j}']; d = u(self.t[i] - self.h[i]); L[i] = gira(np.cross(d, P), x) @ (gira(self.dorso, a) if j == 1 else np.eye(3))      # a>0: hacia un lado; se corrige con el signo del gesto
        o, a, m, q = g['pulgar']; i1, i2, i3 = (self.i[f'finger1-{j}'] for j in (1, 2, 3)); d1 = u(self.t[i1] - self.h[i1]); L[i1] = gira(np.cross(d1, P), o) @ gira(np.cross(d1, self.dedos), a); cr = u(-self.radial * .8 + P * .6)
        for i, x in ((i2, m), (i3, q)): d = u(self.t[i] - self.h[i]); L[i] = gira(np.cross(d, cr), x)
        Rm = marco(np.asarray(dedos, float), np.asarray(dorso, float)) @ marco(self.dedos, self.dorso).T; Rb = lleva(Rm @ self.brazo, brazo) @ Rm if brazo is not None else Rm
        G = {}; w = self.i['wrist']
        for i, b in enumerate(self.b):
            if b == 'wrist': G[i] = (Rm, -Rm @ self.o)
            elif b.startswith('lowerarm'): G[i] = (Rb, -Rb @ self.o)
            else: R0, t0 = G[self.p[i]]; R = R0 @ L[i]; G[i] = (R, R0 @ self.h[i] + t0 - R @ self.h[i])
        v = sum(self.w[:, i:i + 1] * (self.v @ R.T + t) for i, (R, t) in G.items()); self.puntas = {f: G[self.i[f'finger{f}-3']][0] @ self.t[self.i[f'finger{f}-3']] + G[self.i[f'finger{f}-3']][1] for f in '12345'}
        return self.M @ v / self.largo                                          # la muñeca en el origen y la mano mide 1
DORSO_AL_REVES = False
def normales(v, f): n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); N = np.stack([sum(np.bincount(f[:, i], n[:, j], len(v)) for i in range(3)) for j in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
try: from numba import njit
except ImportError: njit = lambda **k: (lambda f: f)
@njit(cache=True, fastmath=False)
def _pinta(P, f, at, Z, I, B, q):
    T = Z.shape[0]; na = at.shape[1]
    for i in range(len(f)):
        i0, i1, i2 = f[i, 0], f[i, 1], f[i, 2]; ax, ay, az = P[i0, 0], P[i0, 1], P[i0, 2]; bx, by, bz = P[i1, 0], P[i1, 1], P[i1, 2]; cx, cy, cz = P[i2, 0], P[i2, 1], P[i2, 2]; ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(ar) <= 1e-9: continue
        x0 = max(int(np.floor(min(ax, bx, cx))), 0); y0 = max(int(np.floor(min(ay, by, cy))), 0); x1 = min(int(np.ceil(max(ax, bx, cx))) + 1, T); y1 = min(int(np.ceil(max(ay, by, cy))) + 1, T)
        for y in range(y0, y1):
            Y = y + .5
            for x in range(x0, x1):
                X = x + .5; l1 = ((X - ax) * (cy - ay) - (Y - ay) * (cx - ax)) / ar; l2 = ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) / ar; l0 = 1 - l1 - l2
                if l0 < -1e-6 or l1 < -1e-6 or l2 < -1e-6: continue
                z = l0 * az + l1 * bz + l2 * cz
                if z > Z[y, x]:
                    Z[y, x] = z; I[y, x] = q
                    for j in range(na): B[y, x, j] = l0 * at[i0, j] + l1 * at[i1, j] + l2 * at[i2, j]
def traza(piezas, T):
    """piezas: [(v en píxeles con y hacia abajo y z hacia quien mira, f, atributos)] → profundidad, normal, atributos y pieza de cada píxel."""
    Z = np.full((T, T), -1e9); I = np.full((T, T), -1, np.int64); na = max(p[2].shape[1] for p in piezas); B = np.zeros((T, T, 3 + na))
    for q, (v, f, at) in enumerate(piezas): v = np.ascontiguousarray(v, float); f = np.ascontiguousarray(f, np.int64); _pinta(v, f, np.ascontiguousarray(np.hstack([normales(v * [1, -1, 1], f), at, np.zeros((len(v), na - at.shape[1]))]), float), Z, I, B, q)
    return Z, I, B
