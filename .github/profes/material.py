# El material del gimnasio, hecho en 3D aparte y pegado a las manos en cada fotograma: nunca flota, no se duplica ni cambia de forma.
# Orden: lo de detrás (torres, barras fijas) queda tapado por la persona; lo de las manos queda delante, con los dedos por encima del mango.
import cv2, json, math, os, numpy as np
import gym
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'equipo'); M = json.load(open(f'{D}/equipo.json')); _c = {}; L = 1024; E = L / 480
HUESOS = ((5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16))
def silueta(k, mas=0, solo=None):
    """Dónde puede pintar (128×128, la rejilla del pintor): el cuerpo con holgura, más manos, pies y pelo. solo: únicamente esos huesos."""
    z = np.zeros((128, 128), np.uint8); e = 128 / 480; P = [tuple(int(round(v * e)) for v in q[:2]) for q in k]; g = int((56 + mas) * e)
    for a, b in HUESOS if solo is None else solo: cv2.line(z, P[a], P[b], 1, g); cv2.circle(z, P[b], int((36 + mas / 2) * e) if b in (9, 10, 15, 16) else g // 2, 1, -1)
    if solo is None:
        cv2.line(z, P[5], P[6], 1, g + 4); cv2.fillConvexPoly(z, cv2.convexHull(np.array([P[i] for i in (5, 6, 12, 11)])), 1)
        for a, b in ((5, 11), (6, 12), (11, 12)): cv2.line(z, P[a], P[b], 1, g + 6)
        c = np.mean([P[i] for i in range(5) if len(k[i]) < 3 or k[i][2] > 0], 0); cv2.circle(z, tuple(c.astype(int)), int((56 + mas / 2) * e), 1, -1); cv2.line(z, tuple(c.astype(int)), tuple(((np.array(P[5]) + P[6]) / 2).astype(int)), 1, g)
    return z
def maniqui(k,ej,f=None,ver='tbp',lado=None):
    """Silueta con el grosor de una persona de verdad. ver: tronco, brazos, piernas; lado: 0 el suyo izquierdo, 1 el derecho."""
    e=ppm(ej);f=bool(gym.postura(ej)[0].get('frente')) if f is None else f;k=np.array(k,float);P=k[:,:2]*E;a=np.zeros((1024,1024),np.float32);I=lambda p:tuple(int(round(v)) for v in p)
    def tramo(p,q,g0,g1):
        for t in np.linspace(0,1,40): cv2.circle(a,I(p*(1-t)+q*t),max(1,int((g0*(1-t)+g1*t)*e/2)),1,-1,cv2.LINE_AA)
    c=P[:5][k[:5,2]>0].mean(0);ho=(P[5]+P[6])/2;ca=(P[11]+P[12])/2
    if f and 't' in ver: cv2.fillConvexPoly(a,np.array([I(P[i]) for i in(5,6,12,11)]),1,cv2.LINE_AA);tramo(P[5],P[6],.12,.12);tramo(P[11],P[12],.16,.16)
    if 't' in ver: tramo(ho,ca,.2,.2);tramo(c,ho,.11,.12);cv2.circle(a,I(c),int(.115*e),1,-1,cv2.LINE_AA)
    n=gym.EJ[ej][0];casa=gym.material(ej)=='toalla'
    for A,B,C in((5,7,9),(6,8,10)):
        if 'b' not in ver or lado is not None and lado!=(A+1)%2: continue
        tramo(P[A],P[B],.1,.08);tramo(P[B],P[C],.08,.06);u=P[C]-P[B];u/=max(1,np.hypot(*u))
        if n in('crunch','bicicleta','crunch-declinado','hiperextension') and np.hypot(*(c-P[C]))<.24*e: tramo(P[C],P[C]*.6+c*.4,.06,.05); continue      # la mano toca la cabeza
        plana=n in gym.APOYA-{'flexion-pared','remo-invertido','remo-puerta','fondos-banco','fondos-pies-altos','pistol'} or n=='rueda' and casa
        w=np.array([.0,-.13]) if n=='flexion-pared' else np.array([.13,.014]) if plana and P[C][1]>piso(ej)-.3*e or n in('flexiones-inclinadas','pistol') and C!=10 or n=='flexiones-inclinadas' else u*.12
        tramo(P[C],P[C]+w*e,.065,.045)
    mira=P[0]-P[3] if k[3,2]>0 else np.array([1.,0]);tr=ho-ca
    for A,B,C in((11,13,15),(12,14,16)):
        if 'p' not in ver or lado is not None and lado!=(A+1)%2: continue
        tramo(P[A],P[B],.17,.12);tramo(P[B],P[C],.12,.075);u=P[C]-P[B];u/=max(1,np.hypot(*u));v=np.array([-u[1],u[0]])
        # la punta del pie va hacia donde mira la rodilla: el lado contrario al que se dobla; con la pierna recta, hacia donde se pliega la cadera
        rod=P[B]-(P[A]+P[C])/2;mu=(P[B]-P[A])/max(1,np.hypot(*(P[B]-P[A])));ref=rod if np.hypot(*rod)>.045*e else tr if abs(mu@tr)/np.hypot(*tr)<.93 else mira
        v=v if v@ref>0 else -v
        if n in PRONO and abs(u[0])>.6 and P[B][1]>-1: v=v if v[1]>0 else -v                       # boca abajo, la punta mira al suelo
        t=gym.pie(P,C,n,piso(ej),e*.0104,16.) if not f else 'frente' if P[C][1]>piso(ej)-.2*e else None;s_=1. if v[0]>0 else -1.;x,y=P[C];F=y+gym.PIE.get(t,7.5)*.0104*e;D=lambda *q:[tramo(np.array(q[i][:2])*[1,1],np.array(q[i+1][:2]),q[i][2],q[i+1][2]) for i in range(len(q)-1)]
        if n in('flexiones-declinadas','pica-alta'): t='puntas';F=y+.135*e
        if t=='frente': b=1. if C==15 else -1.;D((x,y,.08),(x+b*.02*e,F-.05*e,.1),(x+b*.03*e,F-.045*e,.09))
        elif t=='plano': D((x,y,.075),(x-s_*.015*e,F-.045*e,.085),(x-s_*.035*e,F-.04*e,.08));D((x-s_*.035*e,F-.04*e,.08),(x+s_*.15*e,F-.03*e,.055))
        elif t=='empeine': d=1. if u[0]>0 else -1.;D((x,y,.08),(x+d*.17*e,F-.027*e,.05))
        elif t=='puntas': d=1. if u[0]>0 else -1.;D((x+d*.03*e,y,.08),(x+d*.03*e,F-.035*e,.07),(x-d*.03*e,F-.027*e,.05))
        elif t=='puntillas': F=piso(ej)-(.04*e if C==15 and 15 in gym.fondo(ej) else 0);D((x,y,.08),(x+.1*e,F-.036*e,.07),(x+.185*e,F-.027*e,.052))
        elif f: tramo(P[C],P[C]+u*.05*e,.08,.08)
        elif n in('prensa','prensa-una'): q=P[C]-ca;q=q/np.hypot(*q);w=np.array([-q[1],q[0]]);w=w if w[1]<0 else -w;D((x,y,.075),(*(P[C]+q*.05*e-w*.04*e),.08));D((*(P[C]+q*.05*e-w*.04*e),.08),(*(P[C]+q*.065*e+w*.15*e),.055))      # la planta, entera contra la plataforma
        elif n in('superman','superman-alterno'): tramo(P[C],P[C]+u*.13*e+np.array([0,.03*e]),.075,.05)
        elif n=='bulgara' and P[C][1]<P[B][1]: tramo(P[C],P[C]+np.array([-.17,.02])*e,.075,.05)          # empeine apoyado
        else: tramo(P[C]+u*.035*e,P[C]+u*.045*e+v*.15*e,.08,.05)
    return a
def sombra(k, ej, a=None):
    """Cuánto oscurece la persona el suelo (1024×1024×1, multiplica): marcada donde apoya, suave alrededor. Sin ella parece que flota."""
    e = ppm(ej); F = piso(ej); a = maniqui(k, ej) if a is None else a; h = a > .5; hay = h.any(0); bajo = L - 1 - np.argmax(h[::-1], 0); g = np.clip((F - bajo) / e, 0, 9); y = np.arange(L, dtype=np.float32)[:, None]
    fila = lambda v, b: cv2.GaussianBlur(v.astype(np.float32)[None], (0, 0), b * e)[0][None]
    c = fila(np.where(hay, np.exp(-g / .035), 0), .018) * np.exp(-((y - F + .004 * e) / (.028 * e)) ** 2); m = fila(np.where(hay, np.exp(-g / .8), 0), .07) * np.exp(-((y - F) / (.075 * e)) ** 2); return (1 - np.clip(.5 * c + .42 * m, 0, .8))[..., None]
def hueco(k, ej):
    """Dónde se puede pintar a la persona (128×128): el muñeco con el sitio justo para la ropa y el pelo. Así pies y manos solo caben donde deben."""
    e = ppm(ej); a = maniqui(k, ej); k = np.array(k, float); c = k[:5][k[:5, 2] > 0].mean(0)[:2] * E; cv2.circle(a, (int(c[0]), int(c[1] - .02 * e)), int(.17 * e), 1, -1)
    r = int(.045 * e); a = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))); return (cv2.resize(a, (128, 128), interpolation=cv2.INTER_AREA) > .4).astype(np.uint8)
