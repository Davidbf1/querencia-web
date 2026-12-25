"""Láminas que cobran vida por dentro, sin que el pintor pueda colar nada: viento en hojas y telas, agua, vapor y nubes que fluyen, llamas que tiemblan y alumbran, cosas que flotan, sombras de hojas y polvo en la luz.
Se busca en la lámina cada cosa que nombra su orden de movimiento (CLIPSeg) y se mueve solo eso; la cámara la pone monta.plano por encima. Todo sale de la propia lámina, a tamaño completo y sin repetirse a la vista.
v = Viva(imagen BGR, orden); v(t) da el fotograma del segundo t."""
import os, re, cv2, numpy as np
CLASES = dict(                                                                                                                      # palabra de la orden → efecto
 hoja=r'lea(?:f|ves)|grass|flowers?|tulips?|geraniums?|branches|trees?|plants?|ferns?|petals|wheat|sunflowers?|pine|mint|dandelion|bushes|vines?|ivy|reeds',
 tela=r'curtains?|flags?|sails?|fabric|blankets?|umbrellas?|ribbons?|kite|sheets?|tablecloth',
 agua=r'waves?|sea|lake|river|pond|water|ocean|stream',
 llama=r'flames?|candles?|fire|lamps?|lanterns?|torch|bulbs?|fireplace',
 humo=r'steam|smoke|mist|fog|clouds?|foam',
 cae=r'golden sand|snowflakes|rain',
 flota=r'balloons?|boat|swing|bubbles|feathers?|hammock',
 cielo=r'stars')
