"""Limpia las guías planas antes de pintarlas en 3D: fuera la trenza, el cuadrito de ayuda y, en los ejercicios con barra, una barra recta con dos discos iguales (barra.py)."""
import numpy as np
from PIL import Image, ImageFilter as F
def _m(a, f): return np.asarray(Image.fromarray((a * 255).astype('uint8')).filter(f)) > 127
R = 34
def limpia(f):
    im = Image.open(f).convert('RGB').resize((512, 512), Image.LANCZOS); a = np.asarray(im).astype(int)
    if (a[20:70, 15:110].min(2) > 240).mean() > .3: im.paste(im.crop((130, 0, 260, 104)), (0, 0)); a = np.asarray(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    pelo = (abs(r - 106) < 34) & (abs(g - 66) < 30) & (abs(b - 52) < 32) & (r > g + 14) & (g >= b - 6)
    pelo = _m(_m(pelo, F.MaxFilter(3)), F.MinFilter(3))
    piel = (r > 205) & (r - b > 18) & (g > 150) & (b > 120)                 # la cabeza: donde más pelo y piel hay juntos; la trenza es el pelo que se aleja de ella
    d = np.asarray(Image.fromarray((np.where(pelo, 255, np.where(piel, 140, 0))).astype('uint8')).filter(F.GaussianBlur(17))).astype(float)
    cerca = np.asarray(Image.fromarray((pelo * 255).astype('uint8')).filter(F.GaussianBlur(17))).astype(float); d[cerca < 40] = 0
    y0, x0 = np.unravel_index(d.argmax(), d.shape); yy, xx = np.mgrid[:512, :512]; lejos = np.hypot(xx - x0, yy - y0) > R
    trenza = _m(pelo & lejos, F.MaxFilter(9)) & lejos; gordo = pelo & ~lejos
    out = a.copy()
    for y in np.unique(np.nonzero(trenza)[0]):                            # cada tramo se rellena con lo que hay a su lado (el de más atrás: el fondo)
        c = np.nonzero(trenza[y])[0]
        for t in np.split(c, np.nonzero(np.diff(c) > 1)[0] + 1):
            i, d = max(0, t[0] - 2), min(511, t[-1] + 2); fondo = lambda p: p[2] > p[0] + 8 and p[2] - p[1] > 30
            li, ld = a[y, i], a[y, d]; ld, li = (li, li) if fondo(li) and not fondo(ld) and not gordo[y, d] and len(t) < 0 else (ld, li)
            m = (t[0] + t[-1]) // 2; out[y, t[0]:m + 1] = li; out[y, m:t[-1] + 1] = ld
    return Image.fromarray(out.astype('uint8'))
if __name__ == '__main__':
    import sys
    limpia(sys.argv[1]).save(sys.argv[2])