def sprite(n):
    if n not in _c: s = cv2.imread(f'{D}/{n}.webp', -1).astype(np.float32); s[..., :3] = s[..., 2::-1]; s[..., 3] /= 255; s[..., :3] *= s[..., 3:]; _c[n] = s
    return _c[n], M[n]
def ppm(ej):
    """Cuántos píxeles (de 1024) mide un metro en este ejercicio."""
    A, B = (gym.puntos(o, True) for o in gym.postura(ej)); T = [q for k in (A, B) for q in k if q[2]]; x = [q[0] for q in T]; y = [q[1] for q in T]
    return min(2.25, 340 / max(1, max(y) - min(y)), (340 if ej.startswith(('superman', 'hollow')) else 372) / max(1, max(x) - min(x))) * 100 / 1.04 * E
def piso(ej): return (.86 * 480) * E + (.0457 + .1 * (gym.EJ[ej][0] in gym.CUELGA)) * ppm(ej)                                       # el suelo queda bajo la planta del pie, no en el tobillo
class Lienzo:
    """Capa transparente donde se va colocando el material de un fotograma."""
    def __init__(s): s.c = np.zeros((L, L, 4), np.float32)
    def pon(s, n, p, e, ang=0., espejo=False, sx=1., sy=1.):
        im, m = sprite(n); f = e / m['ppm']; c, q = math.cos(math.radians(ang)) * f, math.sin(math.radians(ang)) * f; g = (-1 if espejo else 1) * sx
        A = np.array([[c * g, -q * sy, p[0] - c * g * m['ax'] + q * sy * m['ay']], [q * g, c * sy, p[1] - q * g * m['ax'] - c * sy * m['ay']]], np.float32)
        if f < .7: b = max(.01, .45 / f - .3); im = cv2.GaussianBlur(im, (0, 0), b)
        w = cv2.warpAffine(im, A, (L, L), flags=cv2.INTER_LINEAR); s.c = w + s.c * (1 - w[..., 3:])
    def lejos(s, n, p, e, corte, **o):
        """La parte de una pieza que queda al otro lado del cuerpo (a la derecha del corte, en metros)."""
        s.pon(n, p, e, **o); x = np.arange(L)[None, :, None]; s.c = s.c * (x > p[0] + corte * e)
    def linea(s, a, b, g, color, cuelga=0.):
        t = np.linspace(0, 1, 40)[:, None]; P = np.array(a) * (1 - t) + np.array(b) * t; P[:, 1] += (4 * t * (1 - t))[:, 0] * cuelga; z = np.zeros((L, L), np.uint8); P = (P * 16).astype(np.int32)
        cv2.polylines(z, [P], False, 255, max(1, int(round(g))), cv2.LINE_AA, 4); al = z.astype(np.float32)[..., None] / 255; z2 = np.zeros((L, L), np.uint8); cv2.polylines(z2, [P - [int(g * 4), int(g * 4)]], False, 255, max(1, int(g * .3)), cv2.LINE_AA, 4)
        col = np.array(color, np.float32) * (1 + .5 * z2[..., None].astype(np.float32) / 255); w = np.concatenate([np.clip(col, 0, 255) * al, al], 2); s.c = w + s.c * (1 - al)
