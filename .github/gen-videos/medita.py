# Figura de frente con esqueleto: posturas de meditación/mindfulness y transiciones con movimiento real (no fundido).
# Cada profesor/a se dibuja directamente con su piel y su pelo (sin recolorear): mono negro sobre fondo claro.
import math, os, sys, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 480; K = 2
BG = (242, 236, 246); MAT = (214, 196, 222); MATL = (190, 168, 202)
SUIT = (44, 43, 56); SUITL = (66, 64, 82); SUITL2 = (32, 31, 42); OUT = (22, 21, 30)
L = dict(torso=100, cuello=26, cab=17, hombro=26, cadera=15, brazo=55, ante=51, muslo=82, tibia=78)

PERS = {
    '':      dict(piel=(246, 214, 196), pelo=(96, 60, 52), trenza=True, ojos=(92, 60, 58), boca=(196, 112, 112)),
    'awa':   dict(piel=(150, 98, 68), pelo=(30, 22, 22), trenza=True, ojos=(40, 24, 22), boca=(206, 96, 104)),
    'kofi':  dict(piel=(142, 92, 64), pelo=(26, 20, 20), trenza=False, rizo=True, ojos=(36, 22, 20), boca=(176, 92, 92)),
    'hugo':  dict(piel=(242, 206, 182), pelo=(204, 164, 96), trenza=False, ojos=(86, 62, 56), boca=(184, 106, 104)),
    'wei':   dict(piel=(232, 196, 156), pelo=(28, 24, 26), trenza=False, ojos=(56, 40, 36), boca=(186, 106, 100)),
    'freya': dict(piel=(246, 218, 200), pelo=(172, 74, 42), trenza=True, ojos=(92, 62, 56), boca=(200, 110, 110)),
}

def rad(a): return math.radians(a)
def pt(p, a, l): return (p[0] + math.cos(rad(a)) * l, p[1] + math.sin(rad(a)) * l)
def ang(p, q): return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))

def ik(root, target, l1, l2, flex):
    """Ángulos (brazo, antebrazo) para llegar a target; flex=+1/-1 elige hacia dónde se dobla el codo/rodilla."""
    d = min(math.dist(root, target), l1 + l2 - 0.5)
    base = ang(root, target)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    a1 = base + flex * math.degrees(math.acos(max(-1, min(1, c))))
    e = pt(root, a1, l1)
    return a1, ang(e, target)

def esqueleto(J, resp=0.0):
    """J: cadera (x,y), tronco, cabeza y ángulos de cada hueso → puntos."""
    tl = L['torso'] * (1 + 0.012 * resp) * J.get('esc', 1.0)
    hip = J['cadera']; t = J['tronco']
    cuello = pt(hip, t, tl)
    perp = t - 90
    w = J.get('w', 1.0)
    hw = L['hombro'] * (1 + 0.008 * resp) * w
    P = dict(cadera=hip, cuello=cuello,
             hI=pt(cuello, perp, hw), hD=pt(cuello, perp + 180, hw),
             cI=pt(hip, perp, L['cadera'] * w), cD=pt(hip, perp + 180, L['cadera'] * w))
    P['cabeza'] = pt(cuello, J['cab'], L['cuello'] * J.get('esc', 1.0))
    for s in 'ID':
        P['codo' + s] = pt(P['h' + s], J['brazo' + s], L['brazo'])
        P['mano' + s] = pt(P['codo' + s], J['ante' + s], L['ante'])
        P['rod' + s] = pt(P['c' + s], J['muslo' + s], L['muslo'])
        P['pie' + s] = pt(P['rod' + s], J['tibia' + s], L['tibia'])
    return P

def pose(cadera, tronco, cab, manos, pies, flexb=(1, -1), flexp=(-1, 1), rodillas=None, esc=1.0):
    """Define una postura por dónde están las manos y los pies (cinemática inversa); rodillas: dónde caen (piernas cruzadas)."""
    J = dict(cadera=cadera, tronco=tronco, cab=cab, esc=esc)
    P = esqueleto(dict(J, **{k: 0 for k in ['brazoI', 'anteI', 'brazoD', 'anteD', 'musloI', 'tibiaI', 'musloD', 'tibiaD']}))
    for i, s in enumerate('ID'):
        J['brazo' + s], J['ante' + s] = ik(P['h' + s], manos[i], L['brazo'], L['ante'], flexb[i])
        if rodillas: J['muslo' + s], J['tibia' + s] = ang(P['c' + s], rodillas[i]), ang(rodillas[i], pies[i])
        else: J['muslo' + s], J['tibia' + s] = ik(P['c' + s], pies[i], L['muslo'], L['tibia'], flexp[i])
    return J

