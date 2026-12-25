"""Una mano que sale mal en un fotograma suelto (dedo transparente, pulgar partido) se cambia por la misma mano, entera, del fotograma bueno más cercano, puesta donde toca; lo que asome de la mala se borra con lo de alrededor.
Uso: calca.py <toma.mp4> <salida.mp4> <x>,<y>,<lado> <malo>=<bueno> … [centro=<otro>,<otro>]   («centro»: la mano va en línea recta entre esos dos fotogramas; si no, donde estaba la mala)."""
import sys, subprocess, cv2, numpy as np
def lee(f):
    v, F = cv2.VideoCapture(f), []
    while True:
        o, x = v.read()
        if not o: return F
        F.append(x)
def piel(q):
    l = cv2.cvtColor(q.astype(np.float32) / 255, cv2.COLOR_BGR2Lab); return ((l[..., 1] > 5) & (l[..., 0] > 16)).astype(np.uint8)
def mano(q):
    m = cv2.morphologyEx(piel(q), cv2.MORPH_OPEN, np.ones((3, 3))); n, e, s, c = cv2.connectedComponentsWithStats(m); i = 1 + np.argmax(s[1:, 4]); m = (e == i).astype(np.uint8)
    k, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); return m, c[i]
def muneca(m):                                                                                                # el talón de la mano: lo que menos cambia de forma
    y, x = np.nonzero(m); k = y > np.percentile(y, 60); return np.array([x[k].mean(), y[k].mean()])
if __name__ == '__main__':
    F = lee(sys.argv[1]); H, W = F[0].shape[:2]; x, y, L = map(int, sys.argv[3].split(',')); G = [f.copy() for f in F]; R = str(round(cv2.VideoCapture(sys.argv[1]).get(cv2.CAP_PROP_FPS)) or 16); C = next((tuple(map(int, a[7:].split(','))) for a in sys.argv[4:] if a.startswith('centro=')), None); E = 2
    corta = lambda i: cv2.resize(F[i][y:y + L, x:x + L], (L * E, L * E), interpolation=cv2.INTER_CUBIC); P = {}
    pos = lambda i: P.setdefault(i, muneca(mano(corta(i))[0]))
    for a in sys.argv[4:]:
        if a.startswith('centro='): continue
        i, j = map(int, a.split('=')); s = (pos(C[0]) + (pos(C[1]) - pos(C[0])) * (i - C[0]) / (C[1] - C[0]) if C else pos(i)) - pos(j); q, d = corta(j), corta(i).astype(np.float32); m, _ = mano(q); m = cv2.dilate(m, np.ones((3, 3)))
        M = np.float32([[1, 0, s[0]], [0, 1, s[1]]]); w = lambda u: cv2.warpAffine(u, M, (L * E, L * E), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); a_ = cv2.GaussianBlur(w(m.astype(np.float32)), (0, 0), 1.4).clip(0, 1)
        resto = cv2.dilate(cv2.morphologyEx(piel(d.astype(np.uint8)), cv2.MORPH_OPEN, np.ones((2, 2))), np.ones((7, 7))) & (a_ < .5); n, e, st, c = cv2.connectedComponentsWithStats(resto.astype(np.uint8)); r = np.zeros_like(resto, np.uint8); h = cv2.dilate((a_ > .5).astype(np.uint8), np.ones((41, 41)))
        for k in range(1, n):
            if (h[e == k] > 0).any(): r[e == k] = 1
        lleno = np.where((a_ > .5) | (r > 0), 1, 0).astype(np.uint8); z = cv2.inpaint(d.astype(np.uint8), lleno, 7, cv2.INPAINT_TELEA).astype(np.float32); rs = cv2.GaussianBlur(r.astype(np.float32), (0, 0), 1.2)[..., None]; d = d * (1 - rs) + z * rs
        d = d * (1 - a_[..., None]) + w(q.astype(np.float32)) * a_[..., None]; G[i][y:y + L, x:x + L] = cv2.resize(np.clip(d, 0, 255).astype(np.uint8), (L, L), interpolation=cv2.INTER_AREA); print(i, 'con la mano de', j, 'movida', (s / E).round(1), 'resto', int(r.sum()))
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', R, '-i', '-', '-c:v', 'libx264', '-crf', '6', '-preset', 'slow', '-pix_fmt', 'yuv444p', sys.argv[2]], stdin=subprocess.PIPE)
    for f in G: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
