"""La mano buena de un lado, en espejo, sobre el brazo del otro lado: sigue su muñeca y su giro, con su luz.
gemela.py <mano buena.mp4> <brazo.mp4> <salida.mp4> <desde> <hasta>   [<malo desde>-<malo hasta>]   (recortes simétricos y del mismo tamaño; fuera de desde..hasta, el brazo se queda igual;
el tramo malo de la mano buena se rehace entre sus dos vecinos limpios con RIFE)"""
import cv2, numpy as np, os, sys, subprocess

def lee(p):
    v = cv2.VideoCapture(p); F = []
    while True:
        o, x = v.read()
        if not o: return F
        F.append(x)

def piel(x, quieto=None):                         # la mano: rosada y móvil; la flor, anaranjada y quieta; la tela, verde
    l = cv2.cvtColor(cv2.GaussianBlur(x, (0, 0), .8), cv2.COLOR_BGR2LAB).astype(np.float32); a, b = l[..., 1] - 128, l[..., 2] - 128
    m = ((a > 5) & (b < a * 1.5 + 5) & (l[..., 0] > 30))
    if quieto is not None: m &= np.abs(cv2.GaussianBlur(x, (0, 0), 1).astype(np.float32) - quieto).max(2) > 16
    m = m.astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, e, s, _ = cv2.connectedComponentsWithStats(m)
    m = (e == 1 + int(np.argmax(s[1:, 4]))).astype(np.uint8); hueco = cv2.connectedComponentsWithStats(1 - m, connectivity=4)      # solo se rellenan agujeros pequeños, no el aire entre dedos
    for k in range(1, hueco[0]):
        if hueco[2][k, 4] < 90: m[hueco[1] == k] = 1
    return m

def muneca(m):
    """Centro de la muñeca y hacia dónde apuntan los dedos, por el eje de la propia mano."""
    ys, xs = np.nonzero(m); P = np.stack([xs, ys], 1).astype(np.float64); c = P.mean(0); v = np.linalg.svd(P[::7] - c, full_matrices=False)[2][0]; v = v * np.sign(v[0] - .6 * v[1]); t = (P - c) @ v; q = P[t < np.percentile(t, 14)]; return m, q.mean(0), np.arctan2(v[1], v[0])

def sin_mano(F):
    t = np.stack([cv2.dilate(piel(x), np.ones((19, 19), np.uint8)) for x in F]); V = np.stack([cv2.GaussianBlur(x, (0, 0), .01) if 0 else x for x in F]).astype(np.float32); V[t > 0] = np.nan; return np.nanmedian(V, 0)