PRONO = {'plancha-pierna', 'superman', 'superman-alterno', 'patada-gluteo', 'bird-dog', 'curl-fem', 'suspension', 'escalador-suspension'}
BASE = {'jalon-uno': 'jalon', 'rot-una': 'rot-externa', 'ext-una': 'ext-cabeza', 'ext-polea-una': 'ext-polea', 'arana': 'y-inclinado', 'prensa-una': 'prensa', 'colgado-recto': 'colgado', 'press-declinado': 'crunch-declinado', 'fondos-asistidos': 'fondos'}; UNA = {'jalon-uno', 'rot-una', 'ext-una', 'ext-polea-una', 'lateral-inclinado', 'curl-concentrado', 'remo', 'arrastre'}      # misma máquina que… · a una sola mano
def _una(k, ej):
    if gym.EJ[ej][0] == 'prensa-una': k[[13, 15]] = k[[14, 16]]                                              # la plataforma sigue a la pierna que empuja
    return k
def coloca(ej, k, solo_fijo=False):
    """(capa de detrás, capa de las manos, puntos donde los dedos tapan el mango) para unas articulaciones en 480."""
    k = _una(np.array(k, float)[:, :2] * E, ej); e = ppm(ej); n = gym.EJ[ej][0]; f = bool(gym.G[n][0].get('frente')); una = n in UNA; n = BASE.get(n, n); mat = gym.material(ej); tr, de = Lienzo(), Lienzo(); H, F = [], []
    for c, m in ((7, 9), (8, 10)): u = k[m] - k[c]; u = u / max(1, np.hypot(*u)); F.append(u); H.append(k[m] + u * .085 * e)
    def barra(q, f_): at.lejos('barra-perfil', q, f_, .02); z = Lienzo(); z.pon('barra-perfil', q, f_); de.c = z.c * (np.arange(L)[None, :, None] <= q[0] + .02 * f_)
    at = Lienzo(); H = np.array(H)[1:] if una else np.array(H); F = F[1:] if una else F; mid = H.mean(0); suelo = piso(ej); H[:, 1] = np.minimum(H[:, 1], suelo - .055 * e) if mat == 'mancuerna' else H[:, 1]; dedos = [tuple(h) for h in H]; ac, banda = (150, 156, 168), (214, 92, 70)
    def espalda(q, bajo, fuera, f_):
        a, b = (k[5] + k[6]) / 2, (k[11] + k[12]) / 2; u = (b - a) / np.hypot(*(b - a)); v = np.array([-u[1], u[0]]); v = v if v[0] < 0 or v[1] < -.8 else -v; de.pon(q, a + u * bajo * e + v * fuera * e, f_, math.degrees(math.atan2(-u[0], u[1])))
    def llano(p, u, alto):
        """Un disco tumbado sobre el cuerpo, visto casi de canto."""
        g = math.degrees(math.atan2(u[1], u[0])); g = (g + 90) % 180 - 90; v = np.array([math.sin(math.radians(g)), -math.cos(math.radians(g))]); [de.pon('disco', p + v * (alto + i * .012) * e, e * .95, g, sy=.24) for i in range(4)]
    if mat in ('mancuerna', 'botella', 'botella-una', 'mochilas'):
        ac_ = de; dedos = dedos if f or una else dedos[1:]
        for i, h in enumerate(H):
            if i and mat == 'botella-una': dedos = dedos[:1]; break
            de = at if not f and i == 0 and not una else ac_                                     # la del brazo de allá asoma por detrás del cuerpo
            u = F[i]; lat = abs(u[0]); ang = math.degrees(math.atan2(u[1], u[0])) - 90; ang = (ang + 90) % 180 - 90
            if mat == 'mancuerna': j = min(5, max(0, int(round((.2 + lat * 1.1) / 1.3 * 5)))) if f else 3; de.pon(f'mancuerna-{j}', h, e, ang if lat < .75 else 0, espejo=bool(i) and f)
            elif mat == 'botella': de.pon('botella', h, e, ang if lat < .75 else 0)
            elif mat == 'botella-una': de.pon('botella', h, e, 0)
            else: de.pon('mochila', h + [0, .23 * e], e * .85, espejo=bool(i))
        de = ac_
    elif mat == 'mancuerna-vertical': de.pon('mancuerna-vertical', mid + [0, .02 * e], e)
    elif mat in ('barra', 'barra-z'):
        if f: d = H[0] - H[1]; de.pon('barra-frente' if mat == 'barra' else 'barra-z', mid, e, math.degrees(math.atan2(d[1], d[0])))
        else: barra(mid, e * (1 if mat == 'barra' else .62))
    elif mat == 'landmine':                                                                          # un extremo clavado en el suelo, detrás; el disco, en el otro
        q = np.array(gym.esqueleto(ej, 0, True))[15:17, 0].min() * E - .55 * e; q = np.array([q, suelo - .05 * e]); u = (mid - q) / np.hypot(*(mid - q)); at.linea(q, mid + u * .34 * e, .035 * e, (176, 180, 190)); at.linea(q - [.07 * e, -.02 * e], q + [.05 * e, .02 * e], .07 * e, (60, 62, 72)); de.linea(mid + u * .08 * e, mid + u * .34 * e, .035 * e, (176, 180, 190)); g = math.degrees(math.atan2(u[1], u[0])); [de.pon('disco', mid + u * (.24 - i * .035) * e, e, g, sx=.3) for i in (0, 1)]; de.linea(mid - u * .06 * e, mid + u * .06 * e, .045 * e, (40, 42, 50))
    elif mat == 'barra-hombros': barra((k[5] + k[6]) / 2 + [(.09 if n == 'frontal' else -.11) * e, .0], e * .92); dedos = []
    elif mat == 'barra-cadera': barra((k[11] + k[12]) / 2 + [0, -.16 * e], e); dedos = []
    elif mat == 'mochila': de.pon('mochila', mid + ([0, .2 * e] if F[0][1] > .5 else [0, .13 * e] if n == 'goblet' else [0, -.06 * e]), e * .95) if n != 'buenos-dias' else espalda('mochila', .2, .12, e * .8)
    elif mat == 'garrafa': de.pon('garrafa', mid + [0, .15 * e], e)
    elif mat == 'balon': de.pon('balon', mid, e * .9)
    elif mat == 'rueda': de.pon('rueda', mid, e)
    elif mat == 'disco': de.pon('disco', mid if n != 'bicicleta' else (k[5] + k[6]) / 2 * .72 + (k[11] + k[12]) / 2 * .28 + [.03 * e, -.17 * e], e * (1 if n != 'bicicleta' else .85))
    elif mat == 'disco-espalda': llano((k[5] + k[6]) / 2 * .62 + (k[11] + k[12]) / 2 * .38, (k[5] + k[6]) / 2 - (k[11] + k[12]) / 2, .118); dedos = []
    elif mat == 'disco-cintura': de.pon('disco', (k[11] + k[12]) / 2 + [0, .3 * e], e * .85); de.linea((k[11] + k[12]) / 2, (k[11] + k[12]) / 2 + [0, .16 * e], 4, ac); dedos = []
    elif mat == 'disco-regazo': a, b = (k[11] + k[12]) / 2, (k[13] + k[14]) / 2; llano(a * .35 + b * .65, b - a, .1); dedos = []
    elif mat == 'toalla' and n == 'rueda': de.linea([mid[0] - .22 * e, suelo - .02 * e], [mid[0] + .07 * e, suelo - .02 * e], .045 * e, (232, 214, 190)); dedos = []
    elif mat == 'toalla': de.linea(H[0], H[1] if n == 'curl' else [H[0][0] + .39 * e, suelo - .97 * e], .05 * e, (232, 214, 190), .06 * e if n == 'curl' else .015 * e)
    elif mat == 'banda':
        g = .022 * e; pies = (k[15] + k[16]) / 2 + [0, .06 * e]
        if n in ('cruce-poleas', 'rot-externa'): de.linea(H[0], H[1], g, banda)
        elif n in ('face-pull', 'ext-polea'): q = [PU(ej), suelo - (1.55 if n == 'face-pull' else 1.98) * e]; de.linea(mid, q, g, banda)
        elif n == 'jalon': [de.linea(h, [L / 2, -20], g, banda) for h in H]
        elif n == 'dominada': [at.linea([L / 2 + s * .05 * e, min(H[:, 1])], pies, g, banda) for s in (-1, 1)]; de.linea(pies + [-.09 * e, -.02 * e], pies + [.09 * e, -.02 * e], g * 1.4, banda, .05 * e); dedos = []
        elif n == 'remo-sentado': de.linea(mid, pies + [0, -.1 * e], g, banda)
        else: [de.linea(h, k[15 + i] + [0, .05 * e], g, banda) for i, h in enumerate(H[:2 if f else 1])]
    elif mat == 'jalon':
        tr.pon('jalon-frente', [(k[11] + k[12])[0] / 2, suelo], e); un = 'un-brazo' in ej
        if un: [(de.linea(h, [L / 2 + (h[0] - L / 2) * .3, -20], 5, ac), de.pon('asa', h, e)) for h in H]
        else: de.linea([mid[0], mid[1] - .02 * e], [mid[0], -20], 5, ac); de.pon('barra-jalon', mid, e * (1 if 'cerrado' not in ej else .5), math.degrees(math.atan2(*(H[0] - H[1])[::-1])))
    elif mat == 'polea':
        if n in ('cruce-poleas', 'cruce-bajo', 'cruce-alto', 'rot-externa'):
            y = suelo - e * dict(zip(('cruce-poleas', 'cruce-bajo', 'cruce-alto', 'rot-externa'), (1.5, .3, 2.02, 1.05)))[n]
            if una: tr.pon('torre-perfil', [L * .9, suelo], e); de.linea(mid, [L * .9, y], 5, ac); de.pon('asa', mid, e, 90)      # la polea tira desde el lado contrario
            for i, h in enumerate(H if not una else ()): x = L * .9 if i == 0 else L * .1; tr.pon('torre-perfil', [x, suelo], e, espejo=bool(i)); de.linea(h, [x, y], 5, ac); de.pon('asa', h, e, math.degrees(math.atan2(y - h[1], x - h[0])) + 90)
        elif f:
            if n in ('giro-polea', 'woodchopper'): x = L * .9; tr.pon('torre-perfil', [x, suelo], e); de.linea(mid, [x, suelo - e * (1.1 if n == 'giro-polea' else 2.02)], 5, ac); de.pon('asa', mid, e)
            else: tr.pon('torre-perfil', [L / 2, suelo - .1 * e], e); p = [mid[0], mid[1] - .28 * e]; de.linea(p, [L / 2, min(suelo - 2.02 * e, p[1] - 10)], 5, ac); [de.linea(p, h + (h - p) * .1, .026 * e, (214, 198, 164)) for h in H]
        else:
            alto = dict([('remo-sentado', .45), ('pullover-polea', 2.02), ('face-pull', 1.6), ('ext-polea', 2.02), ('patada-polea', .15), ('patada-triceps', .35), ('press-frances-banco', .25), ('aperturas-banco', .25)]).get(n, 1.); x = L * (.93 if n not in ('press-frances-banco', 'aperturas-banco') else .07); 
            if n == 'pallof': x = PU(ej); tr.pon('torre-perfil', [x, suelo - .16 * e], e * .84); de.linea(mid, [x, suelo - 1.13 * e], 5, ac); de.pon('asa', mid, e); return tr.c, de.c, at.c, dedos, e      # la polea tira de lado: está al fondo
            if n in ('ext-polea', 'patada-polea'): x = PU(ej)
            tr.pon('torre-perfil', [x, suelo], e, espejo=x < 500)
            if n in ('ext-polea', 'face-pull'): u = np.array([x, suelo - alto * e]) - mid; u = u / np.hypot(*u); de.linea(mid + u * .2 * e, [x, suelo - alto * e], 5, ac); de.linea(mid - u * .05 * e, mid + u * .2 * e, .03 * e, (214, 198, 164)); return tr.c, de.c, at.c, dedos, e
            if n == 'patada-polea': de.linea((k[15] if k[15][0] < k[16][0] else k[16]), [x, suelo - alto * e], 5, ac); dedos = []
            else: de.linea(mid, [x, suelo - alto * e], 5, ac); de.pon('asa', mid, e, math.degrees(math.atan2(suelo - alto * e - mid[1], x - mid[0])) + 90)
    ti = (k[15] + k[16]) / 2; ro = (k[13] + k[14]) / 2; ca = (k[11] + k[12]) / 2
    if n == 'ext-cuad': de.linea(ro + [0, .02 * e], ti + [.09 * e, 0], .035 * e, (60, 62, 72)); de.pon('rodillo', ti + (np.array([.09, -.07]) if ti[1] > ro[1] + .2 * e else np.array([-.06, -.1])) * e, e)
    if n == 'femoral-sentado': de.linea(ro, ti + [0, .1 * e], .035 * e, (60, 62, 72)); de.pon('rodillo', ti + [-.02 * e, .1 * e], e)
    if n == 'curl-fem': u = (ti - ro) / max(1, np.hypot(*(ti - ro))); v = np.array([-u[1], u[0]]); eje = np.mean(np.array(gym.esqueleto(ej, 0, True))[13:15, :2], 0) * E + [-.02 * e, .13 * e]; v = v if v @ (ca - ro + [0, -1]) * (1 if ti[1] < ro[1] - .1 * e else -1) > 0 or ti[1] >= ro[1] - .1 * e else -v; de.linea(eje, ti + v * .1 * e, .04 * e, (60, 62, 72)); de.linea(eje, eje + [.01, 0], .11 * e, (74, 77, 88)); de.pon('rodillo', ti + v * .11 * e, e)
    if n == 'prensa': u = (ti - ca) / max(1, np.hypot(*(ti - ca))); de.pon('plataforma', ti + u * .15 * e, e, math.degrees(math.atan2(u[1], u[0])))
    gr = (60, 62, 72); maq = n in ('press-maquina', 'triceps-maquina', 'crunch-maquina') or n == 'curl-predicador' and not mat
    if maq:
        ho = (k[5] + k[6]) / 2; co = (k[7] + k[8]) / 2; g = .035 * e
        if n == 'press-maquina': q = [ca[0] - .23 * e, ho[1] - .42 * e]; at.linea([q[0], ho[1]], q, .05 * e, gr); at.linea(q, [mid[0], q[1]], g, gr); at.linea([mid[0], q[1]], mid + [0, .1 * e], g, gr)
        elif n == 'triceps-maquina': q = [ca[0] - .23 * e, ca[1] - .02 * e]; at.linea(q, mid + [.02 * e, .03 * e], g, gr)
        elif n == 'crunch-maquina': q = [ca[0] - .23 * e, ho[1] - .1 * e]; at.linea(q, [mid[0], mid[1] - .1 * e], g, gr); at.linea([mid[0], mid[1] - .1 * e], mid + [0, .08 * e], g, gr)
        else: at.linea(co + [.06 * e, .1 * e], mid, g, gr); at.linea(co + [.06 * e, .1 * e], co + [.07 * e, .1 * e], .11 * e, (74, 77, 88))
        for h in H: de.linea(h - F[0][::-1] * [-.06 * e, .06 * e], h + F[0][::-1] * [-.06 * e, .06 * e], .036 * e, (40, 42, 50))
    if n == 'hack': ho = (k[5] + k[6]) / 2; u = (ho - ca) / np.hypot(*(ho - ca)); v = np.array([u[1], -u[0]]); v = v if v[0] < 0 else -v; at.pon('cojin', (ho + ca) / 2 + v * .16 * e + u * .06 * e, e, math.degrees(math.atan2(u[1], u[0])) + 180, sx=1.05); [de.pon('rodillo', q - u * -.05 * e + v * .0, e * .8) for q in (ho + u * .07 * e,)]
    if ej == 'elevacion-de-talones-en-maquina': ho = (k[5] + k[6]) / 2; at.linea([gym.esqueleto(ej, 0, True)[11][0] * E - .5 * e, ho[1] + .05 * e], ho + [0, -.05 * e], .045 * e, gr); de.pon('rodillo', ho + [0, -.07 * e], e)
    if n in ('suspension', 'escalador-suspension'):
        for q in (k[15], k[16]): de.linea(q + [-.02 * e, -.02 * e], [(gym.esqueleto(ej, 0, True)[15][0]) * E, suelo - 2.2 * e], .022 * e, (40, 42, 50)); de.pon('asa', q + [0, .05 * e], e * 1.1, 180)
    if ej == 'fondos-en-maquina-asistida': c = [(ro[0] + ti[0]) / 2, ro[1] + .1 * e]; at.linea(c, [c[0], suelo], .06 * e, gr); at.pon('asiento', c, e, sx=1.1)
    if n == 'abductores': [de.pon('rodillo', k[i] + [d * .1 * e, 0], e * 1.1, 90) for i, d in ((13, 1), (14, -1))]
    if n == 'pec-deck': [de.pon('rodillo', h + [0, .02 * e], e * 1.1, 90) for h in H]
    if n in ('ext-cuad', 'femoral-sentado', 'curl-fem', 'prensa', 'suspension', 'escalador-suspension'): dedos = [tuple(q) for q in (k[15], k[16])] if n != 'prensa' else []
    if n == 'fondos' and gym.EJ[ej][2] != 'casa': _paralela(de, ej, 1, e); dedos = [tuple(H[1])]                      # la barra de acá pasa por delante del cuerpo: la persona queda entre las dos
    return tr.c, de.c, at.c, dedos, e
