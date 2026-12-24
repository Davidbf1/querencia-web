"""Monta los vídeos de las redes a partir de guiones.json: imágenes 3D con cámara que se mueve en profundidad, voz, textos y música.
Verticales (1080×1920, 30 fps, subtítulos encima) y largos de YouTube («formato»: «largo»; 1920×1080, 24 fps, capítulos, miniatura y subtítulos en .srt).
python monta.py <guiones.json> <id|todos> <carpeta de imágenes> <carpeta de voces> <carpeta de música> <salida>
Sale <id>.mp4, <id>.jpg (portada) y <id>.json (texto, etiquetas y fuente para publicar). Nada de fundidos: cortes limpios, siempre nítido."""
import json, os, re, subprocess, sys, cv2, numpy as np, onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); SR = 48000
MINIMO = 496   # segundos de un vídeo largo
def lienzo(largo):
    """Tamaño, ritmo y rejilla de cada formato. INI, PAUSA, CAP y FIN: segundos antes de la voz, entre páginas, de más entre capítulos y de despedida."""
    global W, H, FPS, INI, PAUSA, CAP, FIN, YY, XX, CX, CY
    W, H, FPS, INI, PAUSA, CAP, FIN = (1920, 1080, 24, .5, .5, .9, 14) if largo else (1080, 1920, 30, .15, .42, 0, 2.6)
    YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); CX, CY = W / 2, H / 2
