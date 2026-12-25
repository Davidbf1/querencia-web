"""Pone en la guía una barra de verdad: recta, centrada en las manos y con un disco igual a cada lado. barra.py <guia> <salida> [ángulo] [medio largo]"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter as F
from math import cos, sin, radians, hypot
PIEL = '#f3cdb6'
def barra(f, s, ang=-20, largo=62, r=33, detras=0):
    k = 2; im = Image.open(f).convert('RGB').resize((512, 512), Image.LANCZOS); a = np.asarray(im).astype(int)
    m = a.max(2) < 52; b = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(F.BoxBlur(20))).astype(float)
    y, x = np.unravel_index(b.argmax(), b.shape); yy, xx = np.mgrid[:512, :512]; dist = np.hypot(xx - x, yy - y)
    # el cuadrito blanco de ayuda (dónde van las manos) fuera de la guía
    if (a[20:70, 15:110].min(2) > 240).mean() > .3: im.paste(im.crop((130, 0, 260, 104)), (0, 0)); a = np.asarray(im).astype(int)
    h = dist < 28.5; lim = a.copy()
    for i in np.unique(np.nonzero(h)[0]):                                # el disco se borra con lo que hay justo a cada lado
        c = np.nonzero(h[i])[0]; iz, de = a[i, max(0, c[0] - 2)], a[i, min(511, c[-1] + 2)]; mit = (c[0] + c[-1]) // 2
        lim[i, c[0]:mit + 1] = iz; lim[i, mit:c[-1] + 1] = de
    anillo = (dist > 28) & (dist < 33); piel = anillo & (a[..., 0] > 205) & (a[..., 0] - a[..., 2] > 18) & (a[..., 1] > 150)
    im = Image.fromarray(lim.astype('uint8')).resize((512 * k, 512 * k), Image.LANCZOS); d = ImageDraw.Draw(im)
    ux, uy = cos(radians(ang)), sin(radians(ang)); P = lambda t: ((x + ux * t) * k, (y + uy * t) * k)
    pts = np.argwhere(piel); manos = [-15, 15]
    if len(pts) and not detras:                                                         # los antebrazos llegan hasta la barra
        q = pts[pts[:, 1].argsort()]; g = [q[:max(1, len(q) // 2)].mean(0), q[len(q) // 2:].mean(0)]
        for t, (py, px) in zip(manos, g): d.line([(px * k, py * k), P(t)], fill=PIEL, width=13 * k)
    def disco(t, e):                                                     # visto de tres cuartos: casi redondo, con su canto; el de cerca, más grande
        X, Y = P(t); A, B, g = r * .74 * e * k, r * e * k, 7 * e * k
        d.ellipse([X + ux * g - A, Y + uy * g - B, X + ux * g + A, Y + uy * g + B], fill='#0d0d13'); d.ellipse([X - A, Y - B, X + A, Y + B], fill='#24242e', outline='#6a6a78', width=2 * k); d.ellipse([X - A * .2, Y - B * .2, X + A * .2, Y + B * .2], fill='#b9bdc7')
    limpio = im.copy(); disco(largo, .84); d.line([P(-largo), P(largo - 3)], fill='#d3d6dd', width=5 * k)
    if detras:                                                             # sentadilla: la barra pasa por detrás del cuello, así que la figura queda delante
        l = np.asarray(limpio).astype(int); fig = ~((l[..., 2] > l[..., 0] + 15) & (l[..., 2] - l[..., 1] > 40)); im.paste(limpio, (0, 0), Image.fromarray((fig * 255).astype('uint8')))
    disco(-largo, 1.06); d.line([P(-largo - 13), P(-largo)], fill='#d3d6dd', width=5 * k)
    for t in ([] if detras else manos): X, Y = P(t); d.rounded_rectangle([X - 9 * k, Y - 8 * k, X + 9 * k, Y + 8 * k], 5 * k, fill=PIEL, outline='#c79a84', width=k)
    im.resize((768, 768), Image.LANCZOS).save(s); return int(x), int(y), len(pts)
if __name__ == '__main__': print(barra(sys.argv[1], sys.argv[2], *[float(v) for v in sys.argv[3:]]))
