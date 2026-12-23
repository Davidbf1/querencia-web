"""monta.py <base 1024> <recorte arreglado> <salida> [x0 y0 x1 y1]: devuelve el recorte (piernas) a su sitio con borde difuminado; si el pintor lo movió algo, lo recoloca."""
import sys, cv2, numpy as np
def monta(b, r, c=(192, 480, 832, 992), pie=30):
    b = cv2.resize(b, (1024, round(1024 * b.shape[0] / b.shape[1])), interpolation=cv2.INTER_LANCZOS4) if b.shape[1] != 1024 else b; x0, y0, x1, y1 = c; r = cv2.resize(r, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA); t = b[y0:y1, x0:x1]
    g = lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32); M = np.eye(2, 3, dtype=np.float32); m = np.zeros(t.shape[:2], np.uint8); m[: (y1 - y0) // 2] = 255
    try: s, M = cv2.findTransformECC(g(t), g(r), M, cv2.MOTION_EUCLIDEAN, (3, 200, 1e-6), m, 5)
    except cv2.error: s = 0
    r = cv2.warpAffine(r, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    a = np.zeros(t.shape[:2], np.float32); a[pie:-pie, pie:-pie] = 1; a = cv2.GaussianBlur(a, (0, 0), pie / 2.2)[..., None]; o = b.copy(); o[y0:y1, x0:x1] = (t * (1 - a) + r * a).astype(np.uint8); return o, s, M
if __name__ == '__main__':
    o, s, M = monta(cv2.imread(sys.argv[1]), cv2.imread(sys.argv[2]), *([tuple(map(int, sys.argv[4:8]))] if len(sys.argv) > 7 else [])); print(round(s, 3), M.round(3).tolist()); cv2.imwrite(sys.argv[3], o, [cv2.IMWRITE_WEBP_QUALITY, 96])