RED = {}
def busca(im, palabras):
    """Dónde está cada cosa: un mapa de 0 a 1 por palabra, ajustado a los bordes de la lámina."""
    import torch
    from transformers import CLIPSegForImageSegmentation, CLIPSegProcessor
    if not RED: D = os.environ.get('CLIPSEG', 'CIDAS/clipseg-rd64-refined'); RED.update(p=CLIPSegProcessor.from_pretrained(D), m=CLIPSegForImageSegmentation.from_pretrained(D).eval())
    q = RED['p'](text=[f'a photo of {w}' for w in palabras], images=[im[..., ::-1].copy()] * len(palabras), return_tensors='pt', padding=True)
    with torch.no_grad(): s = torch.sigmoid(RED['m'](**q, interpolate_pos_encoding=True).logits).numpy().reshape(len(palabras), 352, 352)
    H, W = im.shape[:2]; g = cv2.resize(im, (W // 3, H // 3), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; g = g.mean(2); out = []
    for a in s:
        a = cv2.resize(a, g.shape[::-1], interpolation=cv2.INTER_CUBIC); a = np.clip((a - .28) / .3, 0, 1); r = W // 90; b = lambda x: cv2.boxFilter(x, -1, (2 * r + 1,) * 2)
        mg, ma = b(g), b(a); k = (b(g * a) - mg * ma) / (b(g * g) - mg * mg + 2e-4); a = b(k) * g + b(ma - k * mg); out.append(np.clip(cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR), 0, 1).astype(np.float32))
    return dict(zip(palabras, out))
def nube(H, W, paso, sem, k=2):
    """Ruido suave de -1 a 1 con manchas de «paso» píxeles."""
    r = np.random.default_rng(sem); a = cv2.resize(r.normal(0, 1, (int(H / paso) + 3, int(W / paso) + 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); return np.tanh(a * .9)
def sombra(H, W, sem):
    """Sombra de ramas con hojas, desenfocada, algo mayor que la imagen."""
    r = np.random.default_rng(sem); m = np.zeros((H * 3 // 2, W * 3 // 2), np.uint8); E = max(H, W)
    for _ in range(9):
        x, y = r.uniform(0, m.shape[1]), r.uniform(-.1, .7) * m.shape[0]; an = r.uniform(.2, 1.2) * r.choice([-1, 1]) + np.pi / 2
        for j in range(26):
            an += r.normal(0, .09); x += np.cos(an) * E * .024; y += np.sin(an) * E * .024
            for l in (-1, 1): b = an + l * r.uniform(.5, 1.1); L = E * r.uniform(.016, .034); cv2.ellipse(m, (int(x + np.cos(b) * L), int(y + np.sin(b) * L)), (int(L), int(L * .36)), np.degrees(b), 0, 360, 255, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), E * .0062).astype(np.float32) / 255
class Viva:
    def __init__(s, im, orden, sem=3, mapas=None):
        s.im = im.astype(np.float32); H, W = s.H, s.W = im.shape[:2]; o = orden.lower(); hay = []
        for c, r in CLASES.items():
            for w in dict.fromkeys(re.findall(r'\b(?:' + r + r')\b', o)): hay.append((c, w))
        s.hay = hay; M = mapas if mapas is not None else busca(im, [w for _, w in hay]) if hay else {}; s.M = {}
        for c, w in hay: s.M[c] = np.maximum(s.M.get(c, 0), M[w])
        s.yy, s.xx = np.mgrid[0:H, 0:W].astype(np.float32); E = s.E = min(H, W); s.n = [nube(H, W, E * p, sem + i) for i, p in enumerate((.16, .09, .3, .05))]; s.lum = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), E * .03).astype(np.float32) / 255
        bl = lambda m, f: cv2.GaussianBlur(m, (0, 0), E * f)
        if 'hoja' in s.M: s.M['hoja'] = bl(s.M['hoja'], .012)
        if 'agua' in s.M: s.M['agua'] = cv2.erode(s.M['agua'], np.ones((9, 9))); s.M['agua'] = bl(s.M['agua'], .006)
        if 'tela' in s.M:
            m = s.M['tela']; f = np.where(m.max(1) > .5)[0]; a, b = (f[0], f[-1]) if len(f) else (0, H); s.cuelga = bl(m, .01) * np.clip((s.yy - a) / max(b - a, 1), 0, 1) ** .8
        if 'flota' in s.M: s.M['flota'] = bl(cv2.dilate(s.M['flota'], np.ones((int(E * .02),) * 2)), .02)
        if 'humo' in s.M: s.M['humo'] = bl(s.M['humo'], .015); s.sube = bool(re.search(r'steam|smoke', o))
        s.vaho = None
        w = re.search(r'(?:steam|smoke)[^.,]*? (?:from|over|above|of|out of) (?:the |its |a )?((?:\w+ ){0,3}\w+)', o)
        if w and not (s.M.get('humo') is not None and (s.M['humo'] > .5).mean() > .01):
            m = busca(im, [re.split(r' (?:in|on|and|into|with|beside|through) ', w[1] + ' ')[0]]).popitem()[1] > .5; n, et, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            if n > 1:
                j = 1 + int(np.argmax(st[1:, 4])); x0, y0, a, h = st[j][:4]; top = np.where((et[:, int(ce[j][0]) - a // 8:int(ce[j][0]) + a // 8] == j).any(1))[0]; y0 = int(top[0]) if len(top) else y0; s.vaho = (float(ce[j][0]), y0 + h * .12, a * .30, E * .62); s.M.pop('humo', None)
                r = np.random.default_rng(sem + 4); T = np.concatenate([cv2.resize(r.normal(0, 1, (g * 2, g)).astype(np.float32), (256, 512), interpolation=cv2.INTER_CUBIC)[..., None] * a for g, a in ((5, .6), (10, .45), (21, .3))], 2).sum(2); s.hilo = np.concatenate([T, T[::-1]], 0)
        s.luces = []
        if 'llama' in s.M:                                                                                                        # cada llama: lo más claro y cálido dentro de lo encontrado
            q = im.astype(np.float32); cal = ((q[..., 2] > 235) & (q[..., 1] > 205) & (q[..., 0] > 120) & (cv2.dilate(s.M['llama'], np.ones((15, 15))) > .3)).astype(np.uint8); n, et, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(cal, cv2.MORPH_CLOSE, np.ones((5, 5))))
            for j in sorted(range(1, n), key=lambda j: -st[j][4])[:6]:
                if E * E * 4e-5 < st[j][4] < E * E * .012 and st[j][3] > st[j][2] * 1.1: x0, y0, w, h = st[j][:4]; s.luces.append((x0 + w / 2, y0 + h * .55, w, h, np.exp(-((s.xx - x0 - w / 2) / (w * 1.5)) ** 4) * np.clip((y0 + h * .96 - s.yy) / h, 0, 1) * np.exp(-(np.clip(y0 - s.yy, 0, None) / (h * .7)) ** 2), len(s.luces) * 1.7))
        s.dia = bool(re.search(r'sunlight|daylight|sun\b|morning|shadows?|sunbeams?', o)) and not re.search(r'night|moon|dusk|window|sky|sea\b|field|meadow|hills|lake|horizon|valley|clouds?', o); s.barre = bool(re.search(r'light (?:slides|moves|glides|passes|sweeps)|glint', o)) and not s.dia
        s.som = sombra(H, W, sem) if s.dia and s.lum.mean() > .22 else None; r = np.random.default_rng(sem + 9); nm = 70 if 'dust' in o else 26
        s.motas = [(r.uniform(0, W), r.uniform(0, H), r.uniform(-.012, .012) * E, r.uniform(-.022, .006) * E, r.choice([1.2, 1.8, 2.6, 4.5], p=[.4, .3, .2, .1]) * E / 1080, r.uniform(.15, .5), r.uniform(0, 6.28), r.uniform(.5, 1.4)) for _ in range(nm)]
    def corre(s, x, m, vx, vy, T, t):
        """Fluye sin fin: dos copias que avanzan desfasadas y se relevan cuando la otra está quieta."""
        o = 0
        for f in (0, .5):
            p = (t / T + f) % 1; w = 1 - abs(2 * p - 1); d = (p - .5) * T; o = o + cv2.remap(x, s.xx - vx * d, s.yy - vy * d, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * w
        return x * (1 - m[..., None]) + o * m[..., None]
    def __call__(s, t):
        x, E = s.im, s.E; si = lambda a: float(np.sin(a)) if np.ndim(a) == 0 else np.sin(a); dx = np.zeros((s.H, s.W), np.float32); dy = dx.copy(); q = 2 * np.pi * t; rafa = .7 + .3 * si(q / 5.3) + .25 * si(q / 3.1 + 1)
        if 'hoja' in s.M: m = s.M['hoja'] * E * .0115 * rafa; a = si(q / 2.7 + s.n[0] * 2.6) + .45 * si(q / 1.3 + s.n[1] * 4); dx += m * a; dy += m * .35 * si(q / 2.1 + s.n[1] * 3)
        if 'tela' in s.M: m = s.cuelga * E * .02 * rafa; dx += m * si(q / 3.4 + s.xx / E * 5 + s.yy / E * 3.2 + s.n[2]); dy += m * .3 * si(q / 2.6 + s.xx / E * 7)
        if 'agua' in s.M: m = s.M['agua'] * E * .006; dy += m * (si(q / 1.9 + s.yy / E * 60 + s.n[0] * 5) + .6 * si(q / 1.2 - s.yy / E * 95 + s.n[1] * 6)); dx += m * 1.6 * si(q / 2.4 + s.yy / E * 44 + s.n[0] * 4)
        if 'flota' in s.M: m = s.M['flota']; dy += m * E * .014 * si(q / 3.9 + s.n[2] * .6); dx += m * E * .008 * si(q / 5.1 + 1)
        L = np.ones((s.H, s.W), np.float32) if s.luces or s.som is not None or s.barre else None
        for cx, cy, w, h, m, f in s.luces:
            v = si(q / .83 + f) * .5 + si(q / .47 + f * 2) * .25 + si(q / 2.3 + f) * .6; dx += m ** 1.4 * w * .42 * v; dy += m * h * (.09 * si(q / .59 + f) + .06 * si(q / 1.7 + f))
            L += (.10 * si(q / .83 + f) + .06 * si(q / .29 + f * 3) + .05 * si(q / 2.7)) * np.exp(-((s.xx - cx) ** 2 + (s.yy - cy) ** 2) / (2 * (E * .3) ** 2))
        if 'humo' in s.M:
            m = s.M['humo']; v = E * (.05 if s.sube else .014); x = s.corre(x, m, v * (.55 * s.n[0] if s.sube else 1.), v * (-1 + .3 * s.n[1] if s.sube else .1 * s.n[0]), 4.4 if s.sube else 9., t)
        if 'cae' in s.M: x = s.corre(x, s.M['cae'], 0 * s.xx, 0 * s.yy + E * .09, 1.4, t)
        if s.vaho:                                                                                                                 # hebras de vapor que suben, se abren y se deshacen
            cx, cy, a, al = s.vaho; h = np.clip((cy - s.yy) / al, 0, 1.2); ab = a * (.5 + 1.1 * h); u = (s.xx - cx - E * .035 * h * si(q / 4.1 + h * 5) - E * .02 * h * si(q / 2.3 + h * 9)) / ab
            z = cv2.remap(s.hilo, ((u * .32 + .5) * 255).astype(np.float32), np.mod(s.yy / al * 190 + t * 62, 1022).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); z2 = cv2.remap(s.hilo, ((u * .24 + .45 + .05 * z) * 255).astype(np.float32), np.mod(s.yy / al * 120 + 300 + t * 41, 1022).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            k = np.clip(.5 + .75 * z + .55 * z2, 0, 1) ** 1.6 * np.exp(-(u * 1.15) ** 2) * np.clip(h / .12, 0, 1) * np.clip(1 - h, 0, 1) ** 1.1 * (.34 + .25 * (1 - float(s.lum.mean()))); vapor = k[..., None]
        x = cv2.remap(x, s.xx - dx, s.yy - dy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        if s.som is not None:                                                                                                      # sombra de hojas que mece el aire, más clara donde ya es oscuro
            k = s.som; ox, oy = s.W * .25 + E * .02 * si(q / 4.7), s.H * .2 + E * .012 * si(q / 3.3); z = cv2.remap(k, s.xx + ox + E * .012 * si(q / 2.3 + s.n[2] * 2.2), s.yy + oy + E * .009 * si(q / 1.9 + s.n[0] * 2), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); L *= 1.07 - .34 * z * np.clip(s.lum * 2.2, .25, 1)
        if s.barre: c = (t / 7. % 1) * 2.2 - .6; u = (s.xx + s.yy * .45) / (s.W + s.H * .45); L *= .93 + .24 * np.exp(-((u - c) / .17) ** 2)
        if 'agua' in s.M or 'cielo' in s.M: m = s.M.get('agua', 0) + s.M.get('cielo', 0); d = x - cv2.GaussianBlur(x, (0, 0), E * .012); g = .5 + .5 * si(q / 1.1 + s.n[3] * 9); x = x + np.clip(d, 0, 255) * (m * g * .8)[..., None]
        if L is not None: x = x * L[..., None]
        if s.vaho: x = x + (np.float32([222, 232, 240]) - x) * vapor * (.5 + .5 * np.clip(s.lum[..., None] * 3, 0, 1))
        for px, py, vx, vy, r, a, f, w in s.motas:
            X, Y = (px + vx * t + E * .012 * si(t * w + f)) % s.W, (py + vy * t + E * .008 * si(t * w * .7 + f)) % s.H; R = int(r * 4) + 2; x0, y0 = int(X) - R, int(Y) - R
            if x0 < 0 or y0 < 0 or x0 + 2 * R >= s.W or y0 + 2 * R >= s.H: continue
            z = x[y0:y0 + 2 * R, x0:x0 + 2 * R]; yy, xx = np.ogrid[0:2 * R, 0:2 * R]; b = np.exp(-((xx + x0 - X) ** 2 + (yy + y0 - Y) ** 2) / (2 * r * r))[..., None]; z += b * a * (.55 + .45 * si(t * w * 1.6 + f)) * (30 + 190 * s.lum[int(Y), int(X)]) * np.float32([.78, .92, 1.])
        return np.clip(x, 0, 255).astype(np.uint8)
