"""Monta los vídeos de las redes a partir de guiones.json: planos de animación 3D en los que se mueve todo (movimiento/anima.py), voz, textos y música.
Verticales (1080×1920, 30 fps, subtítulos encima), rápidos de TikTok («formato»: «rapido»; cortes cada segundo y medio y palabras grandes) y largos de YouTube («formato»: «largo»; 1920×1080, 24 fps, capítulos, miniatura y subtítulos en .srt).
python monta.py <guiones.json> <id|todos> <carpeta de imágenes> <carpeta de voces> <carpeta de música> <salida>
Sale <id>.mp4, <id>.jpg (portada) y <id>.json (texto, etiquetas y fuente para publicar). Nada de fundidos: cortes limpios, siempre nítido."""
import random, json, os, re, subprocess, sys, cv2, numpy as np, onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); SR = 48000
MINIMO = 612   # segundos de un vídeo largo: en YouTube, siempre más de diez minutos
def lienzo(largo, rap=False):
    """Tamaño, ritmo y rejilla de cada formato. INI, PAUSA, CAP y FIN: segundos antes de la voz, entre páginas, de más entre capítulos y de despedida."""
    global W, H, FPS, INI, PAUSA, CAP, FIN, YY, XX, CX, CY
    W, H, FPS, INI, PAUSA, CAP, FIN = (1920, 1080, 24, .5, .5, .9, 14) if largo else (1080, 1920, 30, .06, .14, 0, 1.5) if rap else (1080, 1920, 30, .15, .42, 0, 2.6)
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); CX, CY = W / 2, H / 2
fu = lambda n, t: ImageFont.truetype(f'{AQUI}/fuentes/{n}.ttf', t)
def audio(f, sr=SR, ritmo=1.): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, *(['-af', f'atempo={ritmo:.3f}'] if ritmo != 1 else []), '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, check=True).stdout, np.float32)
RED = ort.InferenceSession(os.environ.get('PROF', f'{AQUI}/prof.onnx'))
from concurrent.futures import ThreadPoolExecutor
from viva import Viva, natural
def fondo(im):
    """Profundidad de 0 (lejos) a 1 (cerca), con los bordes de lo cercano un poco ensanchados para que la cámara no los rompa."""
    a = cv2.resize(im, (322, 588) if H > W else (588, 322)).astype(np.float32) / 255; a = ((a - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = RED.run(None, {RED.get_inputs()[0].name: a})[0].squeeze(); lo, hi = np.percentile(d, (1, 99)); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    d = cv2.resize(d, (W, H), interpolation=cv2.INTER_CUBIC); d = cv2.dilate(d, np.ones((13, 13))); return cv2.GaussianBlur(d, (0, 0), 14).astype(np.float32)
class Rollo:
    """Un plano animado (<imagen>.mp4): se lee entero y se proyecta sin saltos a lo que dure la escena. Si la escena es más larga, va algo más despacio (hasta 2,2 veces) y los fotogramas de en medio los calcula RIFE; nunca se repite ni se congela."""
    red = None
    def __init__(s, f):
        w = cv2.VideoCapture(f); s.F, s.fps, s.m = [], w.get(cv2.CAP_PROP_FPS), {}
        while True:
            ok, x = w.read()
            if not ok: break
            s.F.append(x)
    def dura(s): return (len(s.F) - 1) / s.fps
    def medio(s, a, b, t):
        if Rollo.red is None: o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get('HILOS') or os.cpu_count()); Rollo.red = ort.InferenceSession(os.environ.get('RIFE', f'{AQUI}/rife.onnx'), o)
        h, w = a.shape[:2]; H2, W2 = -(-h // 64) * 64, -(-w // 64) * 64; z = lambda x: (cv2.copyMakeBorder(x, 0, H2 - h, 0, W2 - w, cv2.BORDER_REPLICATE)[..., ::-1].astype(np.float32) / 255).transpose(2, 0, 1)[None]
        q = {i.name: v for i, v in zip(Rollo.red.get_inputs(), (z(a), z(b), np.float32([t]) if len(Rollo.red.get_inputs()[2].shape) == 1 else np.full((1, 1, H2, W2), t, np.float32)))}
        return np.clip(Rollo.red.run(None, q)[0][0].transpose(1, 2, 0)[:h, :w, ::-1] * 255, 0, 255).round().astype(np.uint8)
    def en(s, seg, total):
        """El fotograma que toca a los «seg» segundos de una escena de «total»."""
        r = min(1., max(s.dura() / max(total, .1), 1 / 2.2)); x = min(seg * r * s.fps, len(s.F) - 1.001); j = int(x); t = round((x - j) * 4) / 4      # cuartos de fotograma: no se distinguen y se calcula menos
        if t in (0, 1): return s.F[j + int(t)]
        if (j, t) not in s.m: s.m = {(j, t): s.medio(s.F[j], s.F[j + 1], t)}
        return s.m[j, t]
GRANO = [np.repeat(np.random.default_rng(i).normal(0, 1.6, (1920, 1920, 1)), 3, 2).astype(np.float32) for i in range(4)]
def llena(im, zoom=1., px=0., py=0.):
    """El plano a pantalla completa (o más de cerca), nítido."""
    r = max(W / im.shape[1], H / im.shape[0]) * zoom; an, al = W / r, H / r; x = (im.shape[1] - an) * (.5 + px); y = (im.shape[0] - al) * (.5 + py)
    x = cv2.warpAffine(im, np.float32([[r, 0, -x * r], [0, r, -y * r]]), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT); x = cv2.addWeighted(x, 1.5, cv2.GaussianBlur(x, (0, 0), 1.8), -.5, 0)
    g = GRANO[random.randrange(4)]; return cv2.add(x, np.roll(g[:H, :W], random.randrange(W), 1), dtype=cv2.CV_8U)          # un grano casi invisible: sin él, en las paredes lisas y los cielos se ven escalones de color
# Movimientos de cámara: (acercarse, a un lado, arriba o abajo); cada escena usa uno distinto de la anterior
ORDEN = dict(l.rstrip('\n').split(' | ', 1) for l in open(f'{AQUI}/movimiento.txt') if ' | ' in l and l[0] != '#'); MAPAS, HILOS = {}, ThreadPoolExecutor(int(os.environ.get('HILOS') or os.cpu_count()))
def vive(f, n):
    """¿Se mueve de verdad por dentro esta lámina con lo que pide su orden? Si apenas se nota, cuenta como fija."""
    if n not in ORDEN or not os.path.exists(f): return False
    if natural(ORDEN[n]): print(n, 'pide vídeo de verdad (paisaje, agua, tela o fuego): cuenta como fija hasta que tenga su plano', flush=True); return False
    im = cv2.imread(f); im = cv2.resize(im, (W // 3, H // 3), interpolation=cv2.INTER_AREA); v = Viva(im, ORDEN[n]); MAPAS[n] = v.crudo; F = [v(t).astype(np.int16) for t in (0, .7, 1.6, 2.9)]
    m = max(float((np.abs(a - b).max(2) > 9).mean()) for a, b in zip(F, F[1:])); print(n, 'viva' if m > .02 else 'casi quieta', round(m, 3), flush=True); return m > .02
CAMARA = [(1, 0, 0), (0, 1, .25), (-1, 0, 0), (0, -1, -.25), (.8, 0, 1), (.6, -.8, 0), (-.7, .7, 0)]
def plano(g, d, k, u, f=1., zoom=1.):
    """El fotograma en el instante u (0…1): lo cercano se mueve más que lo lejano."""
    z, x, y = CAMARA[k % 7]; s = u - .5; e = (1.075 + abs(f - 1) * .02 + z * s * .05 * f) * zoom; p = d - .45
    m = 1 / (e + z * s * .07 * p * f); dx, dy = x * s * 46 * (.35 + p) * f, y * s * 40 * (.35 + p) * f
    return cv2.remap(g, CX + (XX - CX) * m + dx, CY + (YY - CY) * m + dy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
def letras(lineas, f, y, inter, op=1., x=None, velo=0.):
    """Texto blanco con una sombra suave, centrado (o desde x): (color, transparencia) listos para poner encima."""
    c = Image.new('L', (W, H), 0); p = ImageDraw.Draw(c)
    for i, l in enumerate(lineas): p.text((W / 2 if x is None else x, y + i * inter), l, font=f, fill=255, anchor='mm' if x is None else 'lm')
    s = c.filter(ImageFilter.GaussianBlur(16)); s2 = c.filter(ImageFilter.GaussianBlur(4)); a = np.asarray(c, np.float32) / 255 * op; b = np.clip(np.asarray(s, np.float32) / 255 * 1.35 + np.asarray(s2, np.float32) / 255 * .55 + (0 if x is None else np.asarray(c.filter(ImageFilter.GaussianBlur(70)), np.float32) / 255 * 2.6) + (np.asarray(c.filter(ImageFilter.GaussianBlur(46)), np.float32) / 255 * velo if velo else 0), 0, .82) * op
    t = np.nonzero(b.max(1) > .004)[0]; r = slice(t[0], t[-1] + 1); return r, a[r][..., None], b[r][..., None]
def borroso(x): return (cv2.resize(cv2.GaussianBlur(cv2.resize(x, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 3), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) * .5 + np.float32([52, 30, 40]) * .5).astype(np.uint8)
TARJ = {}
def tarjeta(i, t):
    """La tarjeta final de los verticales: noche morada y amanecer rosa, con el arco. Va y vuelve despacio si el cierre es largo."""
    if not TARJ:
        c = cv2.VideoCapture(f'{AQUI}/tarjeta-{sum(map(ord, i)) % 2 + 1}.mp4'); q = []
        while True:
            k, f = c.read()
            if not k: break
            q.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4))
        TARJ['f'] = q; TARJ['r'] = c.get(5)
    F = TARJ['f']; n = len(F) - 1; k = int(t * TARJ['r']) % max(1, 2 * n); return F[k if k <= n else 2 * n - k]
def pon(x, capa, op=1.):
    r, a, b = capa; z = x[r].astype(np.float32); z = z * (1 - b * op) + np.float32([30, 18, 34]) * b * op * .55; x[r] = np.clip(z * (1 - a * op) + 255 * a * op, 0, 255).astype(np.uint8)
def parte(t, f, ancho):
    out, cur = [], ''
    for p in t.split():
        q = (cur + ' ' + p).strip()
        if cur and f.getlength(q) > ancho: out.append(cur); cur = p
        else: cur = q
    return out + [cur]
def equilibra(t, f, ancho):
    """Reparte el texto en líneas parecidas, sin una palabra suelta al final."""
    n = len(parte(t, f, ancho)); a, b = ancho * .4, ancho
    for _ in range(12):
        m = (a + b) / 2
        if len(parte(t, f, m)) > n: a = m
        else: b = m
    return parte(t, f, b)
def trozos(t):
    """Subtítulos cortos (de 2 a 6 palabras), que se cortan en la puntuación antes que a mitad de una idea."""
    out = []
    for f in re.split(r'(?<=[.!?…:;,])\s+', t):
        P = f.split(); n = max(1, round(len(P) / 4.6 + .2)); k = [round(i * len(P) / n) for i in range(n + 1)]; out += [' '.join(P[a:b]) for a, b in zip(k, k[1:])]
    i = 0
    while i < len(out):                                                                             # una palabra sola se une a la vecina si cabe
        if len(out[i].split()) == 1 and len(out) > 1:
            j = i + 1 if i + 1 < len(out) and out[i][-1] not in '.!?…' else i - 1
            if j >= 0 and len((out[i] + out[j]).split()) <= 5: a, b = sorted((i, j)); out[a:b + 1] = [out[a] + ' ' + out[b]]; i = max(0, a - 1); continue
        i += 1
    return out
def golpes(t):
    """Para TikTok: de una a tres palabras cada vez."""
    out = []
    for f in re.split(r'(?<=[.!?…:;,])\s+', t):
        cur = []
        for p in f.split():
            if cur and (len(cur) == 3 or len(' '.join(cur + [p])) > 15): out.append(' '.join(cur)); cur = []
            cur.append(p)
        if len(cur) == 1 and len(cur[0]) < 4 and out and out[-1][-1] not in '.!?…:;,': out[-1] += ' ' + cur[0]
        else: out.append(' '.join(cur))
    return out
class Placa:
    """Texto grande sobre una placa redondeada, que entra con un pequeño salto."""
    def __init__(s, lineas, f, y, tinta, papel):
        an = int(max(f.getlength(l) for l in lineas)) + 84; al = int(f.size * 1.16); h = al * len(lineas) + 52; c = Image.new('RGBA', (an + 60, h + 60), (0, 0, 0, 0)); b = Image.new('L', c.size, 0)
        ImageDraw.Draw(b).rounded_rectangle((30, 38, 30 + an, 38 + h), 40, fill=120); c.putalpha(b.filter(ImageFilter.GaussianBlur(12))); p = ImageDraw.Draw(c); p.rounded_rectangle((30, 30, 30 + an, 30 + h), 40, fill=(*papel, 255))
        for i, l in enumerate(lineas): p.text((30 + an / 2, 30 + 26 + al * (i + .5)), l, font=f, fill=(*tinta, 255), anchor='mm')
        s.c = np.asarray(c).astype(np.float32)[..., [2, 1, 0, 3]]; s.y = y; s.v = {}
    def pon(s, x, t, op=1.):
        e = .8 if t < .034 else 1.05 if t < .1 else 1.
        if e not in s.v: a = cv2.resize(s.c, None, fx=e, fy=e, interpolation=cv2.INTER_AREA if e < 1 else cv2.INTER_CUBIC) if e != 1 else s.c; s.v[e] = np.clip(a, 0, 255)
        a = s.v[e]; h, w = a.shape[:2]; X, Y = (W - w) // 2, int(s.y - h / 2); r = x[Y:Y + h, max(X, 0):max(X, 0) + min(w, W)]; a = a[:, max(-X, 0):max(-X, 0) + r.shape[1]]; m = a[..., 3:] / 255 * op; r[:] = np.clip(r * (1 - m) + a[..., :3] * m, 0, 255).astype(np.uint8)
def tiempos(w, T):
    """Cuándo empieza cada trozo: por letras, ajustado al hueco de silencio más cercano."""
    n = sum(map(len, T)); h = int(.02 * SR); e = np.sqrt((w[:len(w) // h * h].reshape(-1, h) ** 2).mean(1)); e = np.convolve(e, np.ones(5) / 5, 'same'); D = len(w) / SR; out, acu = [0.], 0
    for t in T[:-1]:
        acu += len(t); c = acu / n * D; r = .5 if t[-1] in '.!?…:;,' else .12; a, b = int(max(c - r, out[-1] + .25) / .02), int(min(c + r, D - .2) / .02)
        out.append((a + int(np.argmin(e[a:b] + 1e-3 * np.abs(np.arange(a, b) - c / .02)))) * .02 if b > a else c)
    return out + [D]
def reloj(t, coma=False): h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60; return f'{h:02d}:{m:02d}:{s:06.3f}'.replace('.', ',') if coma else (f'{h}:{m:02d}:{int(s):02d}' if h else f'{m}:{int(s):02d}')
def miniatura(im, texto, sal):
    """Miniatura de YouTube (1280×720): la imagen y de dos a cuatro palabras grandes a la izquierda, con una sombra que sale del borde."""
    a = np.clip((np.linspace(1, 0, W) * 1.25 - .28), 0, .72)[None, :, None]; x = (im.astype(np.float32) * (1 - a) + np.float32([34, 18, 26]) * a).astype(np.uint8); f = fu('fraunces', 176); l = equilibra(texto, f, W * .56)
    pon(x, letras(l, f, H / 2 - (len(l) - 1) * 92, 184, 1., 96)); cv2.imwrite(sal, cv2.resize(x, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 93])
class Lluvia:
    """Lluvia que cae sobre la imagen: tres cortinas de gotas, de lejos a cerca, que se repiten sin que se note."""
    def __init__(s):
        r = np.random.default_rng(8); s.c = []; h = H + H // 2
        for n, lar, gor, vel, al in ((900, 26, 1, 1300, .20), (420, 52, 2, 2000, .24), (90, 110, 3, 2900, .20)):
            z = np.zeros((h, W), np.uint8)
            for x, y, q in zip(r.integers(0, W, n), r.integers(0, h, n), r.uniform(.6, 1.3, n)):
                for dy in (0, -h): cv2.line(z, (int(x), int(y + dy)), (int(x - lar * q * .09), int(y + dy + lar * q)), int(150 + 105 * r.random()), gor, cv2.LINE_AA)
            s.c.append((cv2.GaussianBlur(z, (0, 0), .7 + gor * .35), vel, al))
    def __call__(s, x, t):
        o = x.astype(np.float32); h = H + H // 2
        for z, vel, al in s.c:
            d = int(vel * t) % h; a = np.roll(z, (d, -int(vel * t * .09) % W), (0, 1))[:H].astype(np.float32)[..., None] / 255 * al; o = o * (1 - a) + np.float32([246, 240, 232]) * a
        return np.clip(o, 0, 255).astype(np.uint8)
def hace(g, IM, VO, MU, SAL):
    LG, RP = g.get('formato') == 'largo', g.get('formato') == 'rapido'; lienzo(LG, RP); voz, t0, esc = [np.zeros(int(INI * SR), np.float32)], INI, []
    global PAUSA; ritmo = 1.06 if RP else 1.
    if LG:                                                                                          # en YouTube, nunca menos de 10 minutos: primero la voz va un poco más serena (hasta un 6 %) y lo que falte se reparte en silencios entre páginas
        n = len(g['escenas']); habla = sum(len(audio(f"{VO}/{g['quien']}/{e['voz']}.ogg")) for e in g['escenas']) / SR; fijo = INI + FIN + n * PAUSA + CAP * sum('capitulo' in e for e in g['escenas'][1:]) + sum(e.get('pausa', 0) for e in g['escenas'])
        if habla + fijo < MINIMO: ritmo = max(.94, habla / (MINIMO - fijo)); PAUSA += max(0, MINIMO - fijo - habla / ritmo) / n; assert PAUSA < 1.7, ('guion corto', g['id'], habla + fijo)
    for e in g['escenas']:
        if e.get('capitulo') and esc: voz.append(np.zeros(int(CAP * SR), np.float32)); t0 += CAP
        w = audio(f"{VO}/{g['quien']}/{e['voz']}.ogg", ritmo=ritmo); T = (golpes if RP else trozos)(e['texto']); q = tiempos(w, T); esc.append(dict(a=t0 if esc else 0., subs=[(t0 + x, t0 + y, s) for x, y, s in zip(q, q[1:], T)], im=e['imagen'], cap=e.get('capitulo'), clave=e.get('clave'), efecto=e.get('efecto'), voz=t0)); calla = PAUSA + e.get('pausa', 0); voz += [w, np.zeros(int(calla * SR), np.float32)]; t0 += len(w) / SR + calla
    fin = t0 - PAUSA + .35; dur = fin + FIN; tapa = dur; voz = np.concatenate(voz)
    if g.get('marca'):                                                                              # la frase de la app, dicha sobre la tarjeta final
        w = audio(f"{VO}/{g['quien']}/{g['marca']['voz']}.ogg", ritmo=ritmo); a = fin + (.9 if LG else .3); dur = max(dur, a + len(w) / SR + (.7 if RP else 1.1)); voz = np.concatenate([voz, np.zeros(max(0, int(a * SR) - len(voz)), np.float32)])[:int(a * SR)]; voz = np.concatenate([voz, w])
    voz = np.concatenate([voz, np.zeros(int(dur * SR) + SR, np.float32)])[:int(dur * SR)]
    for a, b in zip(esc, esc[1:]): a['b'] = b['a'] = b['a'] - PAUSA * .5 - (CAP * .6 if b['cap'] else 0)                                          # el corte, en medio del silencio
    assert not LG or 600 < dur < 1800, (g['id'], dur)
    esc[-1]['b'] = tapa; N = round(dur * FPS); d = f"{SAL}/{g['id']}"
    sub, gan, mar = fu('inter', 62), fu('fraunces', 104), fu('fraunces', 132)
    if LG:                                                                                          # abajo a la izquierda: el título al empezar, el de cada capítulo y las frases clave
        tit, cap, cla = fu('fraunces', 100), fu('fraunces', 72), fu('fraunces', 60); capas, gl = [], equilibra(g['titulo'], tit, 1250); abajo = lambda t, f, i, an=1250: (lambda l: letras(l, f, 940 - (len(l) - 1) * i, i, 1., 110))(equilibra(t, f, an))
        for k, e in enumerate(esc):
            c = [(1., 6., letras(gl, tit, 930 - (len(gl) - 1) * 112, 112, 1., 110))] if not k else [(e['a'] + .35, e['a'] + 4.4, abajo(e['cap'], cap, 84))] if e['cap'] else []
            if e['clave']: c.append((max(e['voz'] + 1., c[0][1] + .4 if c else 0), e['b'] - .3, abajo(e['clave'], cla, 72)))
            capas.append(c)
        fm = fu('inter', 46); lm = equilibra(g['marca']['texto'], fm, 1000) if g.get('marca') else ['Bienestar y calma, en español.']
        cierre = [letras(['Querencia'], fu('fraunces', 150), 330, 0, 1., 110), letras(lm + ['Gratis en Google Play'], fm, 470, 66, 1., 114)]
        open(f'{d}.srt', 'w').write('\n'.join(f"{i + 1}\n{reloj(a, 1)} --> {reloj(b, 1)}\n{x}\n" for i, (a, b, x) in enumerate(x for e in esc for x in e['subs'])))
        g['descripcion'] = g.get('descripcion', g['texto']).replace('{INDICE}', '\n'.join(f"{reloj(e['a'] if k else 0)} {e['cap']}" for k, e in enumerate(esc) if e['cap']))
    else: capas = [[(a, b, letras(equilibra(s.rstrip(',;:'), sub, 860), sub, 1392, 78)) for a, b, s in e['subs']] for e in esc]; gl = equilibra(g['gancho'], gan, 900); hg = letras(gl, gan, 470 - (len(gl) - 1) * 58, 116, velo=1.9)      # con velo: el título se lee también sobre flores o cielo claro
    if RP:                                                                                          # TikTok: el gancho en coral arriba, las palabras en crema, y un corte de encuadre cada segundo y medio
        tinta, crema, coral = (52, 26, 48), (253, 247, 236), [(107, 79, 160), (190, 72, 112)][sum(map(ord, g['id'])) % 2]; fp = fu('inter-negra', 92); fg = fu('fraunces', 108)
        capas = [[(a, b, Placa(equilibra(x.rstrip(',;:'), fp, 830), fp, 1400, tinta, crema)) for a, b, x in e['subs']] for e in esc]; hg = Placa(equilibra(g['gancho'], fg, 820), fg, 520, (255, 255, 255), coral)
        for e in esc: n = max(1, round((e['b'] - e['a']) / 1.6)); e['cortes'] = [e['a'] + (e['b'] - e['a']) * i / n for i in range(1, n)]
    if not LG: fm = fu('inter', 52); lm = equilibra(g['marca']['texto'], fm, 820) if g.get('marca') else ['Bienestar y calma, en español.']; cierre = [letras(['Querencia'], mar, 720, 0), letras(lm, fm, 860, 72), letras(['Gratis en Google Play'], fu('inter', 44), 860 + 72 * len(lm) + 40, 0, .85)]      # la fuente del estudio va solo en la descripción, nunca en pantalla
    peso = ['-crf', '18'] if not LG else ['-crf', '19', '-maxrate', f'{int(90e3 * 8 / dur - 200)}k', '-bufsize', f'{int(180e3 * 8 / dur)}k']      # los largos, por debajo de 95 MB
    v = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', *peso, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', f'{d}.v.mp4'], stdin=subprocess.PIPE)
    k, listo, llueve = 0, None, None
    for i in range(N):
        t = i / FPS
        while k + 1 < len(esc) and t >= esc[k]['b']: k += 1
        e = esc[k]; s = t if t <= tapa else max(e['a'], 2 * tapa - t)                                    # bajo la tarjeta, el último plano vuelve despacio hacia atrás
        if listo != k and os.path.exists(f"{IM}/{e['im']}.mp4"):
            ro = Rollo(f"{IM}/{e['im']}.mp4"); listo = k; assert ro.dura() * 1.6 >= e['b'] - e['a'] - .2, ('plano corto', e['im'], ro.dura(), e['b'] - e['a'])
            if LG and k == g.get('portada', 0): miniatura(llena(ro.F[0]), g['miniatura'], f'{d}.jpg')
        elif listo != k:
            ro = None; im = cv2.imread(f"{IM}/{e['im']}.webp"); r = max(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, None, fx=r, fy=r, interpolation=cv2.INTER_LANCZOS4); y, x = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2; im = im[y:y + H, x:x + W]
            im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0); pr = fondo(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); listo = k; vv = Viva(im, ORDEN[e['im']], k + 3, {n: cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1) for n, m in MAPAS[e['im']].items()}) if e['im'] in MAPAS else None; pedidos = {}
            if LG and k == g.get('portada', 0): miniatura(im, g['miniatura'], f'{d}.jpg')
        if ro:                                                                                      # en TikTok, además, un corte de encuadre cada segundo y medio
            z = (1., 1.28, 1.1, 1.4)[sum(t >= c for c in e['cortes']) % 4] if RP else 1.; x = llena(ro.en(s - e['a'], e['b'] - e['a']), z, 0, .1 if z > 1 else 0)
        else:
            def saca(i, e=e, k=k, im=im, pr=pr, vv=vv):
                t = i / FPS; s = t if t <= tapa else max(e['a'], 2 * tapa - t); g = vv(t - esc[0]['a']) if vv else im                       # la lámina vive por dentro mientras la cámara se mueve por fuera
                if RP: j = sum(t >= c for c in e['cortes']); c = [e['a'], *e['cortes'], e['b']]; return plano(g, pr, k + j, min(1, (t - c[j]) / max(c[j + 1] - c[j], .1)), 1.7, (1., 1.3, 1.12, 1.42)[j % 4])
                return plano(g, pr, k, (s - e['a']) / (e['b'] - e['a']))
            for j in range(i, min(N, i + HILOS._max_workers * 2)):
                if j not in pedidos and (k == len(esc) - 1 or j / FPS < e['b']): pedidos[j] = HILOS.submit(saca, j)
            x = pedidos.pop(i).result()
        if e['efecto'] == 'lluvia': llueve = llueve or Lluvia(); x = llueve(x, t)
        if t >= fin - .3: q = min(1, (t - fin + .3) / .5); x = cv2.addWeighted(x, 1 - q, borroso(x) if LG or not os.path.exists(f"{AQUI}/tarjeta-{sum(map(ord, g['id'])) % 2 + 1}.mp4") else tarjeta(g['id'], t - fin + .3), q, 0); [pon(x, c, q) for c in cierre]
        elif RP:
            for a, b, c in capas[k]:
                if a <= t < b: c.pon(x, t - a)
            if t < 2.3: hg.pon(x, t + .2, min(1, (2.3 - t) / .15))
        else:
            for a, b, c in capas[k]:
                if a <= t < b: pon(x, c, min(1, (t - a) / .5, (b - t) / .4) if LG else min(1, (t - a) / .1 + .35))
        if not LG and not RP and t < 3.1 and k == 0: pon(x, hg, min(1, (3.1 - t) / .25))
        if not LG and i == int((.7 if RP else 1.2) * FPS): cv2.imwrite(f'{d}.jpg', x, [cv2.IMWRITE_JPEG_QUALITY, 92])
        v.stdin.write(x.tobytes())
    v.stdin.close(); assert v.wait() == 0
    amb = next((f'{MU}/{f}' for f in sorted(os.listdir(MU), reverse=True) if g.get('ambiente') and f.startswith(g['ambiente'] + '-v')), None)                     # el sonido del lugar manda y la música queda detrás
    mus = next(f'{MU}/{f}' for f in sorted(os.listdir(MU), reverse=True) if f.startswith(g['musica'])); voz.astype(np.float32).tofile(f'{d}.f32')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{d}.v.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', f'{d}.f32', '-stream_loop', '-1', '-i', mus, *(['-stream_loop', '-1', '-i', amb] if amb else []), '-filter_complex',
        f"[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2.2:attack=15:release=220,loudnorm=I=-16:TP=-2:LRA=9,aresample={SR},aformat=channel_layouts=stereo,asplit[v][s];[2:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{dur:.2f},loudnorm=I={-33 if amb else -23 if RP else -26}:TP=-6,aresample={SR},afade=t=in:d=0.6,afade=t=out:st={dur - 1.6:.2f}:d=1.6[m];"
        f"[m][s]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=500[n];" + (f"[3:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{dur:.2f},loudnorm=I=-25:TP=-6,aresample={SR},afade=t=in:d=3,afade=t=out:st={dur - 5:.2f}:d=5[r];[v][n][r]amix=inputs=3" if amb else "[v][n]amix=inputs=2") + f":duration=first:normalize=0,alimiter=limit=0.9,atrim=0:{dur:.2f}[a]", '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', f'{d}.tmp.mp4'], check=True)
    os.replace(f'{d}.tmp.mp4', f'{d}.mp4'); [os.remove(f'{d}{x}') for x in ('.v.mp4', '.f32')]
    json.dump({k: g[k] for k in ('id', 'formato', 'titulo', 'gancho', 'texto', 'descripcion', 'etiquetas', 'fuente') if k in g} | dict(dur=round(dur, 1)), open(f'{d}.json', 'w'), ensure_ascii=False, indent=1); print(g['id'], round(dur, 1), 's', flush=True)
if __name__ == '__main__':
    G, cual, IM, VO, MU, SAL = sys.argv[1:7]; os.makedirs(SAL, exist_ok=True)
    pide = False
    for g in json.load(open(G)):
        if cual not in ('todos', g['id']) or os.path.exists(f"{SAL}/{g['id']}.mp4"): continue
        lienzo(g.get('formato') == 'largo', g.get('formato') == 'rapido')
        fijas = [not os.path.exists(f"{IM}/{e['imagen']}.mp4") and not vive(f"{IM}/{e['imagen']}.webp", e['imagen']) for e in g['escenas']]                    # casi todo es vídeo: como mucho una lámina fija de cada cuatro planos, nunca dos seguidas ni la primera
        if cual in ('todos', g['id']) and not os.environ.get('FIJAS') and (sum(fijas) > len(fijas) / 4 or fijas[0] or any(a and b for a, b in zip(fijas, fijas[1:]))): print(g['id'], 'faltan planos animados:', sum(fijas), 'de', len(fijas)); pide = pide or cual == g['id']; continue
        f = [f"{IM}/{e['imagen']}.webp" for e in g['escenas']] + [f"{VO}/{g['quien']}/{e['voz']}.ogg" for e in g['escenas'] + [y for y in [g.get('marca')] if y]]; no = [x for x in f if not os.path.exists(x)]
        if no: print(g['id'], 'faltan', len(no), no[:2]); pide = pide or cual == g['id']; continue
        hace(g, IM, VO, MU, SAL)
    if pide: sys.exit(f'{cual}: no se monta, faltan piezas')
