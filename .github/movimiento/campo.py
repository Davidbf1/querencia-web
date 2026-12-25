"""Un campo en el que la cámara se desliza de lado: lo cercano corre más que lo lejano. Se mide ese deslizamiento fila a fila, de un fotograma
al siguiente, y se deshace sin deformar nada: quedan el viento, las nubes y la luz. Lo que no está en ninguna zona (los montes) no se mueve.
campo.py <entrada.mp4> <salida.mp4> <último fotograma útil> '<json: [{"p":[[x,y]…],"b":9,"g":3}]>'  (g = grado en vertical)
El plano va y vuelve: 0 → último → 0, para que dure el doble con el deslizamiento de la mitad."""
import cv2, sys, json, subprocess, numpy as np
de, a, U, Z = sys.argv[1], sys.argv[2], int(sys.argv[3]), json.loads(sys.argv[4])
c = cv2.VideoCapture(de); F = [c.read()[1] for _ in range(U + 1)]; H, W = F[0].shape[:2]; R = U // 2
X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); G = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in F]
d = cv2.DISOpticalFlow_create(2); fl = lambda i, j: d.calc(G[i], G[j], None)
def base(x, y, g): u, v = (x - W / 2) / W, (y - H / 2) / H; return np.stack([v ** k for k in range(g + 1)] + [u * v ** k for k in range(min(g, 2))], -1)
def ajusta(f, m, g):
    y, x = np.where(m > 200); s = slice(None, None, 37); B = base(x[s].astype(np.float32), y[s].astype(np.float32), g); q = f[y[s], x[s]]; w = np.ones(len(q))
    for _ in range(8):
        C = np.linalg.lstsq(B * w[:, None], q * w[:, None], rcond=None)[0]; e = np.linalg.norm(q - B @ C, axis=1); w = np.sqrt(1 / np.maximum(e, .3))
    return C
S = [F[R].astype(np.float32) for _ in F]
for z in Z:
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(z['p'])], 255); g = z.get('g', 3); M = cv2.GaussianBlur(m, (0, 0), z.get('b', 9)).astype(np.float32)[..., None] / 255
    for paso in (1, -1):
        px, py = X.copy(), Y.copy(); t = R
        while True:
            if t != R or paso == 1:
                b = np.clip(np.minimum(np.minimum(px, W - 1 - px), np.minimum(py, H - 1 - py)) / 26, 0, 1) if t != R else np.ones((H, W), np.float32)
                b[np.hypot(px - X, py - Y) < .6] = 1; k = M * b[..., None]
                S[t] = S[t] * (1 - k) + cv2.remap(F[t], px, py, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE) * k
            n = t + paso
            if not 0 <= n <= U: break
            C = ajusta(fl(t, n), m, g); q = base(px, py, g) @ C; px, py = (px + q[..., 0]).astype(np.float32), (py + q[..., 1]).astype(np.float32); t = n
o = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(c.get(5)), '-i', '-', '-c:v', 'libx264', '-crf', '13', '-pix_fmt', 'yuv420p', a], stdin=subprocess.PIPE)
for t in list(range(U + 1)) + list(range(U - 1, 0, -1)): o.stdin.write(S[t].clip(0, 255).astype(np.uint8).tobytes())
o.stdin.close(); o.wait()
