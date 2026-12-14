# Todas las posturas de yoga de la app (coordenadas de guia.ts / yoga-clases.ts / ejercicio.ts) en el mismo esqueleto.
import math, re, json, math, sys
sys.path.insert(0, '/home/user/dibujo')
import medita as M
APP = '/home/user/Pruebas/src/domain/'
def objs(path, a, b):
    out = {}
    for line in open(path).read().split('\n')[a:b]:
        m = re.match(r"\s*'?([\w-]+)'?: (?:f\()?(\{.*\})\)?,\s*$", line)
        if not m: continue
        o = re.sub(r'(\w+):', r'"\1":', m.group(2))
        try: out[m.group(1)] = json.loads(o)
        except Exception: pass
    return out
DATA = {}
DATA.update(objs(APP + 'guia.ts', 55, 82))
DATA.update(objs(APP + 'yoga-clases.ts', 12, 40))
DE_PIE = {"frente": True, "cabeza": [100, 38], "cuello": [100, 56], "cadera": [100, 108], "brazos": [[[90, 82], [88, 106]], [[110, 82], [112, 106]]], "piernas": [[[96, 146], [96, 185]], [[104, 146], [104, 185]]]}
DATA['brazos-arriba'] = dict(DE_PIE, cabeza=[100, 37], brazos=[[[94, 32], [96, 8]], [[106, 32], [104, 8]]])
DATA['plancha'] = {"cabeza": [156, 146], "cuello": [140, 150], "cadera": [96, 160], "brazos": [[[140, 182], [165, 182]]], "piernas": [[[68, 170], [40, 182]]]}
k = 1.92
def mp(p): return (240 + (p[0] - 100) * k, 390 - (185 - p[1]) * k)
def flex(root, mid, end):
    hx, hy = end[0] - root[0], end[1] - root[1]; ex, ey = mid[0] - root[0], mid[1] - root[1]
    return 1 if hx * ey - hy * ex > 0 else -1
def desde_app(o):
    w = 1.0 if o.get('frente') else .15
    J = dict(cadera=mp(o['cadera']), tronco=M.ang(mp(o['cadera']), mp(o['cuello'])), cab=M.ang(mp(o['cuello']), mp(o['cabeza'])), w=w, lado=1)
    P = M.esqueleto(dict(J, **{q: 0 for q in ['brazoI', 'anteI', 'brazoD', 'anteD', 'musloI', 'tibiaI', 'musloD', 'tibiaD']}))
    bs, ps = list(o['brazos']), list(o['piernas'])
    if o.get('frente'):
        bs.sort(key=lambda b: b[0][0] + b[1][0]); ps.sort(key=lambda p: p[0][0] + p[1][0])
    for i, s in enumerate('ID'):
        br = bs[min(i, len(bs) - 1)]; pi = ps[min(i, len(ps) - 1)]
        c, m = mp(br[0]), mp(br[1]); r, f = mp(pi[0]), mp(pi[1])
        # ángulos tal cual (piernas y brazos libres); manos apoyadas en el suelo: que lleguen al suelo
        if br[1][1] >= 178: J['brazo' + s], J['ante' + s] = M.ik(P['h' + s], m, M.L['brazo'], M.L['ante'], flex(mp(o['cuello']), c, m))
        else: J['brazo' + s], J['ante' + s] = M.ang(mp(o['cuello']), c), M.ang(c, m)
        J['muslo' + s], J['tibia' + s] = M.ang(mp(o['cadera']), r), M.ang(r, f)
    return M.apoya(J, 392)
for n, o in DATA.items():
    if n in M.MEDITA or n.startswith('_'): continue
    M.POS[n] = desde_app(o)
