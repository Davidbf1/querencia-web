# De frente, los codos no se meten hacia el centro: si no, los antebrazos se cruzan en X ("pulpo").
# Por clip se elige cómo resolver el codo:
#   'linea': el codo al otro lado de la línea hombro-mano que un punto algo por encima del cuello
#            (hacia fuera/arriba si las manos van al centro o por encima; hacia abajo si los brazos van abiertos)
#   'fuera': el codo lo más hacia fuera posible
#   'cont':  sin saltos: la solución más cercana al codo del fotograma anterior (la primera, hacia fuera)
import math
import medita as M, gym3 as G
import g3_pecho as Pe, g3_espalda as E, g3_hombros as H
PREV = {}
_a_J = G.a_J
ACTIVO = [None]
MODO = {n: 'linea' for n in '''cruce-con-banda-de-pie cruce-de-poleas cruce-de-poleas-bajo giro-ruso-en-polea russian-twist
    russian-twist-con-disco plancha-lateral remo-al-menton-con-barra remo-al-menton-con-mochila remo-al-menton-en-polea
    rotacion-externa-con-banda rotacion-externa-en-polea curl-en-polea-alta curl-concentrado curl-concentrado-con-garrafa'''.split()}
MODO.update({n: 'fuera' for n in 'jalon-con-agarre-cerrado jalon-con-agarre-supino jalon-con-banda-elastica press-arnold press-arnold-con-botellas pajaros-en-maquina'.split()})
MODO['cruce-de-poleas-alto'] = 'cont'
MODO.update({n: 'fuera' for n in 'press-a-una-mano-con-mancuerna press-a-una-mano-con-mochila jalon-a-un-brazo-en-polea'.split()})

def a_J(f, vista, modo=None):
    J = _a_J(f, vista); modo = modo or MODO.get(ACTIVO[0])
    if vista != 'frente' or not modo: return J
    J0 = dict(J, **{k: 0 for k in ['brazoI', 'anteI', 'brazoD', 'anteD']}); P = M.esqueleto(J0); cx = P['cuello'][0]
    for i, s in enumerate('ID'):
        h, m = P['h' + s], f['manos'][i]; R = (cx, P['cuello'][1] - 8); sg = -1 if s == 'I' else 1
        cr = lambda q: (m[0] - h[0]) * (q[1] - h[1]) - (m[1] - h[1]) * (q[0] - h[0])
        sol = [M.ik(h, m, M.L['brazo'], M.L['ante'], fl) for fl in (1, -1)]
        codo = lambda ba: M.pt(h, ba[0], M.L['brazo'])
        if modo == 'cont':
            prev = PREV.get(s)
            b, a = min(sol, key=lambda ba: math.dist(codo(ba), prev)) if prev else max(sol, key=lambda ba: (codo(ba)[0] - cx) * sg)
            PREV[s] = codo((b, a))
        elif modo == 'fuera': b, a = max(sol, key=lambda ba: (codo(ba)[0] - cx) * sg)
        else: b, a = next((ba for ba in sol if cr(codo(ba)) * cr(R) <= 0), sol[0])
        J['brazo' + s], J['ante' + s] = b, a
    return J
G.a_J = a_J

def arco(A, B, n=10):
    """Manos por un arco alrededor de cada hombro (ángulo y radio interpolados), ritmo suave, ida y vuelta."""
    out = []
    for k in range(n + 1):
        t = (1 - math.cos(math.pi * k / n)) / 2; f = G.interp(A, B, t); P = M.esqueleto(_a_J(f, 'frente')); ms = []
        for i, s in enumerate('ID'):
            h = P['h' + s]; a0, a1 = M.ang(h, A['manos'][i]), M.ang(h, B['manos'][i]); r0, r1 = math.dist(h, A['manos'][i]), math.dist(h, B['manos'][i])
            ms.append(M.pt(h, a0 + ((a1 - a0 + 180) % 360 - 180) * t, r0 + (r1 - r0) * t))
        out.append(dict(f, manos=ms, lin=True))
    return out + out[-2:0:-1]
def _re(n, keys): G.CLIPS[n] = dict(G.CLIPS[n], keys=keys)
# recorridos que pasaban justo por el hombro (el brazo se plegaba del todo y el codo daba un salto)
# cruces: brazos abiertos casi estirados (si no, el codo queda hacia arriba en W)
for _n, _fin in (('cruce-de-poleas', (228, 236)), ('cruce-con-banda-de-pie', (228, 220))):
    _re(_n, [Pe.de_pie_f([(128, 185), (352, 185)]), Pe.de_pie_f([_fin, (480 - _fin[0], _fin[1])])])
_re('cruce-de-poleas-alto', arco(Pe.de_pie_f([(150, 100), (330, 100)]), Pe.de_pie_f([(226, 240), (254, 240)])))
_re('jalon-con-agarre-cerrado', [E.sent_f([(230, 100), (250, 100)]), E.sent_f([(232, 176), (248, 176)])])
_re('jalon-con-agarre-supino', [E.sent_f([(214, 98), (266, 98)]), E.sent_f([(214, 174), (266, 174)])])
_re('jalon-con-banda-elastica', [E.jbanda(62), E.jbanda(120)])
_re('press-arnold', [H.sen_f([(230, 170), (250, 170)]), H.sen_f(H.SB), H.sen_f(H.SA)])
_re('press-arnold-con-botellas', [H.pie_f([(230, 108), (250, 108)]), H.pie_f(H.ABAJO), H.pie_f(H.ARRIBA)])
_re('pajaros-en-maquina', arco(H.sen_f([(232, 232), (248, 232)]), H.sen_f([(116, 206), (364, 206)])))

_clip, _foto = G.clip, G.foto
def _nombre(spec): return next((n for n, s in G.CLIPS.items() if s is spec), None)
def clip(spec, *a, **k):
    PREV.clear(); ACTIVO[0] = _nombre(spec); return _clip(spec, *a, **k)
def foto(spec, *a, **k):
    PREV.clear(); ACTIVO[0] = _nombre(spec); return _foto(spec, *a, **k)
G.clip, G.foto = clip, foto
