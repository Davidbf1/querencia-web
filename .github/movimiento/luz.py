"""Luz constante en una toma larga: el modelo de vídeo aclara y oscurece la escena por bloques de 4 fotogramas (hasta un 7 %) y al cambiar la velocidad
eso se ve como un parpadeo. Se ajusta cada fotograma con lo que NO se mueve (el fondo), a zonas grandes, para que vaya del primero al último sin saltos.
Uso: python luz.py <salida.mp4> <vídeo.mp4>"""
import cv2, os, sys, numpy as np
def quieto(F):
    """Dónde no se mueve nada en toda la toma: el borde de lo que cambia, sin contar la luz."""
    G = np.stack([cv2.GaussianBlur(cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 2) for f in F])
    D = np.stack([g - cv2.GaussianBlur(g, (0, 0), 24) for g in G]); m = (D.max(0) - D.min(0)) < 7; return cv2.erode(m.astype(np.uint8), np.ones((5, 5))).astype(np.float32)
def iguala(F, sigma=60):
    m = quieto(F); n = len(F) - 1; ini, fin = F[0], F[-1]; w = cv2.GaussianBlur(m, (0, 0), sigma) + 1e-3; S = []
    for i, f in enumerate(F):
        ref = ini + (fin - ini) * (i / n); d = np.stack([cv2.GaussianBlur((ref[..., c] - f[..., c]) * m, (0, 0), sigma) / w for c in range(3)], -1); S.append(np.clip(f + d, 0, 255))
    return S, m.mean()
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from alisa import graba, lee
    F = lee(sys.argv[2]); S, q = iguala(F); graba(S, sys.argv[1], crf='4'); b = lambda X: ' '.join(f'{x.mean():.1f}' for x in X[::8]); print('quieto', round(float(q), 2), '\nantes  ', b(F), '\ndespués', b(S))