# a mano: las dos que la conversión dejaba apelotonadas
_J = M.pose((240, 222), 48, 56, [(322, 390), (330, 390)], [(234, 390), (238, 390)], flexb=(-1, -1), flexp=(1, -1)); _J.update(w=.15, lado=1)
M.POS['flexion-adelante'] = M.apoya(_J, 392)
_J = M.pose((240, 244), -90, -90, [(202, 388), (278, 388)], [(162, 390), (318, 390)], flexb=(1, -1), flexp=(-1, 1), esc=-.7); _J.update(w=1.0, lado=1)
M.POS['pliegue-ancho'] = M.apoya(_J, 392)
M.POS['cuello-izq'] = M.POS['sentado-cuello-izq']; M.POS['cuello-der'] = M.POS['sentado-cuello-der']
# Guerrero II de frente: rodilla delantera a 90° sobre el tobillo, pierna de atrás estirada, brazos en cruz
_h = (226, 296); _cI = (211, 296); _pI = (78, 392); _f = 82 / math.dist(_cI, _pI)
_J = M.pose(_h, -90, -90, [(100, 188), (352, 188)], [_pI, (322, 392)], flexb=(1, -1), rodillas=[(_cI[0] + (_pI[0] - _cI[0]) * _f, _cI[1] + (_pI[1] - _cI[1]) * _f), (320, 306)])
_J.update(w=1.0, lado=1); M.POS['guerrero2'] = M.apoya(_J, 392)
# Perro boca abajo: brazos rectos en línea con la espalda (no doblados)
_J = dict(M.POS['perro']); _a = _J['tronco'] + 8
for _s in 'ID': _J['brazo' + _s] = _J['ante' + _s] = _a
M.POS['perro'] = M.apoya(_J, 392)
# Rodillas al pecho: tumbada boca arriba, muslos hacia el pecho y talones cerca de los glúteos; manos en las espinillas
_J = M.pose((262, 372), 180, 182, [(262, 318), (266, 314)], [(300, 336), (304, 332)], flexb=(1, 1), flexp=(1, 1)); _J.update(w=.15, lado=1)
M.POS['rodillas-pecho'] = M.apoya(_J, 392)
# Apoyos: lo que en la postura va al suelo (manos, rodillas, espinillas) toca el suelo; nada queda en el aire.
def _pose(cadera, tronco, cab, manos, pies, flexb=(1, 1), flexp=(1, 1), rodillas=None, w=.15):
    """Como M.pose pero con el ancho de hombros/cadera de la vista (de perfil w=.15), para que manos y pies caigan justo donde se pide."""
    J = dict(cadera=cadera, tronco=tronco, cab=cab, esc=1.0, w=w, lado=1)
    P = M.esqueleto(dict(J, **{k: 0 for k in ['brazoI', 'anteI', 'brazoD', 'anteD', 'musloI', 'tibiaI', 'musloD', 'tibiaD']}))
    for i, s in enumerate('ID'):
        # el codo nunca por debajo del suelo: si queda bajo él, se dobla hacia el otro lado
        for fl in (flexb[i], -flexb[i]):
            J['brazo' + s], J['ante' + s] = M.ik(P['h' + s], manos[i], M.L['brazo'], M.L['ante'], fl)
            if M.pt(P['h' + s], J['brazo' + s], M.L['brazo'])[1] <= max(393, manos[i][1] + 1): break
        if rodillas: J['muslo' + s], J['tibia' + s] = M.ang(P['c' + s], rodillas[i]), M.ang(rodillas[i], pies[i])
        else: J['muslo' + s], J['tibia' + s] = M.ik(P['c' + s], pies[i], M.L['muslo'], M.L['tibia'], flexp[i])
    return J
def _perfil(J): J.update(w=.15, lado=1); return M.apoya(J, 392)
def _mano(J, s, obj):
    """Lleva la mano s a obj (codo doblado hacia su lado natural lo corrige la anatomía al dibujar)."""
    P = M.esqueleto(dict(J, **{q: 0 for q in ['brazoI', 'anteI', 'brazoD', 'anteD']}))
    J['brazo' + s], J['ante' + s] = M.ik(P['h' + s], obj, M.L['brazo'], M.L['ante'], 1)
def _tronco_desde(pies, ang, alto):
    """Cuerpo recto desde los pies: devuelve cadera y cuello a lo largo de una línea con ese ángulo."""
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang)); L_ = M.L['muslo'] + M.L['tibia']
    return (pies[0] + c * L_, pies[1] + s_ * L_)
# Plancha alta: brazos rectos y verticales, manos en el suelo bajo los hombros, cuerpo en línea
_a = -math.degrees(math.asin((390 - (390 - 106 + 2)) / 262)); _cad = _tronco_desde((100, 390), _a, 0)
_cu = M.pt(_cad, _a, M.L['torso'])
_J = _pose(_cad, _a, _a - 4, [(_cu[0] + 1, 392), (_cu[0] + 3, 392)], [(100, 390), (104, 390)], flexb=(1, 1), flexp=(1, 1))
M.POS['plancha-alta'] = _perfil(_J)
# Plancha (antebrazos): codos en el suelo bajo los hombros, antebrazos apoyados hacia delante
_a = -math.degrees(math.asin((390 - (390 - M.L['brazo'] + 2)) / 262)); _cad = _tronco_desde((96, 390), _a, 0)
_cu = M.pt(_cad, _a, M.L['torso'])
_J = _pose(_cad, _a, _a - 6, [(_cu[0] + 50, 391), (_cu[0] + 52, 391)], [(96, 390), (100, 390)], flexb=(1, 1), flexp=(1, 1))
for _s in 'ID': _J['brazo' + _s] = 90; _J['ante' + _s] = 0
M.POS['plancha'] = _perfil(_J)
# Cuadrupedia, gato y vaca: rodillas bajo la cadera y espinillas en el suelo; manos en el suelo bajo los hombros
for _n in ('cuadrupedia', 'gato', 'vaca'):
    _o = M.POS[_n]; _tr = max(-12, _o['tronco']); _cad = (182, 390 - M.L['muslo'])
    _cu = M.pt(_cad, _tr, M.L['torso'])
    _J = _pose(_cad, _tr, _o['cab'], [(_cu[0] + 2, 392), (_cu[0] + 4, 392)], [(_cad[0] - M.L['tibia'], 390), (_cad[0] - M.L['tibia'] + 2, 390)],
                flexb=(1, 1), rodillas=[(_cad[0], 390), (_cad[0] + 2, 390)])
    M.POS[_n] = _perfil(_J)