def _paralela(s, ej, lado, e):
    """Una de las dos barras de fondos, justo bajo la mano de su lado (0: la de allá, 1: la de acá)."""
    k = gym.esqueleto(ej, 0, True)[9 + lado]; Y = piso(ej) + (-.03, .035)[lado] * e; s.pon('paralela', [k[0] * E, Y], e, sy=(Y - k[1] * E - .075 * e) / (1.12 * e))
def PU(ej):
    """Dónde está la polea o la puerta (x): delante de la persona, siempre en el mismo sitio."""
    q = max(gym.esqueleto(ej, t, True)[i][0] for t in (0, 100) for i in (9, 10)) * E; return q + dict(zip(('ext-polea', 'pallof', 'patada-polea', 'face-pull'), (.33, .26, .24, .5))).get(BASE.get(gym.EJ[ej][0], gym.EJ[ej][0]), .4) * ppm(ej)
def fijo(ej, k):
    """Lo que no se mueve en todo el ejercicio (bancos, barras, máquinas): entra en el gimnasio antes de pintar a la persona. Se coloca con la primera postura."""
    k = _una(np.array(k, float)[:, :2] * E, ej); e = ppm(ej); n = gym.EJ[ej][0]; casa = gym.EJ[ej][2] == 'casa'; s = Lienzo(); Y = piso(ej); f = bool(gym.G[n][0].get('frente')); n = BASE.get(n, n); pie = (34, 35, 41)
    ho, ca, ma, ti, ro = ((k[a] + k[a + 1]) / 2 for a in (5, 11, 9, 15, 13)); tr, de, *_ = coloca(ej, k / E, True); poste = lambda x, y0, y1: s.linea([x, y0], [x, y1], .05 * e, pie)
    def cojin(a, b, sep, pieza='cojin', largo=.8, extra=0.):
        """Una colchoneta por debajo (o por detrás) del tramo a→b, separada lo que abulta el cuerpo."""
        u = (b - a); l = np.hypot(*u); u = u / l; v = np.array([-u[1], u[0]]); v = v if v[1] > 0 or abs(v[1]) < .25 and v[0] < 0 else -v; c = (a + b) / 2 + v * sep * e; g = math.degrees(math.atan2(u[1], u[0])); g = (g + 90) % 180 - 90; s.pon(pieza, c, e, g, sx=(l + extra * e) / (largo * e)); return c
    def silla(x, y, espejo=False): s.pon('silla', [x, Y], e, espejo=espejo, sy=(Y - y) / (.485 * e))      # y: donde se apoya el cuerpo (10 cm bajo la cadera, 4 bajo la muñeca, 7 bajo el tobillo)
    def banco(x, y, **o): s.pon('banco', [x, Y], e, sy=(Y - y) / (.485 * e), **o)
    def asiento(x, y): poste(x, y, Y); s.linea([x - .22 * e, Y], [x + .22 * e, Y], .05 * e, pie); s.pon('asiento', [x, y], e)
    if 'mat' in gym.TX.get(n, [''])[0].replace(',', ' ').split() or n in ('elev-piernas', 'v-up', 'plancha-lateral'):                                              # esterilla: todo lo de suelo va encima
        A = np.maximum(*(maniqui(gym.esqueleto(ej, t, True), ej) for t in (0, 100))); xs = np.where(A[int(Y - .5 * e):].max(0) > .5)[0]; x0, x1 = max(-60, xs.min() - .1 * e), min(L + 60, xs.max() + .1 * e); q = np.array([[x0 + .07 * e, Y - .13 * e], [x1 + .07 * e, Y - .13 * e], [x1, Y + .07 * e], [x0, Y + .07 * e]])
        for d, c in ((.02 * e, (44, 62, 74)), (0, (78, 112, 126))): z = np.zeros((L, L), np.float32); cv2.fillConvexPoly(z, np.round(q + [0, d]).astype(np.int32), 1, cv2.LINE_AA); s.c = np.concatenate([np.array(c, np.float32) * z[..., None], z[..., None]], 2) + s.c * (1 - z[..., None])
    if n == 'pistol': m = k[9]; z = Y - .1 * e; s.pon('silla', [m[0] - .19 * e, z], e, sy=(z - m[1] - .03 * e) / (.95 * e))                 # a su lado, no delante
    if n == 'fondos-sillas': [s.pon('silla', [q[0] + d * .2 * e, Y], e, espejo=d > 0, sy=(Y - q[1] - .03 * e) / (.95 * e)) for q, d in ((k[9], 1), (k[10], -1))]
    if n == 'flexiones-mano-alta': s.pon('cajon', [k[9][0] + .07 * e, Y - .02 * e], e, sx=.75, sy=(Y - .02 * e - k[9][1] - .035 * e) / (.52 * e))
    if n == 'lateral-inclinado': c = cojin(ca, ho + (ho - ca) * .12, .27); poste(c[0], c[1], Y); s.linea([c[0] - .35 * e, Y], [c[0] + .35 * e, Y], .05 * e, pie)
    if ej == 'press-en-smith':
        for d in (-1, 1): poste(L / 2 + d * .4 * e, Y - 2.35 * e, Y); s.linea([L / 2 + d * .4 * e - .16 * e, Y], [L / 2 + d * .4 * e + .16 * e, Y], .06 * e, pie)
        s.linea([L / 2 - .4 * e, Y - 2.33 * e], [L / 2 + .4 * e, Y - 2.33 * e], .05 * e, pie)
    if n.endswith('-banco') and n != 'fondos-banco' or n == 'curl-fem':
        iz = ho[0] < ca[0]; y = max(ho[1], ca[1]) + .1 * e; banco((ho[0] + ro[0]) / 2 + .1 * e if n == 'curl-fem' else ca[0] + (-.6 if iz else .6) * e, y, espejo=not iz, sx=1.04)
        if n == 'curl-fem': q = ro + [-.02 * e, .13 * e]; s.linea(q, [q[0] + .3 * e, q[1] + .04 * e], .05 * e, pie)
    elif n in ('press-inclinado', 'triceps-inclinado', 'curl-inclinado'):
        if casa: silla(ca[0] + .02 * e, ca[1] + .12 * e, True)
        else: b = ca + (ho - ca) * 1.3; poste(ca[0] - .05 * e, ca[1] + .12 * e, Y); s.linea(b + [0, .2 * e], [b[0] + .05 * e, Y], .05 * e, pie); s.linea([b[0] - .1 * e, Y], [ca[0] + .25 * e, Y], .05 * e, pie); cojin(ca + (ho - ca) * .1, b, .17); s.pon('asiento', [ca[0] + .12 * e, ca[1] + .14 * e], e, -6)
    elif n == 'y-inclinado': m = (ho + ca) / 2; poste(m[0] + .1 * e, m[1] + .2 * e, Y); s.linea([m[0] - .3 * e, Y], [m[0] + .45 * e, Y], .05 * e, pie); cojin(ca, ho + (ho - ca) * .02, .17)
    elif n in ('press-maquina', 'triceps-maquina', 'crunch-maquina', 'ext-cuad', 'femoral-sentado'):
        s.pon('pila', [ca[0] - .62 * e, Y], e); b = ca - [.17 * e, 0]; s.linea([b[0] - .06 * e, ho[1] - .05 * e], [b[0] - .06 * e, Y], .06 * e, pie); s.linea([b[0] - .3 * e, Y], [ca[0] + .35 * e, Y], .06 * e, pie); poste(ca[0] + .05 * e, ca[1] + .1 * e, Y); c = [(b[0]), (ho[1] + ca[1]) / 2 - .02 * e]; s.pon('cojin', c, e, 88, sx=.78); s.pon('asiento', [ca[0] + .1 * e, ca[1] + .14 * e], e, sx=1.15)
    elif n == 'prensa': s.linea([ti[0] - .1 * e, Y - .05 * e], ti + (ti - ca) * 1.3, .06 * e, pie); s.linea([ho[0] - .3 * e, Y], [ti[0] + .5 * e, Y], .06 * e, pie); cojin(ca, k[:5].mean(0) + [0, -.05 * e], .17); s.pon('asiento', ca + [.05 * e, .15 * e], e, -14)
    elif n in ('abductores', 'pec-deck', 'jalon', 'press-sentado'):
        if n == 'pec-deck': s.pon('jalon-frente', [ca[0], Y - .02 * e], e); s.pon('cojin', [ca[0], (ho[1] + ca[1]) / 2 - .1 * e], e, 90, sx=1.05, sy=3.4)
        elif n == 'jalon' and not casa: return tr
        elif n == 'press-sentado': s.pon('cojin', [ca[0], (ho[1] + ca[1]) / 2 + .02 * e], e, 90, sx=.9, sy=3.2)
        if casa: silla(ca[0], ca[1] + .1 * e, True)
        else: asiento(ca[0], ca[1] + .13 * e)
    elif n in ('talones-sentado', 'curl-concentrado'):
        silla(ca[0] - .03 * e, ca[1] + .1 * e, True) if casa else banco(ca[0] - .3 * e, ca[1] + .1 * e)
    elif n == 'hiperextension': c = ca + [-.02 * e, .16 * e]; poste(c[0] - .02 * e, c[1], Y); s.linea([ti[0] - .1 * e, Y], [c[0] + .3 * e, Y], .05 * e, pie); s.linea([ti[0] - .02 * e, ti[1] + .05 * e], [c[0], c[1] + .1 * e], .045 * e, pie); s.pon('asiento', c, e, -40); s.pon('rodillo', ti + [-.02 * e, -.13 * e], e)
    elif n == 'crunch-declinado':
        u = (ca - ho) / np.hypot(*(ca - ho)); v = np.array([-u[1], u[0]]); b, c = ho - u * .32 * e, ca + u * .1 * e; w = ro + [-.01 * e, .13 * e]; pata = c[0] + .06 * e
        s.linea(c + v * .16 * e, w, .05 * e, pie); poste(pata, (c + v * .16 * e)[1], Y); s.linea(b + v * .16 * e, [(b + v * .16 * e)[0], Y], .05 * e, pie); s.linea([b[0] - .1 * e, Y], [ti[0] + .1 * e, Y], .05 * e, pie); s.linea(w, ti + [.1 * e, -.09 * e], .04 * e, pie); cojin(b, c, .15); s.pon('rodillo', w, e); s.pon('rodillo', ti + [.1 * e, -.09 * e], e)
    elif n == 'curl-predicador' and casa: c = (k[7] + k[8]) / 2; s.pon('mesa', [c[0] + .42 * e, Y], e, sx=.62, sy=(Y - c[1] - .05 * e) / (.97 * e))
    elif n == 'curl-predicador': c = (k[7] + k[5]) / 2 + [.02 * e, .13 * e]; poste(c[0] + .02 * e, c[1], Y); s.linea([c[0] - .3 * e, Y], [c[0] + .3 * e, Y], .05 * e, pie); s.pon('cojin', c + [.04 * e, .03 * e], e, 40, sx=.6)
    elif n in ('dominada', 'colgado'): h = Y - (min(k[9][1], k[10][1]) - .03 * e); s.pon('dominadas-frente' if f else 'dominadas-perfil', [L / 2 if f else ma[0], Y], e, sy=h / (2.2 * e), sx=1.05)
    elif n == 'fondos':
        h = Y - ma[1] - .05 * e
        if casa: [s.pon('silla', [ma[0] + d * .3 * e, Y], e, espejo=d < 0, sy=h / (.95 * e)) for d in (-1, 1)]
        else: _paralela(s, ej, 0, e)
    elif n == 'remo-invertido': s.pon('mesa' if casa else 'barra-baja', [ma[0] + (.35 * e if casa else 0), Y], e, sy=(Y - ma[1] + .05 * e) / ((.97 if casa else 1.) * e))
    elif n in ('flexiones-inclinadas', 'fondos-banco', 'fondos-pies-altos', 'flexiones-declinadas', 'pica-alta'):
        if n in ('flexiones-inclinadas', 'fondos-banco', 'fondos-pies-altos'):
            y = ma[1] + .04 * e; d = n == 'flexiones-inclinadas'
            if casa or d: silla(ma[0] + (.27 if d else -.12) * e, y, not d)
            else: banco(ma[0] - .56 * e, y)
        if n != 'flexiones-inclinadas' and n != 'fondos-banco': d = ti[0] > L / 2; silla(ti[0] + (.05 if d else -.02) * e, ti[1] + (.075 if n == 'fondos-pies-altos' else .135) * e, not d)
    elif n == 'bulgara': q = min((k[15], k[16]), key=lambda v: v[1]); silla(q[0] - .05 * e, q[1] + .055 * e, True) if casa else banco(q[0] - .42 * e, q[1] + .055 * e)
    elif n == 'step-up': q = min((k[15], k[16]), key=lambda v: v[1]); s.pon('cajon', [q[0] + .2 * e, Y], e, sy=(Y - q[1] - .07 * e) / (.52 * e))
    elif n == 'thrust': banco(ho[0] - .32 * e, ho[1] + .1 * e, sx=.62)
    elif n == 'pared': z = gym.esqueleto(ej, 100, True); s.pon('muro', [(z[5][0] + z[11][0]) / 2 * E - .33 * 2.6 * e, Y], e, sx=2.6)
    elif n == 'flexion-pared': s.pon('muro', [ma[0] + .3 * 2.6 * e, Y], e, espejo=True, sx=2.6)
    elif n == 'hack':
        u = (ho - ca) / np.hypot(*(ho - ca)); v = np.array([u[1], -u[0]]); v = v if v[0] < 0 else -v; a = ho + v * .23 * e + u * .5 * e; b = a - u * ((Y - a[1]) / abs(u[1])); s.linea(a, b, .055 * e, pie); s.linea(a + u * -.15 * e, [a[0] - .28 * e, Y], .05 * e, pie); s.linea([a[0] - .4 * e, Y], [ti[0] + .3 * e, Y], .06 * e, pie); s.linea([ti[0] - .16 * e, Y + .03 * e], [ti[0] + .32 * e, Y + .02 * e], .05 * e, (58, 60, 70))
    elif ej == 'elevacion-de-talones-en-maquina': s.pon('pila', [ca[0] - .55 * e, Y], e); s.linea([ca[0] - .7 * e, Y], [ca[0] + .3 * e, Y], .06 * e, pie)
    elif n in ('face-pull', 'ext-polea') and casa: s.pon('puerta', [PU(ej), Y], e)
    elif n == 'remo-puerta': s.pon('puerta', [ma[0] + .42 * e, Y], e)
    elif n == 'remo-sentado' and not casa: poste(ca[0], ca[1] + .1 * e, Y); s.linea([ca[0] - .25 * e, Y], [L * .9, Y], .06 * e, pie); s.pon('asiento', [ca[0] + .02 * e, ca[1] + .14 * e], e); poste(ti[0] + .1 * e, ti[1], Y); s.linea([ti[0] + .06 * e, ti[1] + .1 * e], [ti[0] + .12 * e, ti[1] - .22 * e], .05 * e, (58, 60, 70))
    elif n in ('suspension', 'escalador-suspension'): x = ti[0] - .05 * e; poste(x - .5 * e, Y - 2.2 * e, Y); s.linea([x - .75 * e, Y], [x - .1 * e, Y], .05 * e, pie); s.linea([x - .52 * e, Y - 2.2 * e], [x + .05 * e, Y - 2.2 * e], .05 * e, pie)
    if np.any(tr[..., 3]): s.c = s.c + tr * (1 - s.c[..., 3:])
    return s.c
