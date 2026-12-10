# Gimnasio con el mismo esqueleto que yoga y meditación: inicio → final → inicio (una repetición de 2 s, en bucle).
import json, math, sys, os
sys.path.insert(0, '/home/user/dibujo')
import medita as M, yoga as Y
PAT = json.load(open('/home/user/dibujo/patrones.json'))
HIERRO = (120, 116, 138); DISCO = (78, 74, 96); BANCO = (196, 182, 210); BANCOL = (150, 134, 168)
def J_de(o, colgado=False):
    J = Y.desde_app(o)
    if colgado:   # sin apoyar en el suelo: cuelga de la barra
        J = dict(J); J['cadera'] = Y.mp(o['cadera'])
    return J
def mancuerna(d, p, a):
    K = M.K; x, y = p[0] * K, p[1] * K; c, s = math.cos(math.radians(a + 90)), math.sin(math.radians(a + 90)); L = 11 * K
    d.line([(x - c * L, y - s * L), (x + c * L, y + s * L)], fill=HIERRO, width=4 * K)
    for sg in (-1, 1):
        cx, cy = x + sg * c * L, y + sg * s * L; r = 6 * K
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DISCO, outline=M.OUT, width=K)
def barra(d, P, J):
    K = M.K; a, b = P['manoI'], P['manoD']; w = J.get('w', 1)
    if w > .5:   # de frente: barra horizontal con discos
        y = (a[1] + b[1]) / 2 * K; x0, x1 = 150 * K, 330 * K; cx = (a[0] + b[0]) / 2 * K; x0, x1 = cx - 95 * K, cx + 95 * K
        d.line([(x0, y), (x1, y)], fill=HIERRO, width=5 * K)
        for x in (x0, x1): d.rounded_rectangle([x - 6 * K, y - 24 * K, x + 6 * K, y + 24 * K], 4 * K, fill=DISCO, outline=M.OUT, width=K)
    else:        # de perfil: se ve el disco
        x, y = (a[0] + b[0]) / 2 * K, (a[1] + b[1]) / 2 * K; r = 24 * K
        d.ellipse([x - r, y - r, x + r, y + r], fill=DISCO, outline=M.OUT, width=K)
        d.ellipse([x - 5 * K, y - 5 * K, x + 5 * K, y + 5 * K], fill=HIERRO)
BANCO_SI = {'curl-concentrado', 'curl-predicador', 'ext-cuad', 'fondos-banco', 'press-frances', 'remo-sentado', 'prensa', 'press-hombro', 'press-inclinado', 'curl-fem', 'pec-deck', 'jalon', 'arnold', 'ext-cabeza', 'press-mancuernas', 'press-banca', 'aperturas', 'pullover'}
def fondo_de(o, peso, n=''):
    def f(d, P, J):
        K = M.K
        hip = P['cadera']; t = J['tronco'] % 360
        tumbado_o_sentado = hip[1] < 350 and (abs(math.sin(math.radians(t))) < .55 or P['rodI'][1] > hip[1] - 4 and abs(P['rodI'][1] - hip[1]) < 40 and hip[1] > 260)
        if peso == 'barra-alta':
            y = min(P['manoI'][1], P['manoD'][1]) * K
            d.line([(90 * K, y), (390 * K, y)], fill=HIERRO, width=5 * K)
        elif n in BANCO_SI and hip[1] < 362:
            y = hip[1] + 18
            d.rounded_rectangle([Y.mp((40, 0))[0] * 0 + (hip[0] - 70) * K, y * K, (hip[0] + 70) * K, (y + 12) * K], 4 * K, fill=BANCO, outline=BANCOL, width=K)
            for x in (hip[0] - 55, hip[0] + 55): d.rectangle([(x - 4) * K, (y + 12) * K, (x + 4) * K, 392 * K], fill=BANCOL)
    return f
def encima_de(peso):
    def f(d, P, J):
        if peso in ('mancuernas', 'pecho'):
            for s in 'ID':
                a = M.ang(P['codo' + s], P['mano' + s]); mancuerna(d, M.pt(P['mano' + s], a, 4), a)
                if J.get('w', 1) < .5: break
        elif peso == 'barra': barra(d, P, J)
    return f
def clip_gym(n, cfg, key, ruta, N=48):
    o = PAT[n]; peso = o['peso']; A0, B0 = o['posturas']
    col = peso == 'barra-alta' and Y.mp(A0['cadera'])[1] < 300 and A0['piernas'][0][1][1] < 183
    A, B = J_de(A0, col), J_de(B0, col)
    fr = []; fo, en = fondo_de(o, peso, n), encima_de(peso)
    for i in range(N):
        u = i / N; t = (1 - math.cos(2 * math.pi * u)) / 2       # ida y vuelta suave
        J = M.mezcla(A, B, t)
        if not col: J = M.apoya(J, M.suelo(A) + (M.suelo(B) - M.suelo(A)) * M.sm(t))
        fr.append(M.dibuja(J, cfg, 0, key, fo, en))
    M.escribe(fr, ruta)
if __name__ == '__main__':
    from PIL import Image
    ns = sorted(PAT); cols = 10; c = Image.new('RGB', (cols * 150, ((len(ns) + cols - 1) // cols) * 150), 'white')
    for i, n in enumerate(ns):
        o = PAT[n]; peso = o['peso']; col = peso == 'barra-alta' and Y.mp(o['posturas'][0]['cadera'])[1] < 300 and o['posturas'][0]['piernas'][0][1][1] < 183
        J = J_de(o['posturas'][1], col)
        c.paste(M.dibuja(J, M.PERS['hugo'], 0, 'hugo', fondo_de(o, peso, n), encima_de(peso)).resize((150, 150)), ((i % cols) * 150, (i // cols) * 150))
    c.save('/home/user/dibujo/med/gym.png'); print(len(ns))
