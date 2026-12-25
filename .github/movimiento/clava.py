"""Clava la cámara de un plano: todo queda como en el primer fotograma y solo se mueve lo que está dentro de las zonas dadas
(cristales, llama, jardín). El deslizamiento lento de la cámara se mide y se deshace; se conserva el movimiento propio.
Uso: clava.py <entrada.mp4> <salida.mp4> '<json: [{"p":[[x,y]…],"q":[[x,y]…],"s":60}]>' [último]
p = zona, q = hueco que no se mueve, s = suavidad; "h":[x0,y0,x1,y1] = zona plana (una ventana): se endereza con su marco, sin curvarlo.
«último»: todo se clava al último fotograma (cuando la cámara se acerca, para que no falte imagen en los bordes)."""
import cv2, sys, json, subprocess, numpy as np
de, a, zonas = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
c = cv2.VideoCapture(de); F = []
while True:
    k, i = c.read()
    if not k: break
    F.append(i)
R0 = F[-1] if len(sys.argv) > 4 else F[0]
H, W = F[0].shape[:2]; X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
gris = lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY)
M = []
for z in zonas:
    m = np.zeros((H, W), np.uint8)
    for p in (z['p'] if isinstance(z['p'][0][0], list) else [z['p']]): cv2.fillPoly(m, [np.int32(p)], 255)
    for q in z.get('q', []): cv2.fillPoly(m, [np.int32(q)], 0)
    M.append((cv2.GaussianBlur(m, (0, 0), z.get('b', 1.6)).astype(np.float32)[..., None] / 255, z.get('s', 60), z.get('h'), m))
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); fl = None
o = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(c.get(5)), '-i', '-', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', a], stdin=subprocess.PIPE)
ref = gris(R0); sift = cv2.SIFT_create(3000, contrastThreshold=.012); PL = {}
for n, (_, _, h, m) in enumerate(M):
    if h:   # puntos del marco, no del cristal, donde corre el agua
        k = np.zeros((H, W), np.uint8); k[h[1]:h[3], h[0]:h[2]] = 255; k[cv2.erode(m, np.ones((9, 9))) > 0] = 0; PL[n] = sift.detectAndCompute(ref, k)
def plana(n, i):
    k0, d0 = PL[n]; k1, d1 = sift.detectAndCompute(gris(i), None)
    b = [p for p, q in cv2.BFMatcher().knnMatch(d0, d1, k=2) if p.distance < .75 * q.distance]
    T, v = cv2.findHomography(np.float32([k0[p.queryIdx].pt for p in b]), np.float32([k1[p.trainIdx].pt for p in b]), cv2.RANSAC, 2)
    return T, int(v.sum())
# la suavidad en el tiempo quita el temblor de medir cada fotograma por separado
HS = {n: cv2.GaussianBlur(np.float64([(lambda t: (t[0] / t[0][2, 2]).ravel())(plana(n, i)) for i in F]), (1, 0), sigmaX=.01, sigmaY=2.5, borderType=cv2.BORDER_REPLICATE) for n in PL}
for t, i in enumerate(F):
    fl = dis.calc(ref, gris(i), fl if fl is None else fl.copy()); r = R0.astype(np.float32)
    for n, (m, s, h, _) in enumerate(M):
        if h:
            v = cv2.warpPerspective(i, HS[n][t].reshape(3, 3), (W, H), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT); r = r * (1 - m) + v * m; continue
        g = cv2.GaussianBlur(cv2.medianBlur(fl, 5), (0, 0), s)
        v = cv2.remap(i, X + g[..., 0], Y + g[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        # donde la cámara dejó algo fuera de cuadro no se inventa nada: queda la lámina quieta
        x, y = X + g[..., 0], Y + g[..., 1]; d = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y))
        d = np.where(np.hypot(g[..., 0], g[..., 1]) < .7, 99, d); k = m * np.clip(d / 14, 0, 1)[..., None]
        r = r * (1 - k) + v * k
    o.stdin.write(r.clip(0, 255).astype(np.uint8).tobytes())
o.stdin.close(); o.wait()