A, B = [x[:, ::-1].copy() for x in lee(sys.argv[1])], lee(sys.argv[2]); d, h = int(sys.argv[4]), int(sys.argv[5]); I = range(d, h + 1)
fa = sin_mano(A); fa = np.where(np.isnan(fa), 0, fa); fondo = sin_mano(B); a = {i: muneca(piel(A[i], cv2.GaussianBlur(fa.astype(np.float32), (0, 0), 1))) for i in I}; b = {i: muneca(piel(B[i])) for i in I}; print('giro', [round(float(np.degrees(b[i][2] - a[i][2])), 1) for i in I]); print('mueve', [tuple(np.round(b[i][1] - a[i][1]).astype(int).tolist()) for i in I])
def suave(v): v = np.array(v, np.float64); q = np.pad(v, [(3, 3)] + [(0, 0)] * (v.ndim - 1), mode='edge'); k = np.array([1, 2, 3, 4, 3, 2, 1]) / 16; return np.stack([(q[j:j + 7].T * k).T.sum(0) for j in range(len(v))])
G = np.clip(suave([b[i][2] - a[i][2] for i in I]), -.25, .25); D = suave([b[i][1] - a[i][1] for i in I])
med = lambda F, K: np.median(F[h][cv2.erode(K[h][0], np.ones((7, 7), np.uint8)) > 0], 0); luz = np.clip(med(B, b) / med(A, a), .7, 1.4); print('luz', luz.round(2)); tela = lambda x: (cv2.cvtColor(cv2.GaussianBlur(x, (0, 0), 1.5), cv2.COLOR_BGR2LAB).astype(np.float32) @ np.array([[0, 0], [0, 1], [1, 0]], np.float32) - 128 > [8, -999]).all(2).astype(np.uint8)
sal = [x.copy() for x in B]
O = np.array([150., 300.]); LISO = np.array([70, 88, 78], np.float32); Q = {}
def gira(x, w, g, z, bor=0): M = cv2.getRotationMatrix2D(tuple(map(float, w)), -np.degrees(g), 1); M[:, 2] += np.asarray(z) - w; return cv2.warpAffine(x, M, x.shape[1::-1], flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE if bor else cv2.BORDER_CONSTANT)
W_ = suave([a[i][1] for i in I]); T_ = suave([a[i][2] for i in I])
for j, i in enumerate(I):      # cada mano, suelta sobre fondo liso, con la muñeca siempre en el mismo sitio y los dedos hacia la derecha
    k = cv2.GaussianBlur(a[i][0].astype(np.float32), (0, 0), 1); k = np.clip(k * 1.7 - .55, 0, 1); d_ = cv2.inpaint(A[i], (cv2.dilate(a[i][0], np.ones((9, 9), np.uint8)) & (1 - cv2.erode(a[i][0], np.ones((3, 3), np.uint8)))).astype(np.uint8), 3, cv2.INPAINT_TELEA).astype(np.float32); Q[i] = (gira(d_ * k[..., None] + LISO * (1 - k[..., None]), a[i][1], -T_[j], O, 1), gira(k, a[i][1], -T_[j], O))
if len(sys.argv) > 6:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'profes')); from clips import rife; m0, m1 = map(int, sys.argv[6].split('-')); g = lambda x: cv2.resize(np.clip(x, 0, 255).astype(np.uint8), (512, 512), interpolation=3)
    for i in range(m0, m1 + 1):
        t = (i - m0 + 1) / (m1 - m0 + 2); u, v = Q[m0 - 1], Q[m1 + 1]; al = lambda z: np.repeat((z * 255)[..., None], 3, 2)
        Q[i] = (cv2.resize(rife(g(u[0]), g(v[0]), t), A[0].shape[1::-1], interpolation=cv2.INTER_AREA).astype(np.float32), cv2.resize(rife(g(al(u[1])), g(al(v[1])), t), A[0].shape[1::-1], interpolation=cv2.INTER_AREA)[..., 0].astype(np.float32) / 255)
for j, i in enumerate(I):
    x = B[i].astype(np.float32); m, w, _ = a[i]; mb = b[i][0]
    q = cv2.dilate(mb, np.ones((21, 21), np.uint8)); t = tela(B[i]); q = q * (1 - cv2.erode(t, np.ones((3, 3), np.uint8)) * (np.arange(x.shape[1]) < b[i][1][0] + 6)); f = np.where(np.isnan(fondo), x, fondo); q = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.2)[..., None]; limpio = x * (1 - q) + f * q      # se borra la mano mala
    c, k = Q[i]; g, z = T_[j] + G[j], W_[j] + D[j] - 4 * np.array([np.cos(T_[j] + G[j]), np.sin(T_[j] + G[j])]); y = gira(c * luz.astype(np.float32), O, g, z, 1); k = np.clip(gira(k, O, g, z), 0, 1)[..., None]      # al otro brazo, con su luz
    sal[i] = np.clip(limpio * (1 - k) + y * k, 0, 255).astype(np.uint8)
H, W = B[0].shape[:2]; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '16', '-i', '-', '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', sys.argv[3]], stdin=subprocess.PIPE); [p.stdin.write(x.tobytes()) for x in sal]; p.stdin.close(); p.wait()
