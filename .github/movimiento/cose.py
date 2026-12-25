"""Cose en una toma los tramos rehechos de cerca: donde una mano salió mal se pone el tramo nuevo, con el borde difuminado y la luz igualada con lo de alrededor.
Uso: cose.py <toma.mp4> <salida.mp4> <tramo.mp4>:<x>,<y>,<lado>:<desde>:<hasta> …   («desde» y «hasta», los fotogramas de la toma donde empieza y acaba el tramo; si el tramo trae menos fotogramas, la toma se acorta ahí)."""
import sys, subprocess, cv2, numpy as np
def lee(f):
    v, F = cv2.VideoCapture(f), []
    while True:
        o, x = v.read()
        if not o: return F
        F.append(x)
F = lee(sys.argv[1]); H, W = F[0].shape[:2]; T = []
for q in sys.argv[3:]: f, c, a, b = q.rsplit(':', 3); T.append((lee(f), *map(int, c.split(',')), int(a), int(b)))
for g, x, y, L, a, b in sorted(T, key=lambda t: -t[4]):                                                       # de atrás adelante, para que los cortes no muevan lo que falta
    n = len(g)
    if n != b - a + 1 and not any(t[4] == a and len(t[0]) == b - a + 1 for t in T if t[0] is not g):          # la toma se acorta: lo de fuera del recuadro, repartido
        q = np.linspace(a, b, n).round().astype(int); F = F[:a] + [F[k].copy() for k in q] + F[b + 1:]
    r = 26; m = np.zeros((L, L), np.float32); m[(0 if y == 0 else r // 2):(L if y + L >= H else L - r // 2), (0 if x == 0 else r // 2):(L if x + L >= W else L - r // 2)] = 1; m = cv2.GaussianBlur(cv2.copyMakeBorder(m, r, r, r, r, cv2.BORDER_REPLICATE), (0, 0), r / 4)[r:-r, r:-r, None]
    aro = (m[..., 0] > .02) & (m[..., 0] < .9)
    for i in range(n):
        d = F[a + i][y:y + L, x:x + L].astype(np.float32); z = cv2.resize(g[i], (L, L), interpolation=cv2.INTER_AREA).astype(np.float32); z += np.median((d - z)[aro], 0); F[a + i] = F[a + i].copy(); F[a + i][y:y + L, x:x + L] = np.clip(d * (1 - m) + z * m, 0, 255).astype(np.uint8)
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '16', '-i', '-', '-c:v', 'libx264', '-crf', '8', '-preset', 'slow', '-pix_fmt', 'yuv444p', sys.argv[2]], stdin=subprocess.PIPE)
for f in F: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print(len(F), 'fotogramas')
