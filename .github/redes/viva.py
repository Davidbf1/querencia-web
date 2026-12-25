"""Láminas que cobran vida por dentro, sin que el pintor pueda colar nada: viento en hojas y telas, agua, vapor y nubes que fluyen, llamas que tiemblan y alumbran, cosas que flotan, sombras de hojas y polvo en la luz.
Se busca en la lámina cada cosa que nombra su orden de movimiento (CLIPSeg) y se mueve solo eso; la cámara la pone monta.plano por encima. Todo sale de la propia lámina, a tamaño completo y sin repetirse a la vista.
v = Viva(imagen BGR, orden); v(t) da el fotograma del segundo t."""
import os, re, cv2, numpy as np
CLASES = dict(                                                                                                                      # palabra de la orden → efecto
 hoja=r'lea(?:f|ves)|grass|flowers?|tulips?|geraniums?|branches|trees?|plants?|ferns?|petals|wheat|sunflowers?|pine|mint|dandelion|bushes|vines?|ivy|reeds',
 tela=r'(?:t-)?shirts?|curtains?|flags?|sails?|fabric|blankets?|umbrellas?|ribbons?|kite|sheets?|tablecloth',
 agua=r'waves?|sea|lake|river|pond|water|ocean|stream',
 llama=r'flames?|candles?|fire|lamps?|lanterns?|torch|bulbs?|fireplace',
 humo=r'steam|smoke|mist|fog|clouds?|foam',
 cae=r'golden sand|rain',
 flota=r'balloons?|boat|swing|hammock',
 gas=r'soda|sparkling|bubbles',
 pluma=r'feathers?',
 bicho=r'parrot|dog|puppy|cat|kitten|bird|robin|seagull|owl|fox|hare|rabbit|mouse|monkey|bear|hedgehog|squirrel|deer|snail|tortoise|turtle|penguin|elephant|sheep|lamb|duckling',
 cielo=r'stars')
