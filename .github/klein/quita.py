"""quita.py <entrada> <salida> "x,y x,y ..." "x,y x,y": tapa una zona (el trozo de pie que sobra entre las piernas) mezclando los colores de los puntos de sombra que se den."""
import sys, cv2, numpy as np
def tapa(im, pol, pts, borde=.8):
    h, w = im.shape[:2]; P = np.array(pol, np.int32); m = np.zeros((h * 4, w * 4), np.uint8); cv2.fillPoly(m, [P * 4], 255, cv2.LINE_AA); a = cv2.GaussianBlur(cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA), (0, 0), borde)[..., None] / 255.
    y, x = np.mgrid[0:h, 0:w]; W = np.zeros((h, w, 1)); C = np.zeros((h, w, 3))
    for px, py in pts: k = 1 / ((x - px) ** 2 + (y - py) ** 2 + 30.)[..., None]; C += k * im[py - 2:py + 3, px - 2:px + 3].reshape(-1, 3).mean(0); W += k
    r = np.random.default_rng(1).normal(0, 1.2, (h, w, 1)); return np.clip(im * (1 - a) + (C / W + r) * a, 0, 255).astype(np.uint8)
if __name__ == '__main__':
    z = lambda s: [[int(v) for v in p.split(',')] for p in s.split()]
    cv2.imwrite(sys.argv[2], tapa(cv2.imread(sys.argv[1]), z(sys.argv[3]), z(sys.argv[4])), [cv2.IMWRITE_WEBP_QUALITY, 96])