def lleva(ej): return bool(gym.material(ej)) or gym.EJ[ej][0] == 'fondos' and gym.EJ[ej][2] != 'casa' or BASE.get(gym.EJ[ej][0], gym.EJ[ej][0]) in ('ext-cuad', 'femoral-sentado', 'curl-fem', 'prensa', 'suspension', 'escalador-suspension', 'pec-deck', 'abductores', 'press-maquina', 'triceps-maquina', 'crunch-maquina', 'hack') or ej in ('curl-en-maquina', 'curl-scott-en-maquina', 'elevacion-de-talones-en-maquina', 'fondos-en-maquina-asistida')
def tinte(im): luz = im.reshape(-1, 3).astype(np.float32).mean(0); return np.clip(luz / max(1, luz.mean()), .75, 1.3) ** .6 * np.clip(luz.mean() / 95, .72, 1.12)
def escena(plano, ej, k0):
    """El gimnasio vacío con sus aparatos ya colocados y su sombra en el suelo."""
    c = fijo(ej, k0); im = plano.astype(np.float32); a = c[..., 3]
    if not a.any(): return im
    e = ppm(ej); SUELO = piso(ej) - (.16 * e if gym.EJ[ej][0] == 'pallof' else 0); som = np.zeros((L, L), np.float32); xs = np.where(a[int(SUELO - .3 * e):int(SUELO + .04 * e)].max(0) > .5)[0]
    if len(xs): cv2.ellipse(som, (int(xs.mean()), int(SUELO + .015 * e)), (int(np.ptp(xs) / 2 + .1 * e), int(.075 * e)), 0, 0, 360, 1, -1, cv2.LINE_AA); som = cv2.GaussianBlur(som, (0, 0), .035 * e)
    im = im * (1 - .5 * som[..., None]); return im * (1 - c[..., 3:]) + c[..., :3] * tinte(plano)
def viste(im, k, a, ej, t=None):
    """El fotograma con lo que se mueve (pesas, cables, rodillos). im: 1024×1024×3; k: articulaciones en 480; a: silueta de la persona (0 a 1)."""
    if not lleva(ej): return im
    _, de, at, dedos, e = coloca(ej, k); im = im.astype(np.float32); t = tinte(im) if t is None else t; w = 1 - a[..., None]; im = im * (1 - at[..., 3:] * w) + at[..., :3] * t * w; m = np.zeros((L, L), np.float32); yy, xx = np.mgrid[0:L, 0:L].astype(np.float32)
    for x, y in dedos: m = np.maximum(m, np.clip((.052 * e - np.hypot(xx - x, yy - y)) / 5 + .5, 0, 1))
    v = 1 - (m * a)[..., None]; som = cv2.GaussianBlur(de[..., 3], (0, 0), .018 * e); som = np.roll(som, int(.02 * e), 0) * a; im = im * (1 - .28 * som[..., None] * (1 - de[..., 3:]))      # sombra suave del material sobre el cuerpo
    return im * (1 - de[..., 3:] * v) + de[..., :3] * t * v