# Niño, puente, torsión tumbada y flexión adelante: las manos al suelo
for _n, _obj in (('nino', [(384, 390), (388, 390)]), ('torsion-tumbado', [(92, 390), (96, 390)]),
                 ):
    _J = dict(M.POS[_n]); _P = M.esqueleto(_J); _dy = 392 - M.suelo(_J)
    for _i, _s in enumerate('ID'): _mano(_J, _s, (_obj[_i][0], _obj[_i][1] - _dy))
    M.POS[_n] = M.apoya(_J, 392)
# Puente: hombros y cabeza en el suelo, cadera arriba, espinillas verticales con los pies en el suelo, manos al suelo
_J = _pose((258, 310), 137, 180, [(282, 391), (286, 391)], [(340, 390), (344, 390)], rodillas=[(340, 312), (344, 312)])
M.POS['puente'] = _perfil(_J)
# Flexión hacia delante: piernas rectas con los pies en el suelo, tronco colgando y manos en el suelo junto a los pies
_J = _pose((240, 232), 70, 80, [(276, 392), (280, 392)], [(234, 390), (238, 390)], flexb=(1, 1), flexp=(1, 1))
M.POS['flexion-adelante'] = _perfil(_J)
# Bebé feliz: rodillas hacia las axilas, espinillas verticales y las manos cogiendo los tobillos
_J = _pose((240, 372), 180, 182, [(171, 286), (175, 284)], [(169, 296), (173, 294)], rodillas=[(169, 331), (173, 329)])
_J = dict(_J)
for _s, _k in (('I', (169, 331)), ('D', (173, 329))):
    _c = M.esqueleto(_J)['c' + _s]; _J['muslo' + _s] = M.ang(_c, _k); _J['tibia' + _s] = -90
M.POS['bebe-feliz'] = _perfil(_J)
for _i, _s in enumerate('ID'):
    _P = M.esqueleto(M.POS['bebe-feliz']); _p = _P['pie' + _s]; _mano(M.POS['bebe-feliz'], _s, (_p[0] + 2, _p[1] + 14))
# Triángulo de frente: piernas rectas y abiertas con los dos pies en el suelo, tronco casi paralelo al suelo,
# la mano de abajo apoyada en la espinilla delantera y la de arriba hacia el techo
_J = _pose((240, 260), -8, -60, [(0, 0), (0, 0)], [(0, 0), (0, 0)], flexp=(1, -1), w=1.0); _P = M.esqueleto(_J)
_pi, _pd = [(_P['c' + _s][0] + _g * math.sqrt(159 ** 2 - (392 - _P['c' + _s][1]) ** 2), 392) for _s, _g in (('I', -1), ('D', 1))]
_J = _pose((240, 260), -8, -60, [(0, 0), (0, 0)], [_pi, _pd], flexp=(1, -1), w=1.0)
_P = M.esqueleto(_J); _rd, _ped = _P['rodD'], _P['pieD']
_mano(_J, 'D', (_rd[0] + (_ped[0] - _rd[0]) * .58, _rd[1] + (_ped[1] - _rd[1]) * .58))
_hI = M.esqueleto(_J)['hI']; _mano(_J, 'I', (_hI[0] + 2, _hI[1] - 105))
M.POS['triangulo'] = M.apoya(_J, 392)
# Zancada baja: rodilla de atrás y empeine en el suelo; rodilla delantera sobre el tobillo; manos en la rodilla
_J = _pose((232, 330), -76, -74, [(300, 308), (304, 310)], [(313, 392), (98, 390)], flexb=(1, 1),
            rodillas=[(313, 314), (176, 390)])
M.POS['zancada-baja'] = _perfil(_J)
# Media flexión: espalda casi plana y manos en las espinillas (rodillas algo flexionadas)
_J = _pose((226, 240), 8, 14, [(262, 320), (266, 322)], [(238, 392), (242, 392)], flexb=(1, 1), flexp=(1, 1))
M.POS['media-flexion'] = _perfil(_J)
YOGA = [n for n in M.POS if not n.startswith('_')]
if __name__ == '__main__':
    from PIL import Image
    ns = sorted(YOGA); cols = 9; c = Image.new('RGB', (cols * 160, ((len(ns) + cols - 1) // cols) * 160), 'white')
    for i, n in enumerate(ns):
        c.paste(M.dibuja(M.POS[n], M.PERS['awa'], 0, 'awa').resize((160, 160)), ((i % cols) * 160, (i // cols) * 160))
    c.save('/home/user/dibujo/med/yoga.png'); print(len(ns), ns)
    print('faltan', sorted(set(open('/dev/stdin').read().split()) - set(YOGA)))