def espejo(J):
    f = lambda a: 180 - a
    o = dict(cadera=(S - J['cadera'][0], J['cadera'][1]), tronco=f(J['tronco']), cab=f(J['cab']), w=J.get('w', 1.0), lado=-J.get('lado', 1), esc=J.get('esc', 1.0))
    for a, b in [('I', 'D'), ('D', 'I')]:
        for k in ['brazo', 'ante', 'muslo', 'tibia']: o[k + a] = f(J[k + b])
    return o

# ---------- Posturas (x centro 240; suelo ~392) ----------
SY = 352  # cadera sentada
def piernas_cruzadas(): return [(250, 390), (230, 384)]
ROD = [(150, 380), (330, 380)]
SENT = dict(cadera=(240, SY), tronco=-90, cab=-90)
POS = {}
POS['sentado'] = pose((240, SY), -90, -90, [(230, 352), (250, 352)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['sentado-rodillas'] = pose((240, SY), -90, -90, [(160, 366), (320, 366)], piernas_cruzadas(), flexb=(-1, 1), rodillas=ROD)
POS['sentado-pecho'] = pose((240, SY), -90, -90, [(234, 296), (248, 300)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['sentado-rezo'] = pose((240, SY), -90, -90, [(238, 286), (242, 286)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['sentado-vientre'] = pose((240, SY), -90, -90, [(232, 326), (250, 322)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['sentado-arriba'] = pose((240, SY), -90, -90, [(224, 128), (256, 128)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['sentado-cuello-izq'] = pose((240, SY), -91, -118, [(160, 366), (320, 366)], piernas_cruzadas(), flexb=(-1, 1), rodillas=ROD)
POS['sentado-cuello-der'] = pose((240, SY), -89, -62, [(160, 366), (320, 366)], piernas_cruzadas(), flexb=(-1, 1), rodillas=ROD)
POS['montana'] = pose((240, 222), -90, -90, [(200, 302), (280, 302)], [(224, 386), (256, 386)], flexb=(-1, 1), flexp=(1, -1))
TY = 360
POS['tumbado'] = pose((256, TY), 180, 180, [(268, TY + 40), (268, TY - 40)], [(420, TY + 16), (420, TY - 16)], flexb=(-1, 1), flexp=(1, -1))
POS['tumbado-vientre'] = pose((256, TY), 180, 180, [(236, TY + 6), (240, TY - 8)], [(420, TY + 16), (420, TY - 16)], flexb=(1, -1), flexp=(1, -1))
MEDITA = list(POS)
# Intermedias (no son clips): reclinado con manos en el suelo, y tumbado con rodillas dobladas.
POS['_recl'] = pose((240, SY), -148, -140, [(186, 388), (212, 392)], piernas_cruzadas(), flexb=(1, -1), rodillas=ROD)
POS['_rodillas'] = pose((256, TY), 180, 180, [(268, TY + 40), (268, TY - 40)], [(372, TY + 18), (372, TY - 18)], flexb=(-1, 1), flexp=(-1, 1))
def tipo(n):
    n = n.rstrip('~')
    return 'pie' if n == 'montana' else 'tumb' if n.startswith('tumbado') else 'sent'
def camino(a, b):
    m = '~' if a.endswith('~') else ''
    ta, tb = tipo(a), tipo(b)
    via = []
    if {ta, tb} == {'pie', 'tumb'}: via = ['sentado', '_recl', '_rodillas']
    elif {ta, tb} == {'sent', 'tumb'}: via = ['_recl', '_rodillas']
    if ta == 'tumb': via = via[::-1]
    return [a] + [v + m for v in via] + [b]

# ---------- Dibujo ----------
def Pk(p): return (p[0] * K, p[1] * K)
def capsula(d, pts, w, fill, out=OUT, luz=None):
    pts = [Pk(p) for p in pts]; w *= K; o = w + 3 * K
    for a, b in zip(pts, pts[1:]): d.line([a, b], fill=out, width=int(o))
    for p in pts: d.ellipse([p[0] - o / 2, p[1] - o / 2, p[0] + o / 2, p[1] + o / 2], fill=out)
    for a, b in zip(pts, pts[1:]): d.line([a, b], fill=fill, width=int(w))
    for p in pts: d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=fill)
    if luz:
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dy) or 1; ox, oy = -dy / n * w * .22, dx / n * w * .22
            d.line([(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy)], fill=luz, width=max(1, int(w * .22)))

def cabeza_sprite(cfg):
    R = 17 * K; Z = 70 * K
    im = Image.new('RGBA', (Z, Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = Z / 2
    pelo = cfg['pelo']
    if cfg.get('trenza'):   # trenza por detrás, cae hacia un lado
        for i, (x, y) in enumerate([(-12, 6), (-17, 20), (-19, 33), (-18, 45)]):
            r = (6.5 - i * .6) * K; d.ellipse([c + x * K - r, c + y * K - r, c + x * K + r, c + y * K + r], fill=pelo, outline=OUT, width=K)
    d.ellipse([c - R - 1.5 * K, c - R - 1.5 * K, c + R + 1.5 * K, c + R + 1.5 * K], fill=OUT)
    d.ellipse([c - R, c - R, c + R, c + R], fill=cfg['piel'])
    if cfg.get('rizo'):
        d.chord([c - R - 3 * K, c - R - 5 * K, c + R + 3 * K, c + R * .9], 180, 360, fill=pelo)
    elif cfg.get('trenza'):
        d.chord([c - R - 1.5 * K, c - R - 2.5 * K, c + R + 1.5 * K, c + R * .7], 175, 365, fill=pelo)
        d.polygon([(c - 2 * K, c - R), (c - R, c - 2 * K), (c - R * .2, c - R * .55)], fill=pelo)
    else:
        d.chord([c - R - 1.5 * K, c - R - 3 * K, c + R + 1.5 * K, c + R * .45], 182, 358, fill=pelo)
    # cara tranquila: ojos cerrados, boca suave, mejillas
    oj = cfg['ojos']
    for sx in (-1, 1):
        x = c + sx * 6 * K; y = c + 2 * K
        d.arc([x - 4 * K, y - 2.5 * K, x + 4 * K, y + 2.5 * K], 20, 160, fill=oj, width=int(1.6 * K))
        ch = tuple(int(v * .9 + w * .1) for v, w in zip(cfg['piel'], (255, 120, 130)))
        d.ellipse([x + sx * 2 * K - 3 * K, y + 4 * K - 2 * K, x + sx * 2 * K + 3 * K, y + 4 * K + 2 * K], fill=ch)
    d.arc([c - 4 * K, c + 6.5 * K, c + 4 * K, c + 11 * K], 25, 155, fill=cfg['boca'], width=int(1.8 * K))
    return im

def perfil_sprite(cfg):
    R = 17 * K; Z = 70 * K
    im = Image.new('RGBA', (Z, Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = Z / 2
    pelo = cfg['pelo']
    if cfg.get('trenza'):
        for i, (x, y) in enumerate([(-16, 2), (-22, 13), (-25, 25), (-26, 37)]):
            r = (6.5 - i * .6) * K; d.ellipse([c + x * K - r, c + y * K - r, c + x * K + r, c + y * K + r], fill=pelo, outline=OUT, width=K)
    d.ellipse([c - R - 1.5 * K, c - R - 1.5 * K, c + R + 1.5 * K, c + R + 1.5 * K], fill=OUT)
    d.ellipse([c - R, c - R, c + R, c + R], fill=cfg['piel'])
    d.ellipse([c + R - 4 * K, c - 1 * K, c + R + 2.5 * K, c + 5 * K], fill=cfg['piel'], outline=OUT, width=K)   # nariz
    d.ellipse([c + R - 5 * K, c - 1.5 * K, c + R + 1 * K, c + 4 * K], fill=cfg['piel'])
    ext = 4 * K if cfg.get('rizo') else 2 * K
    d.pieslice([c - R - ext, c - R - ext, c + R + ext, c + R + ext], 150, 300, fill=pelo)
    d.chord([c - R - ext, c - R - ext, c + R + ext * .6, c + R * .2], 180, 330, fill=pelo)
    d.ellipse([c - 4 * K, c - 1 * K, c + 2 * K, c + 6 * K], fill=tuple(int(v * .85) for v in cfg['piel']))   # oreja
    oj = cfg['ojos']; x = c + 9 * K; y = c + 1 * K
    d.arc([x - 3.5 * K, y - 2.5 * K, x + 3.5 * K, y + 2.5 * K], 20, 160, fill=oj, width=int(1.6 * K))
    d.arc([c + 7 * K, c + 8 * K, c + 15 * K, c + 12 * K], 20, 120, fill=cfg['boca'], width=int(1.8 * K))
    return im
_spr = {}
def dibuja(J, cfg, resp=0.0, key='', fondo=None, encima=None):
    P = esqueleto(J, resp)
    im = Image.new('RGB', (S * K, S * K), BG); d = ImageDraw.Draw(im)
    d.ellipse([Pk((36, 376)), Pk((444, 408))], fill=MAT, outline=MATL, width=K)
    if fondo: fondo(d, P, J)
    piel = cfg['piel']
    # piernas (la de detrás primero), pelvis, tronco
    w = J.get('w', 1.0)
    for s in 'DI':
        capsula(d, [P['c' + s], P['rod' + s], P['pie' + s]], 24, SUITL2 if (s == 'D' and w < .5) else SUIT, luz=SUITL)
        a = ang(P['rod' + s], P['pie' + s]); pie = pt(P['pie' + s], a, 6)
        capsula(d, [P['pie' + s], pie], 13, piel)
    if w < .5:
        capsula(d, [P['hD'], P['codoD'], P['manoD']], 16, SUITL2)
        a = ang(P['codoD'], P['manoD']); capsula(d, [P['manoD'], pt(P['manoD'], a, 4)], 11, tuple(int(v * .85) for v in piel))
    capsula(d, [P['cI'], P['cD']], 34, SUIT)
    ci, cd = pt(P['cI'], J['tronco'] - 90, 9), pt(P['cD'], J['tronco'] + 90, 9)
    hi, hd = P['hI'], P['hD']
    td = ang(P['cadera'], P['cuello']); tlen = math.dist(P['cadera'], P['cuello'])
    cin = pt(P['cadera'], td, tlen * .45)
    wi, wd = pt(cin, J['tronco'] - 90, 17), pt(cin, J['tronco'] + 90, 17)
    poly = [Pk(p) for p in [ci, wi, hi, hd, wd, cd]]
    d.polygon(poly, fill=SUIT, outline=OUT, width=int(1.5 * K))
    capsula(d, [P['hI'], P['hD']], 22, SUIT)
    capsula(d, [pt(P['cadera'], td, min(14, tlen * .14)), pt(P['cuello'], td + 180, min(12, tlen * .12))], 30, SUIT, out=SUIT, luz=SUITL)
    capsula(d, [P['cuello'], pt(P['cuello'], J['cab'], 9 * (1 if J.get('esc', 1.0) >= 0 else -1))], 11, piel)
    # cabeza
    if cfg is not _spr.get('cfg' + key): _spr['cfg' + key] = cfg; _spr[key] = cabeza_sprite(cfg); _spr[key + 'p'] = perfil_sprite(cfg)
    w = J.get('w', 1.0); wf = min(1, max(0, (w - .3) / .5))
    pf = _spr[key + 'p'] if J.get('lado', 1) > 0 else _spr[key + 'p'].transpose(Image.FLIP_LEFT_RIGHT)
    spr = _spr[key] if wf >= 1 else pf if wf <= 0 else Image.blend(pf, _spr[key], wf)
    spr = spr.rotate(-(J['cab'] + 90) + (180 if J.get('esc', 1.0) < 0 else 0), resample=Image.BICUBIC)
    cx, cy = Pk(P['cabeza'])
    im.paste(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)), spr)
    # brazos delante (de perfil, el brazo lejano va detrás del cuerpo)
    for s in ('I' if w < .5 else 'ID'):
        capsula(d, [P['h' + s], P['codo' + s], P['mano' + s]], 16, SUIT, luz=SUITL)
        a = ang(P['codo' + s], P['mano' + s]); m = pt(P['mano' + s], a, 4)
        capsula(d, [P['mano' + s], m], 11, piel)
    if encima: encima(d, P, J)
    im = im.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.5))
    a = np.asarray(im, dtype=np.float32)
    return Image.fromarray(np.clip(a + RUIDO, 0, 255).astype(np.uint8))

_r = np.random.default_rng(7).normal(0, 1, (S, S)).astype(np.float32)
RUIDO = (np.asarray(Image.fromarray(np.clip(_r * 20 + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)), np.float32) - 128)[..., None] * .14

# ---------- Movimiento ----------
def sm(x): x = min(1, max(0, x)); return x * x * x * (x * (6 * x - 15) + 10)   # smootherstep
RET = dict(cadera=0, tronco=0, cab=.10, brazoI=.06, brazoD=.06, anteI=.14, anteD=.14, musloI=.03, musloD=.03, tibiaI=.08, tibiaD=.08)
DMAX = max(RET.values())
def lerp_ang(a, b, t):
    dlt = (b - a + 180) % 360 - 180
    return a + dlt * t
def mezcla(A, B, t, arco=0):
    o = {}
    for k, d in RET.items():
        s = sm(t * (1 + DMAX) - d)
        if k == 'cadera':
            x = A[k][0] + (B[k][0] - A[k][0]) * s; y = A[k][1] + (B[k][1] - A[k][1]) * s - arco * math.sin(math.pi * s)
            o[k] = (x, y)
        else: o[k] = lerp_ang(A[k], B[k], s)
    s = sm(t)
    o['w'] = A.get('w', 1.0) + (B.get('w', 1.0) - A.get('w', 1.0)) * s
    o['esc'] = A.get('esc', 1.0) + (B.get('esc', 1.0) - A.get('esc', 1.0)) * s
    o['lado'] = A.get('lado', 1) if s < .5 else B.get('lado', 1)
    return o

def nombre(p): return p
def clip_quieta(n, cfg, key, ruta, N=72):
    J = POSE(n); frames = []
    for i in range(N):
        frames.append(dibuja(J, cfg, math.sin(2 * math.pi * i / N), key))
    escribe(frames, ruta)
def suelo(J):
    P = esqueleto(J)
    ys = [P[k][1] for k in ['pieI', 'pieD', 'rodI', 'rodD', 'cadera', 'cI', 'cD']] + [P['cabeza'][1] + 17, P['hI'][1] + 10, P['hD'][1] + 10]
    return max(ys)
def apoya(J, y):
    dy = y - suelo(J); J = dict(J); J['cadera'] = (J['cadera'][0], J['cadera'][1] + dy); return J
def clip_paso(a, b, cfg, key, ruta, N=48):
    ks = camino(a, b); seg = len(ks) - 1; N = 48 if seg == 1 else 40 * seg; frames = []
    H = 5; M = N - 2 * H
    for i in range(N):
        u = min(1, max(0, (i - H) / M)) * seg; j = min(seg - 1, int(u)); t = u - j
        A, B = POSE(ks[j]), POSE(ks[j + 1])
        J = mezcla(A, B, t)
        J = apoya(J, suelo(A) + (suelo(B) - suelo(A)) * sm(t))
        frames.append(dibuja(J, cfg, 0, key))
    escribe(frames, ruta)
def _viejo(a, b, cfg, key, ruta, N=48):
    A, B = POSE(a), POSE(b); frames = []
    # arco: al levantarse/sentarse/tumbarse la cadera sube un poco en el camino
    arco = 0
    H = 5
    for i in range(N):
        t = min(1, max(0, (i - H) / (N - 2 * H)))
        r = math.sin(2 * math.pi * i / N) * (1 - math.sin(math.pi * t)) * 0   # sin respiración durante el gesto
        J = mezcla(A, B, t, arco)
        s_ = sm(t)
        y = suelo(A) + (suelo(B) - suelo(A)) * s_
        if not (A['cadera'][1] < 300 or B['cadera'][1] < 300) or 0 < s_ < 1:
            J = apoya(J, y) if abs(A['tronco'] - B['tronco']) > 45 or A['cadera'][1] < 300 or B['cadera'][1] < 300 else J
        frames.append(dibuja(J, cfg, r, key))
    escribe(frames, ruta)
def POSE(n): return espejo(POS[n[:-1]]) if n.endswith('~') else POS[n]
def escribe(frames, ruta):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{S}x{S}', '-r', '24', '-i', '-',
                          '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', ruta + '.tmp.mp4'], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait(); os.replace(ruta + '.tmp.mp4', ruta)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    cols = 6; c = Image.new('RGB', (cols * 200, 2 * 200 * 2), 'white')
    for r, p in enumerate(['', 'kofi']):
        for i, n in enumerate(MEDITA):
            im = dibuja(POS[n], PERS[p], 0, p).resize((200, 200))
            c.paste(im, ((i % cols) * 200, (r * 2 + i // cols) * 200))
    c.save(out + '/poses.png')