def natural(orden):
    """Hierba, árboles, agua, telas, nubes y fuego: estirar una lámina no los imita (ondula montañas y suelos). Solo valen como vídeo de verdad (movimiento/anima.py)."""
    o = re.sub(r"\b(?:leaf|leafy|branch|tree|soft|long)? ?shadows?(?: of (?:the )?(?:leaves|branches|trees|plants?|curtains?))?", ' ', orden.lower()); return bool(re.search(r'\b(?:' + '|'.join([CLASES[c] for c in ('hoja', 'tela', 'agua', 'flota', 'cae', 'cielo')] + [r'flames?|candles?|fire|torch|fireplace|mist|fog|clouds?|foam|mountains?|hills?|meadow|field|valley']) + r')\b', o))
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
def libre(im, x0, y0, w, h):
    """1 si la llama tiene aire a los lados; 0 si detrás hay otra vela u otra cosa clara, que se torcería con ella."""
    H, W = im.shape[:2]; f = np.s_[max(0, y0 + h // 4):max(1, y0 + h)]; k = [float(np.median(im[f][:, np.clip(np.arange(int(a), int(a) + max(2, w // 2)), 0, W - 1)].max(2))) / 255 for a in (x0 - w * .9, x0 + w * 1.4)]
    k.append(float(np.median(im[max(0, y0 - h // 2):max(1, y0 - h // 6), max(0, x0 + w // 4):x0 + w].max(2))) / 255 if y0 > h // 4 else 0)
    return float(np.clip((.8 - max(k)) / .15, 0, 1) * np.clip((h / w - 1.2) / .25, 0, 1))
def punta(m, w, h):
    """Hasta dónde llega la llama: donde se estrecha para volver a la mecha. La cera de debajo, por clara que sea, no se mueve."""
    a = np.convolve(np.pad(m.sum(1).astype(np.float32), 2, mode='edge'), np.ones(5) / 5, 'valid'); top = min(h, int(2.7 * np.percentile(a, 80)) + 1); k = a[:top]; i = 0
    while i + 1 < len(k) and k[i + 1] >= k[:i + 1].max() * .9: i += 1
    b = i + int(np.argmin(k[i:]))
    return max(4, min(top, b + 1 if b > i and k[b] < k[:i + 1].max() * .82 else top))
def rellena(m, tope):
    """Tapa los agujeros pequeños de una máscara (el corazón blanco de una llama no es «amarillo», pero sigue siendo llama)."""
    n, e, st, _ = cv2.connectedComponentsWithStats((m == 0).astype(np.uint8), connectivity=4); m = m.copy()
    for j in range(1, n):
        x, y, w, h, a = st[j]
        if a < tope and x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0]: m[e == j] = 1
    return m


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
    return cv2.GaussianBlur(m, (0, 0), E * .0095).astype(np.float32) / 255
def pieza(tipo, r):
    """Una pluma, un pétalo, un vilano o un copo, de 128 píxeles, con su sombra y su transparencia (color BGR y alfa)."""
    c = np.zeros((128, 128, 4), np.float32); u = np.linspace(0, 1, 60)
    if tipo == 'pluma':
        cur = r.uniform(10, 24) * r.choice([-1, 1]); eje = np.stack([14 + 100 * u, 64 + cur * np.sin(np.pi * u * .9)], 1); an = 15 * np.sin(np.pi * u ** .72) ** .8 * (u > .14)
        m = np.zeros((512, 512), np.uint8); P = lambda q: np.round(q * 4 * 16).astype(np.int32)
        cv2.fillPoly(m, [P(np.concatenate([eje + np.stack([0 * u, an], 1), (eje - np.stack([0 * u, an * .8], 1))[::-1]]))], 255, cv2.LINE_AA, 4)
        for _ in range(5): k = r.integers(18, 52); l = r.choice([-1, 1]); a = eje[k] + [0, l * an[k] * 1.15]; cv2.line(m, P(a).tolist(), P(eje[k] + [-9, l * an[k] * .35]).tolist(), 0, 3, cv2.LINE_AA, 4)      # las barbas, con alguna abertura
        a = cv2.resize(cv2.GaussianBlur(m, (0, 0), 2.2), (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; y, x = np.mgrid[0:128, 0:128].astype(np.float32); ej = 64 + cur * np.sin(np.pi * np.clip((x - 14) / 100, 0, 1) * .9)
        l = 236 - 26 * np.clip((y - ej) / 14, -.4, 1) + 5 * np.sin(x * 1.1 + np.abs(y - ej) * .9) - 34 * np.exp(-((y - ej) / 1.1) ** 2); c[..., :3] = np.clip(l, 0, 255)[..., None] * np.float32([.985, .99, 1.]); c[..., 3] = a * .96
    elif tipo == 'petalo':
        y, x = np.mgrid[0:128, 0:128].astype(np.float32); x, y = (x - 64) / 50, (y - 64) / 38; d = x * x + (y * (1 + .35 * x)) ** 2; c[..., 3] = np.clip((1 - d) * 7, 0, 1); q = np.clip(.62 + .3 * x - .2 * y, 0, 1)[..., None]; c[..., :3] = np.float32([176, 150, 232]) * (1 - q) + np.float32([222, 214, 250]) * q
    else:
        y, x = np.mgrid[0:128, 0:128].astype(np.float32); x -= 64; y -= 64; d = np.hypot(x, y); g = np.arctan2(y, x)
        c[..., 3] = np.exp(-(d / 26) ** 2) * .9 if tipo == 'copo' else np.clip(np.exp(-(d / 34) ** 2) * (.25 + .75 * np.abs(np.cos(g * 9)) ** 6) + np.exp(-(d / 5) ** 2), 0, .85); c[..., :3] = 246
    return c
LLUEVEN = dict(pluma=(r'feathers?', 7, .062, .055), petalo=(r'petals', 16, .022, .06), vilano=(r'seeds', 14, .034, -.03), copo=(r'snow(?:flakes)?', 170, .011, .075))      # palabra, cuántos, tamaño y caída por segundo
def mueve(x, mx, my, m):
    """Desplaza solo el recuadro donde algo se mueve; en enteros, que es mucho más rápido y se ve igual."""
    f, c = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    if not len(f): return x.copy()
    q = np.s_[f[0]:f[-1] + 1, c[0]:c[-1] + 1]; y = x.copy(); y[q] = cv2.remap(np.clip(x + .5, 0, 255).astype(np.uint8), mx[q], my[q], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT); return y
QUIETAS = ['a railing', 'a boat', 'a rock', 'a post', 'a building']      # lo que puede haber delante del agua y no debe ondularse con ella
FIRMES = ['a chair', 'a tree trunk', 'a window frame', 'a table', 'a house']      # lo que no mecen ni el viento ni la tela
class Viva:
    def __init__(s, im, orden, sem=3, mapas=None):
        s.im = im.astype(np.float32); H, W = s.H, s.W = im.shape[:2]; o = orden.lower(); hay = []
        for c, r in CLASES.items():
            for w in dict.fromkeys(re.findall(r'\b(?:' + r + r')\b', o)): hay.append((c, w))
        s.hay = hay; firmes = (['a ' + w for w in dict.fromkeys(re.findall(r'\b(bench|sofa|bed|door|balcony|stool|ladder|box|basket|vase|flowerpot|swing|book|cup|mug|jar)\b', o))] + FIRMES) if any(c in ('hoja', 'tela') for c, _ in hay) and mapas is None else []; M = mapas if mapas is not None else busca(im, [w for _, w in hay] + firmes + (QUIETAS if any(c in ('agua', 'tela') for c, _ in hay) else [])) if hay else {}; s.crudo, s.M = dict(M), {}
        for c, w in hay: s.M[c] = np.maximum(s.M.get(c, 0), M[w])
        s.yy, s.xx = np.mgrid[0:H, 0:W].astype(np.float32); E = s.E = min(H, W); s.n = [nube(H, W, E * p, sem + i) for i, p in enumerate((.16, .09, .3, .05))]; s.lum = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (0, 0), E * .03).astype(np.float32) / 255
        bl = lambda m, f: cv2.GaussianBlur(m, (0, 0), E * f)
        for c in ('hoja', 'tela'):
            if c in s.M and firmes: s.M[c] = s.M[c] * np.clip((s.M[c] - np.max([M[w] for w in firmes if w not in [q for _, q in hay]], 0)) * 5 + .5, 0, 1)
        if 'hoja' in s.M:
            s.M['hoja'] = bl(s.M['hoja'], .012); f = np.where((s.M['hoja'] > .5).mean(1) > .6)[0]                                 # una pradera: lo lejano apenas se mece
            if len(f) and re.search(r'grass|field|meadow|lawn', o): s.M['hoja'] = s.M['hoja'] * np.clip((s.yy - f[0]) / (E * .3), .0, 1)
        if 'agua' in s.M:
            q = [M[w] for w in QUIETAS if w in M]; k = cv2.dilate((np.max(q, 0) > .35).astype(np.uint8), cv2.getStructuringElement(2, (int(E * .02) | 1,) * 2)) if q else 0
            s.M['agua'] = bl(cv2.erode(s.M['agua'] * (1. - k).astype(np.float32) if q else s.M['agua'], np.ones((9, 9))), .006)
        if 'tela' in s.M:
            m = s.M['tela']; f = np.where(m.max(1) > .5)[0]; a, b = (f[0], f[-1]) if len(f) else (0, H); s.cuelga = bl(m, .01) * np.clip((s.yy - a) / max(b - a, 1), 0, 1) ** .8
            if 'a railing' in M: s.cuelga = s.cuelga * (1 - .9 * bl(cv2.dilate(((M['a railing'] > .35) | (M['a post'] > .5)).astype(np.float32), cv2.getStructuringElement(2, (int(E * .03) | 1,) * 2)), .03))
        if 'flota' in s.M: s.M['flota'] = np.clip(bl(cv2.dilate((s.M['flota'] > .4).astype(np.float32), cv2.getStructuringElement(2, (int(E * .075) | 1,) * 2)), .022) * 1.04, 0, 1)
        for c in ('hoja', 'agua', 'tela'):
            if 'flota' in s.M and c in s.M: s.M[c] = s.M[c] * (1 - s.M['flota'])
        if 'humo' in s.M: s.M['humo'] = bl(s.M['humo'], .015); s.sube = bool(re.search(r'steam|smoke', o))
        if 'humo' in s.M:                                                                                                          # el vapor no arrastra el color de lo que tiene debajo
            z = cv2.resize(im, (W // 3, H // 3), interpolation=cv2.INTER_AREA); hs = cv2.cvtColor(z, cv2.COLOR_BGR2HSV); k = cv2.dilate((cv2.resize(s.M['humo'], (W // 3, H // 3)) > .05).astype(np.uint8), np.ones((int(E * .05), int(E * .03)))); k = k * ((hs[..., 1] > 95) & (hs[..., 2] > 40)).astype(np.uint8); k = cv2.dilate(k, np.ones((5, 5)))
            s.fuego = None
            if re.search(r'\b(flames?|fire)\b', o):                                                                                # hay fuego dentro del humo: el humo sube por detrás y la llama se queda delante
                zi = z.astype(int); g = ((zi[..., 2] > 195) & (zi[..., 2] - zi[..., 0] > 88) | (zi[..., 2] > 242) & (zi[..., 1] > 225)).astype(np.uint8); g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (15, 15))); g &= (cv2.resize(s.M['humo'], (W // 3, H // 3)) > .02).astype(np.uint8); g = rellena(g, W * H / 9 * .01); n, e, st, _ = cv2.connectedComponentsWithStats(g)
                g = np.isin(e, [j for j in range(1, n) if st[j][4] > W * H / 9 * 3e-4]).astype(np.uint8)
                if g.any(): k = cv2.dilate(g, np.ones((13, 13))); s.fuego = cv2.GaussianBlur(cv2.resize(cv2.dilate(g, np.ones((3, 3))) * 1., (W, H)).astype(np.float32), (0, 0), 3)[..., None]
            if s.fuego is None and re.search(r'\bclouds?\b', o):                                                                    # la luna y el sol se quedan quietos: las nubes no se los llevan
                q = cv2.resize(busca(im, ['the moon'])['the moon'], (W // 3, H // 3)) > .3; g = (cv2.dilate(q.astype(np.uint8), np.ones((9, 9))) & (hs[..., 2] > 150) & (hs[..., 1] < 110)).astype(np.uint8); g = rellena(cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((7, 7))), W * H / 9 * .01); n, e, st, _ = cv2.connectedComponentsWithStats(g)
                j = max((j for j in range(1, n) if st[j][4] > W * H / 9 * 2e-4 and st[j][4] > .62 * st[j][2] * st[j][3] and .75 < st[j][2] / st[j][3] < 1.33 and st[j][4] < W * H / 9 * .08), key=lambda j: st[j][4], default=0)
                if j: g = (e == j).astype(np.uint8); u = max(5, int(st[j][2] * .16)) | 1; k = np.maximum(k, cv2.dilate(g, np.ones((u, u)))); s.fuego = cv2.GaussianBlur(cv2.resize(cv2.dilate(g, np.ones((3, 3))) * 1., (W, H)).astype(np.float32), (0, 0), 2.5)[..., None]
            k = rellena(k, W * H / 9 * .01)
            f = cv2.resize(cv2.inpaint(z, k, 7, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); k = cv2.GaussianBlur(cv2.resize(k * 1., (W, H)).astype(np.float32), (0, 0), 3 if s.fuego is None else 9)[..., None]; s.vapor = s.im * (1 - k) + f * k
        s.pecho = None
        if 'bicho' in s.M and re.search(r'breath|sleep|chest|side rising|snor|rests', o):                                           # el animal respira: sube y baja desde donde se apoya, sin despegarse
            m = (s.M['bicho'] > .45).astype(np.uint8); n, et, st, ce = cv2.connectedComponentsWithStats(m)
            if n > 1: j = 1 + int(np.argmax(st[1:, 4])); x0, y0, w, h = st[j][:4]; k = bl(cv2.dilate((et == j).astype(np.float32), cv2.getStructuringElement(2, (int(E * .03) | 1,) * 2)), .02); s.pecho = k * np.clip((y0 + h * .96 - s.yy) / h, 0, 1), k * np.clip((y0 + h * .96 - s.yy) / (h * .3), 0, 1) * (s.xx - x0 - w / 2), h
        s.vaho = None
        w = re.search(r'(?:steam|smoke)[^.,]*? (?:from|over|above|of|out of) (?:the |its |a )?((?:\w+ ){0,3}\w+)', o)
        if w and not (s.M.get('humo') is not None and (s.M['humo'] > .5).mean() > .01):
            m = busca(im, [re.split(r' (?:in|on|and|into|with|beside|through) ', w[1] + ' ')[0]]).popitem()[1] > .5; n, et, st, ce = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            if n > 1:
                j = 1 + int(np.argmax(st[1:, 4])); x0, y0, a, h = st[j][:4]; top = np.where((et[:, int(ce[j][0]) - a // 8:int(ce[j][0]) + a // 8] == j).any(1))[0]; y0 = int(top[0]) if len(top) else y0; s.vaho = (float(ce[j][0]), y0 + h * .12, a * .30, E * .62); s.M.pop('humo', None)
                r = np.random.default_rng(sem + 4); T = np.concatenate([cv2.resize(r.normal(0, 1, (g * 2, g)).astype(np.float32), (256, 512), interpolation=cv2.INTER_CUBIC)[..., None] * a for g, a in ((5, .6), (10, .45), (21, .3))], 2).sum(2); s.hilo = np.concatenate([T, T[::-1]], 0)
        s.caen = []; r = np.random.default_rng(sem + 21); tam = max(H, W); suyas = []
        if 'pluma' in s.M:
            m = (s.M['pluma'] > .3).astype(np.uint8); n, et, st, ce = cv2.connectedComponentsWithStats(m); q = im.astype(np.float32); cl = q.min(2)
            for j in range(1, n):
                x0, y0, w, h, ar = st[j]; g = int(max(w, h) * .25) + 6; L = max(w, h) + 2 * g; a0, b0 = int(ce[j][0] - L / 2), int(ce[j][1] - L / 2)
                if ar < E * E * 2e-4 or a0 < 0 or b0 < 0 or a0 + L > W or b0 + L > H or max(w, h) > E * .3: continue
                z = im[b0:b0 + L, a0:a0 + L]; k = cv2.dilate((et[b0:b0 + L, a0:a0 + L] == j).astype(np.uint8), np.ones((g // 2 | 1,) * 2)); f = cv2.inpaint(z, k, 5, cv2.INPAINT_TELEA).astype(np.float32); al = np.clip((np.abs(z - f).max(2) - 10) / 22, 0, 1) * cv2.GaussianBlur(k.astype(np.float32), (0, 0), 2)
                if al.mean() < .04: continue
                c = np.dstack([z.astype(np.float32), al]); s.im[b0:b0 + L, a0:a0 + L] = cv2.GaussianBlur(f, (0, 0), 1.5) * k[..., None] + z * (1. - k[..., None]); suyas.append((cv2.resize(c, (128, 128), interpolation=cv2.INTER_AREA) if L > 128 else cv2.resize(c, (128, 128), interpolation=cv2.INTER_CUBIC), L, a0 + L / 2, b0 + L / 2))
        for tipo, (w, n, a, v) in LLUEVEN.items():
            if re.search(r'\b(?:' + w + r')\b[^.]*?\b(?:float|drift|fall|come loose|blow|dance)|\b(?:float|drift|fall)\w* [^.]*?\b(?:' + w + r')\b', o):
                for j in range(n): z = r.uniform(.55, 1.5); u = suyas[j % len(suyas)] if suyas and tipo == 'pluma' else None; s.caen.append((u[0], u[1] * (1 if j < len(suyas) else z), u[2] if j < len(suyas) else r.uniform(0, W), u[3] if j < len(suyas) else (j + r.uniform(0, 1)) / n * H * 1.3, v * tam * r.uniform(.7, 1.1), r.uniform(.6, 1.), 0 if j < len(suyas) else r.uniform(0, 6.28), .25, 'suya') if u else (pieza(tipo, r), a * tam * z, r.uniform(0, W), (j + r.uniform(0, 1)) / n * H * 1.3, v * tam * z ** .7 * r.uniform(.8, 1.2), r.uniform(.6, 1.2), r.uniform(0, 6.28), .4 if tipo in ('pluma', 'petalo') else 0, tipo))
        s.fuera = None
        if any(c[-1] == 'copo' for c in s.caen) and re.search(r'\boutside\b|behind the (?:\w+ )*window|(?:window)?sill\b|in the window', o):   # visto desde dentro: nieva fuera, nunca en la habitación
            d = ['a ' + w for w in dict.fromkeys(re.findall(r'\b(candle|cup|mug|chair|telephone|bell|teapot|lamp|calendar)s?\b', o))]; K = busca(im, ['the window glass', 'the snowy landscape outside'] + d)
            m = np.maximum(K['the window glass'], K['the snowy landscape outside']); m = m * (1 - np.max([K[w] for w in d], 0)) if d else m; s.fuera = bl(np.clip((m - .35) / .3, 0, 1).astype(np.float32), .004)
        s.gas = []
        w = re.search(r'\b(bottle|glass|jar|cup)\b', o)
        if 'gas' in s.M and w:
            m = busca(im, [w[1]]).popitem()[1] > .5; m &= s.lum > .12; ys, xs = np.where(cv2.erode(m.astype(np.uint8), np.ones((int(E * .035),) * 2)))
            if len(ys): lo, hi = np.percentile(ys, (22, 98)); s.gas = [(float(xs[k]), r.uniform(0, 1), r.uniform(.12, .3), r.choice([.0016, .0026, .004], p=[.5, .35, .15]) * E, r.uniform(0, 6.28)) for k in r.integers(0, len(xs), 80)]; s.gasy = (hi, lo)
        s.luces = []
        if 'llama' in s.M and re.search(r'flame|candle|fire|torch', o):                                                                                                        # cada llama: lo más claro y cálido dentro de lo encontrado
            q = im.astype(np.float32); cal = ((q[..., 2] > 235) & (q[..., 1] > 205) & (q[..., 0] > 120) & (cv2.dilate(s.M['llama'], np.ones((15, 15))) > .3)).astype(np.uint8); n, et, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(cal, cv2.MORPH_CLOSE, np.ones((5, 5))))
            for j in sorted(range(1, n), key=lambda j: -st[j][4])[:6]:
                if E * E * 4e-5 < st[j][4] < E * E * .012 and st[j][3] > st[j][2] * 1.1: x0, y0, w, h = st[j][:4]; h = punta(et[y0:y0 + h, x0:x0 + w] == j, w, h); s.luces.append((x0 + w / 2, y0 + h * .55, w, h, np.exp(-((s.xx - x0 - w / 2) / (w * 1.2)) ** 4) * libre(im, x0, y0, w, h) * np.clip((y0 + h * .96 - s.yy) / h, 0, 1) * np.exp(-(np.clip(y0 - s.yy, 0, None) / (h * .7)) ** 2), len(s.luces) * 1.7))
        s.halo = None
        if re.search(r'lamps?|lanterns?|bulbs?|glow|flame|fire|torch|lit window|windows? glows?', o) and s.lum.mean() < .5:         # la luz de una lámpara respira sobre lo que alumbra
            b = cv2.resize(np.clip((im.max(2).astype(np.float32) / 255 - .72) / .2, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = sum(cv2.GaussianBlur(b, (0, 0), E * f / 4) * p for f, p in ((.05, 1.), (.16, 2.5), (.4, 6.))); s.halo = np.clip(cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * .8, 0, 1) if b.mean() > 2e-4 else None
        s.dia = bool(re.search(r'sunlight|daylight|sun\b|morning|shadows?|sunbeams?', o)) and not re.search(r'night|moon|dusk|window|sky|sea\b|field|meadow|hills|lake|horizon|valley|clouds?', o); s.barre = bool(re.search(r'light (?:slides|moves|glides|passes|sweeps)|glint', o)) and not s.dia
        if s.dia and mapas is None: s.crudo['sky'] = busca(im, ['sky'])['sky']                                                      # al aire libre no hay pared donde caiga la sombra
        if s.dia and (s.crudo.get('sky', np.zeros((1, 1))) > .5).mean() > .06: s.dia = False
        s.som = sombra(H, W, sem) if s.dia and s.lum.mean() > .22 else None; r = np.random.default_rng(sem + 9); nm = 70 if 'dust' in o else 26
        s.motas = [(r.uniform(0, W), r.uniform(0, H), r.uniform(-.012, .012) * E, r.uniform(-.022, .006) * E, r.choice([1.2, 1.8, 2.6, 4.5], p=[.4, .3, .2, .1]) * E / 1080, r.uniform(.15, .5), r.uniform(0, 6.28), r.uniform(.5, 1.4)) for _ in range(nm)]
    def corre(s, x, m, vx, vy, T, t, base=None):
        """Fluye sin fin: dos copias que avanzan desfasadas y se relevan cuando la otra está quieta."""
        o = 0
        for f in (0, .5):
            p = (t / T + f) % 1; w = 1 - abs(2 * p - 1); d = (p - .5) * T; o = o + cv2.remap(x, s.xx - vx * d, s.yy - vy * d, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * w
        return (x if base is None else base) * (1 - m[..., None]) + o * m[..., None]
    def __call__(s, t):
        x, E = s.im, s.E; si = lambda a: float(np.sin(a)) if np.ndim(a) == 0 else np.sin(a); dx = np.zeros((s.H, s.W), np.float32); dy = dx.copy(); q = 2 * np.pi * t; rafa = .7 + .3 * si(q / 5.3) + .25 * si(q / 3.1 + 1)
        if 'hoja' in s.M: m = s.M['hoja'] * E * .0115 * rafa; a = si(q / 2.7 + s.n[0] * 2.6) + .45 * si(q / 1.3 + s.n[1] * 4); dx += m * a; dy += m * .35 * si(q / 2.1 + s.n[1] * 3)
        if 'tela' in s.M: m = s.cuelga * E * .02 * rafa; dx += m * si(q / 3.4 + s.xx / E * 5 + s.yy / E * 3.2 + s.n[2]); dy += m * .3 * si(q / 2.6 + s.xx / E * 7)
        if 'agua' in s.M: m = s.M['agua'] * E * .006; dy += m * (si(q / 1.9 + s.yy / E * 60 + s.n[0] * 5) + .6 * si(q / 1.2 - s.yy / E * 95 + s.n[1] * 6)); dx += m * 1.6 * si(q / 2.4 + s.yy / E * 44 + s.n[0] * 4)
        if s.pecho: a = .5 - .5 * si(q / 4.2 + 1.57); dy -= s.pecho[0] * s.pecho[2] * .032 * a; dx += s.pecho[1] * .026 * a
        if 'flota' in s.M: m = s.M['flota']; dy += m * E * .014 * si(q / 3.9); dx += m * E * .008 * si(q / 5.1 + 1)
        L = np.ones((s.H, s.W), np.float32) if s.luces or s.som is not None or s.barre or s.halo is not None else None
        if s.halo is not None: L += s.halo * (.17 * si(q / 3.6) + .07 * si(q / 1.7 + 1) + (.05 * si(q / .53) if s.luces else 0))
        for cx, cy, w, h, m, f in s.luces:
            v = si(q / .83 + f) * .5 + si(q / .47 + f * 2) * .25 + si(q / 2.3 + f) * .6; dx += m ** 1.4 * w * .42 * v; dy += m * h * (.09 * si(q / .59 + f) + .06 * si(q / 1.7 + f))
            L += (.10 * si(q / .83 + f) + .06 * si(q / .29 + f * 3) + .05 * si(q / 2.7)) * np.exp(-((s.xx - cx) ** 2 + (s.yy - cy) ** 2) / (2 * (E * .3) ** 2))
        if 'humo' in s.M:
            m = s.M['humo']; v = E * (.05 if s.sube else .014); x = s.corre(s.vapor, m, v * (.55 * s.n[0] if s.sube else 1.), v * (-1 + .3 * s.n[1] if s.sube else .1 * s.n[0]), 4.4 if s.sube else 9., t, x); x = x * (1 - s.fuego) + s.im * s.fuego if s.fuego is not None else x
        if 'cae' in s.M: x = s.corre(x, s.M['cae'], 0 * s.xx, 0 * s.yy + E * .09, 1.4, t)
        if s.vaho:                                                                                                                 # hebras de vapor que suben, se abren y se deshacen
            cx, cy, a, al = s.vaho; h = np.clip((cy - s.yy) / al, 0, 1.2); ab = a * (.5 + 1.1 * h); u = (s.xx - cx - E * .035 * h * si(q / 4.1 + h * 5) - E * .02 * h * si(q / 2.3 + h * 9)) / ab
            z = cv2.remap(s.hilo, ((u * .32 + .5) * 255).astype(np.float32), np.mod(s.yy / al * 190 + t * 62, 1022).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); z2 = cv2.remap(s.hilo, ((u * .24 + .45 + .05 * z) * 255).astype(np.float32), np.mod(s.yy / al * 120 + 300 + t * 41, 1022).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            k = np.clip(.5 + .75 * z + .55 * z2, 0, 1) ** 1.6 * np.exp(-(u * 1.15) ** 2) * np.clip(h / .12, 0, 1) * np.clip(1 - h, 0, 1) ** 1.1 * (.34 + .25 * (1 - float(s.lum.mean()))); vapor = k[..., None]
        x = mueve(x, s.xx - dx, s.yy - dy, np.maximum(abs(dx), abs(dy)) > .02)
        if s.som is not None:                                                                                                      # sombra de hojas que mece el aire, más clara donde ya es oscuro
            k = s.som; ox, oy = s.W * .25 + E * .02 * si(q / 4.7), s.H * .2 + E * .012 * si(q / 3.3); z = cv2.remap(k, s.xx + ox + E * .012 * si(q / 2.3 + s.n[2] * 2.2), s.yy + oy + E * .009 * si(q / 1.9 + s.n[0] * 2), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); L *= 1.06 - .29 * z * np.clip(s.lum * 2.2, .25, 1)
        if s.barre: c = (t / 7. % 1) * 2.2 - .6; u = (s.xx + s.yy * .45) / (s.W + s.H * .45); L *= .93 + .24 * np.exp(-((u - c) / .17) ** 2)
        if 'agua' in s.M or 'cielo' in s.M: m = s.M.get('agua', 0) + s.M.get('cielo', 0); d = x - cv2.resize(cv2.GaussianBlur(cv2.resize(x, (s.W // 4, s.H // 4), interpolation=cv2.INTER_AREA), (0, 0), E * .003), (s.W, s.H), interpolation=cv2.INTER_LINEAR); g = .5 + .5 * si(q / 1.1 + s.n[3] * 9); x = x + np.clip(d, 0, 255) * (m * g * .8)[..., None]
        if L is not None: x = x * L[..., None]
        if s.vaho: x = x + (np.float32([222, 232, 240]) - x) * vapor * (.5 + .5 * np.clip(s.lum[..., None] * 3, 0, 1))
        for X, f, v, r, a in s.gas:
            p = (f + v * t) % 1; Y = s.gasy[0] + (s.gasy[1] - s.gasy[0]) * p; X = X + r * 1.5 * si(t * 5 + a); r = r * (.6 + .6 * p); R = int(r * 3) + 2; x0, y0 = int(X) - R, int(Y) - R; d = x[y0:y0 + 2 * R, x0:x0 + 2 * R]
            if d.shape[:2] != (2 * R, 2 * R): continue
            yy, xx = np.ogrid[0:2 * R, 0:2 * R]; g = np.hypot(xx + x0 - X, yy + y0 - Y); d += (np.exp(-((g - r) / (r * .35 + .4)) ** 2) * .55 + np.exp(-((xx + x0 - X + r * .4) ** 2 + (yy + y0 - Y + r * .4) ** 2) / (r * r * .15 + .3)) * .6)[..., None] * min(1, p * 8, (1 - p) * 12) * np.float32([150, 190, 215])
        for z, a, px, py, v, w, f, pl, tipo in s.caen:                                                                              # caen meciéndose y girando, y vuelven a entrar por arriba
            X = (px + E * .05 * si(t * w * 1.3 + f) + (E * .03 * t if tipo == 'vilano' else E * .006 * t) + a) % (s.W + 2 * a) - a; Y = (py + v * t + a * .5 * abs(si(t * w * 1.3 + f)) + a) % (s.H + 2 * a) - a; g = np.degrees(.9 * si(t * w * 1.3 + f + .9) + f) if tipo != 'copo' else 0
            k = a / 128; M = cv2.getRotationMatrix2D((64, 64), g, k); M = np.diag([1, 1 - pl * (.5 + .5 * si(t * w * 1.9 + f * 2))]) @ M if pl else M; R = int(a * .75) + 2; c0 = M @ [64, 64, 1]; M[:, 2] += R - c0; x0, y0 = int(np.floor(X)) - R, int(np.floor(Y)) - R; M[:, 2] += [X - np.floor(X), Y - np.floor(Y)]
            q0 = cv2.warpAffine(z, M, (2 * R, 2 * R), flags=cv2.INTER_AREA if k > .5 else cv2.INTER_LINEAR); q0 = q0 if k > .25 else cv2.GaussianBlur(q0, (0, 0), .5); a0, b0, a1, b1 = max(0, -x0), max(0, -y0), min(2 * R, s.W - x0), min(2 * R, s.H - y0)
            if a1 <= a0 or b1 <= b0: continue
            d = x[y0 + b0:y0 + b1, x0 + a0:x0 + a1]; q0 = q0[b0:b1, a0:a1]; q0 = np.dstack([q0[..., :3], q0[..., 3] * s.fuera[y0 + b0:y0 + b1, x0 + a0:x0 + a1]]) if s.fuera is not None else q0; luz = .45 + .62 * min(1, float(s.lum[min(s.H - 1, max(0, int(Y))), min(s.W - 1, max(0, int(X)))]) * 1.7); d += (q0[..., :3] * luz - d) * q0[..., 3:]
        for px, py, vx, vy, r, a, f, w in s.motas:
            X, Y = (px + vx * t + E * .012 * si(t * w + f)) % s.W, (py + vy * t + E * .008 * si(t * w * .7 + f)) % s.H; R = int(r * 4) + 2; x0, y0 = int(X) - R, int(Y) - R
            if x0 < 0 or y0 < 0 or x0 + 2 * R >= s.W or y0 + 2 * R >= s.H: continue
            z = x[y0:y0 + 2 * R, x0:x0 + 2 * R]; yy, xx = np.ogrid[0:2 * R, 0:2 * R]; b = np.exp(-((xx + x0 - X) ** 2 + (yy + y0 - Y) ** 2) / (2 * r * r))[..., None]; z += b * a * (.55 + .45 * si(t * w * 1.6 + f)) * (30 + 190 * s.lum[int(Y), int(X)]) * np.float32([.78, .92, 1.])
        return np.clip(x, 0, 255).astype(np.uint8)