fu = lambda n, t: ImageFont.truetype(f'{AQUI}/fuentes/{n}.ttf', t)
def audio(f, sr=SR, ritmo=1.): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, *(['-af', f'atempo={ritmo:.3f}'] if ritmo != 1 else []), '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, check=True).stdout, np.float32)
RED = ort.InferenceSession(os.environ.get('PROF', f'{AQUI}/prof.onnx'))
def fondo(im):
    """Profundidad de 0 (lejos) a 1 (cerca), con los bordes de lo cercano un poco ensanchados para que la cámara no los rompa."""
    a = cv2.resize(im, (322, 588) if H > W else (588, 322)).astype(np.float32) / 255; a = ((a - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    d = RED.run(None, {RED.get_inputs()[0].name: a})[0].squeeze(); lo, hi = np.percentile(d, (1, 99)); d = np.clip((d - lo) / (hi - lo + 1e-6), 0, 1)
    d = cv2.resize(d, (W, H), interpolation=cv2.INTER_CUBIC); d = cv2.dilate(d, np.ones((13, 13))); return cv2.GaussianBlur(d, (0, 0), 14).astype(np.float32)
# Movimientos de cámara: (acercarse, a un lado, arriba o abajo); cada escena usa uno distinto de la anterior
CAMARA = [(1, 0, 0), (0, 1, .25), (-1, 0, 0), (0, -1, -.25), (.8, 0, 1), (.6, -.8, 0), (-.7, .7, 0)]
def plano(g, d, k, u):
    """El fotograma en el instante u (0…1): lo cercano se mueve más que lo lejano."""
    z, x, y = CAMARA[k % 7]; s = u - .5; e = 1.075 + z * s * .05; p = d - .45
    m = 1 / (e + z * s * .07 * p); dx, dy = x * s * 46 * (.35 + p), y * s * 40 * (.35 + p)
    return cv2.remap(g, CX + (XX - CX) * m + dx, CY + (YY - CY) * m + dy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
def letras(lineas, f, y, inter, op=1., x=None):
    """Texto blanco con una sombra suave, centrado (o desde x): (color, transparencia) listos para poner encima."""
    c = Image.new('L', (W, H), 0); p = ImageDraw.Draw(c)
    for i, l in enumerate(lineas): p.text((W / 2 if x is None else x, y + i * inter), l, font=f, fill=255, anchor='mm' if x is None else 'lm')
    s = c.filter(ImageFilter.GaussianBlur(16)); s2 = c.filter(ImageFilter.GaussianBlur(4)); a = np.asarray(c, np.float32) / 255 * op; b = np.clip(np.asarray(s, np.float32) / 255 * 1.35 + np.asarray(s2, np.float32) / 255 * .55 + (0 if x is None else np.asarray(c.filter(ImageFilter.GaussianBlur(70)), np.float32) / 255 * 2.6), 0, .82) * op
    t = np.nonzero(b.max(1) > .004)[0]; r = slice(t[0], t[-1] + 1); return r, a[r][..., None], b[r][..., None]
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
    LG = g.get('formato') == 'largo'; lienzo(LG); voz, t0, esc = [np.zeros(int(INI * SR), np.float32)], INI, []
    global PAUSA; ritmo = 1.
    if LG:                                                                                          # en YouTube, nunca menos de 8 minutos: primero la voz va un poco más serena (hasta un 6 %) y lo que falte se reparte en silencios entre páginas
        n = len(g['escenas']); habla = sum(len(audio(f"{VO}/{g['quien']}/{e['voz']}.ogg")) for e in g['escenas']) / SR; fijo = INI + FIN + n * PAUSA + CAP * sum('capitulo' in e for e in g['escenas'][1:]) + sum(e.get('pausa', 0) for e in g['escenas'])
        if habla + fijo < MINIMO: ritmo = max(.94, habla / (MINIMO - fijo)); PAUSA += max(0, MINIMO - fijo - habla / ritmo) / n; assert PAUSA < 1.7, ('guion corto', g['id'], habla + fijo)
    for e in g['escenas']:
        if e.get('capitulo') and esc: voz.append(np.zeros(int(CAP * SR), np.float32)); t0 += CAP
        w = audio(f"{VO}/{g['quien']}/{e['voz']}.ogg", ritmo=ritmo); T = trozos(e['texto']); q = tiempos(w, T); esc.append(dict(a=t0 if esc else 0., subs=[(t0 + x, t0 + y, s) for x, y, s in zip(q, q[1:], T)], im=e['imagen'], cap=e.get('capitulo'), clave=e.get('clave'), efecto=e.get('efecto'), voz=t0)); calla = PAUSA + e.get('pausa', 0); voz += [w, np.zeros(int(calla * SR), np.float32)]; t0 += len(w) / SR + calla
    fin = t0 - PAUSA + .35; dur = fin + FIN; voz.append(np.zeros(int((dur - t0 + .2) * SR), np.float32)); voz = np.concatenate(voz)[:int(dur * SR)]
    for a, b in zip(esc, esc[1:]): a['b'] = b['a'] = b['a'] - PAUSA * .5 - (CAP * .6 if b['cap'] else 0)                                          # el corte, en medio del silencio
    assert not LG or 480 < dur < 1800, (g['id'], dur)
    esc[-1]['b'] = dur; N = round(dur * FPS); d = f"{SAL}/{g['id']}"
    sub, gan, mar, pie = fu('inter', 62), fu('fraunces', 104), fu('fraunces', 132), fu('inter', 40); fue = g['fuente'][1:] if g['fuente'][0] == '=' else 'Fuente: ' + re.sub(r' · doi\S+', '', g['fuente']).replace(' · ', '; ')
    if LG:                                                                                          # abajo a la izquierda: el título al empezar, el de cada capítulo y las frases clave
        tit, cap, cla = fu('fraunces', 100), fu('fraunces', 72), fu('fraunces', 60); capas, gl = [], equilibra(g['titulo'], tit, 1250); abajo = lambda t, f, i, an=1250: (lambda l: letras(l, f, 940 - (len(l) - 1) * i, i, 1., 110))(equilibra(t, f, an))
        for k, e in enumerate(esc):
            c = [(1., 6., letras(gl, tit, 930 - (len(gl) - 1) * 112, 112, 1., 110))] if not k else [(e['a'] + .35, e['a'] + 4.4, abajo(e['cap'], cap, 84))] if e['cap'] else []
            if e['clave']: c.append((max(e['voz'] + 1., c[0][1] + .4 if c else 0), e['b'] - .3, abajo(e['clave'], cla, 72)))
            capas.append(c)
        cierre = [letras(['Querencia'], fu('fraunces', 150), 330, 0, 1., 110), letras(['Bienestar y calma, en español.', 'Gratis en Google Play.'], fu('inter', 46), 470, 66, 1., 114), letras(equilibra(fue, pie, 760), pie, 700, 54, .85, 114)]
        open(f'{d}.srt', 'w').write('\n'.join(f"{i + 1}\n{reloj(a, 1)} --> {reloj(b, 1)}\n{x}\n" for i, (a, b, x) in enumerate(x for e in esc for x in e['subs'])))
        g['texto'] += '\n\n' + '\n'.join(f"{reloj(e['a'] if k else 0)} {e['cap']}" for k, e in enumerate(esc) if e['cap'])
    else: capas = [[(a, b, letras(equilibra(s.rstrip(',;:'), sub, 860), sub, 1392, 78)) for a, b, s in e['subs']] for e in esc]; gl = equilibra(g['gancho'], gan, 900); hg = letras(gl, gan, 470 - (len(gl) - 1) * 58, 116)
    if not LG: cierre = [letras(['Querencia'], mar, 800, 0), letras(['Bienestar y calma, en español.', 'Gratis en Google Play.'], fu('inter', 50), 935, 70), letras(equilibra(fue, pie, 860), pie, 1660, 54, .85)]
    peso = ['-crf', '18'] if not LG else ['-crf', '19', '-maxrate', f'{int(90e3 * 8 / dur - 200)}k', '-bufsize', f'{int(180e3 * 8 / dur)}k']      # los largos, por debajo de 95 MB
    v = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', *peso, '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', f'{d}.v.mp4'], stdin=subprocess.PIPE)
    k, listo, llueve = 0, None, None
    for i in range(N):
        t = i / FPS
        while k + 1 < len(esc) and t >= esc[k]['b']: k += 1
        e = esc[k]
        if listo != k:
            im = cv2.imread(f"{IM}/{e['im']}.webp"); r = max(W / im.shape[1], H / im.shape[0]); im = cv2.resize(im, None, fx=r, fy=r, interpolation=cv2.INTER_LANCZOS4); y, x = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2; im = im[y:y + H, x:x + W]
            im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0); pr = fondo(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)); listo = k
            if LG and k == g.get('portada', 0): miniatura(im, g['miniatura'], f'{d}.jpg')
        x = plano(im, pr, k, (t - e['a']) / (e['b'] - e['a']))
        if e['efecto'] == 'lluvia': llueve = llueve or Lluvia(); x = llueve(x, t)
        if t >= fin - .3: q = min(1, (t - fin + .3) / .5); x = (x.astype(np.float32) * (1 - .5 * q) + np.float32([52, 30, 40]) * .5 * q).astype(np.uint8); [pon(x, c, q) for c in cierre]
        else:
            for a, b, c in capas[k]:
                if a <= t < b: pon(x, c, min(1, (t - a) / .5, (b - t) / .4) if LG else min(1, (t - a) / .1 + .35))
        if not LG and t < 3.1 and k == 0: pon(x, hg, min(1, (3.1 - t) / .25))
        if not LG and i == int(1.2 * FPS): cv2.imwrite(f'{d}.jpg', x, [cv2.IMWRITE_JPEG_QUALITY, 92])
        v.stdin.write(x.tobytes())
    v.stdin.close(); assert v.wait() == 0
    amb = next((f'{MU}/{f}' for f in sorted(os.listdir(MU), reverse=True) if g.get('ambiente') and f.startswith(g['ambiente'] + '-v')), None)                     # el sonido del lugar manda y la música queda detrás
    mus = next(f'{MU}/{f}' for f in sorted(os.listdir(MU), reverse=True) if f.startswith(g['musica'])); voz.astype(np.float32).tofile(f'{d}.f32')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{d}.v.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', f'{d}.f32', '-stream_loop', '-1', '-i', mus, *(['-stream_loop', '-1', '-i', amb] if amb else []), '-filter_complex',
        f"[1:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2.2:attack=15:release=220,loudnorm=I=-16:TP=-2:LRA=9,aresample={SR},aformat=channel_layouts=stereo,asplit[v][s];[2:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{dur:.2f},loudnorm=I={-33 if amb else -26}:TP=-6,aresample={SR},afade=t=in:d=0.6,afade=t=out:st={dur - 1.6:.2f}:d=1.6[m];"
        f"[m][s]sidechaincompress=threshold=0.03:ratio=3:attack=40:release=500[n];" + (f"[3:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{dur:.2f},loudnorm=I=-25:TP=-6,aresample={SR},afade=t=in:d=3,afade=t=out:st={dur - 5:.2f}:d=5[r];[v][n][r]amix=inputs=3" if amb else "[v][n]amix=inputs=2") + f":duration=first:normalize=0,alimiter=limit=0.9,atrim=0:{dur:.2f}[a]", '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', f'{d}.tmp.mp4'], check=True)
    os.replace(f'{d}.tmp.mp4', f'{d}.mp4'); [os.remove(f'{d}{x}') for x in ('.v.mp4', '.f32')]
    json.dump({k: g[k] for k in ('id', 'formato', 'titulo', 'gancho', 'texto', 'etiquetas', 'fuente') if k in g} | dict(dur=round(dur, 1)), open(f'{d}.json', 'w'), ensure_ascii=False, indent=1); print(g['id'], round(dur, 1), 's', flush=True)
if __name__ == '__main__':
    G, cual, IM, VO, MU, SAL = sys.argv[1:7]; os.makedirs(SAL, exist_ok=True)
    pide = False
    for g in json.load(open(G)):
        f = [f"{IM}/{e['imagen']}.webp" for e in g['escenas']] + [f"{VO}/{g['quien']}/{e['voz']}.ogg" for e in g['escenas']]; no = [x for x in f if not os.path.exists(x)]
        if cual not in ('todos', g['id']) or os.path.exists(f"{SAL}/{g['id']}.mp4"): continue
        if no: print(g['id'], 'faltan', len(no), no[:2]); pide = pide or cual == g['id']; continue
        hace(g, IM, VO, MU, SAL)
    if pide: sys.exit(f'{cual}: no se monta, faltan piezas')
