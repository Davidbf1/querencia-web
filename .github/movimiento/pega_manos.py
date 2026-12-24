"""Vuelve a poner en la toma el repaso de las manos hecho en grande (mueve.py con «de» y «fuerza» sobre un recuadro pequeño), con el borde fundido y la luz igualada.
Uso: python pega_manos.py <salida.mp4> <toma suave.mp4> <repaso.mp4> <x0,y0,lado del repaso> [x0,y0,lado de la toma = 254,392,512]"""
import cv2, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from alisa import graba, lee
sal, a, b = sys.argv[1:4]; x, y, l = map(int, sys.argv[4].split(',')); X, Y, L = map(int, (sys.argv[5] if len(sys.argv) > 5 else '254,392,512').split(','))
A, B = lee(a), lee(b); T = A[0].shape[0]; k = T / L; assert len(A) == len(B), (len(A), len(B)); w = round(l * k); px, py = round((x - X) * k), round((y - Y) * k)
m = np.zeros((w, w), np.float32); r = round(w * .07); m[r:-r, r:-r] = 1; m = cv2.GaussianBlur(m, (0, 0), r / 2.2)[..., None]; R = []
for f, g in zip(A, B):
    g = cv2.resize(g, (w, w), interpolation=cv2.INTER_AREA); c = f[py:py + w, px:px + w]; g = g + cv2.GaussianBlur(c - g, (0, 0), w * .12); o = f.copy(); o[py:py + w, px:px + w] = c * (1 - m) + g * m; R.append(np.clip(o, 0, 255))
graba(R, sal, crf='4'); print(sal, len(R), R[0].shape)
