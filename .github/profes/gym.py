# El gimnasio en cine de animación: qué se ve en cada ejercicio y el esqueleto exacto de cada momento (inicio, final y tres pasos intermedios).
# Sin librerías pesadas en la lista (la usa también el reparto). python gym.py hoja <salida.png>  → todos los esqueletos, para revisarlos a ojo
import json, math, os, sys
D = os.path.dirname(os.path.abspath(__file__)); G = json.load(open(f'{D}/gym.json'))
def p(cab, cue, cad, br, pi, f=False): return dict(cabeza=cab, cuello=cue, cadera=cad, brazos=br, piernas=pi, frente=f)
def cambia(b, **k): return {**b, **k}
_pie = [[[98, 146], [98, 185]], [[102, 146], [102, 185]]]; _sen = [[[118, 140], [118, 185]]]; _fs = [[[82, 146], [78, 185]], [[118, 146], [122, 185]]]; _fp = [[[94, 148], [92, 185]], [[106, 148], [108, 185]]]
_f = dict(cab=(100, 38), cue=(100, 56), cad=(100, 108)); _s = dict(cab=(100, 60), cue=(100, 78), cad=(100, 132)); _m = dict(cab=(76, 60), cue=(76, 80), cad=(78, 140)); _d = dict(cab=(100, 38), cue=(100, 56), cad=(100, 108))
def esp(l): return [[[200 - x, y] for x, y in b] for b in l]
def dos(b): return [b, [[200 - x, y] for x, y in b]]
# Las que no son la postura general de su grupo (en 200×200, suelo en y=185, de perfil mirando a la derecha o de frente)
G.update({
 'bulgara': [p((100, 42), (100, 60), (98, 112), [[[98, 86], [100, 110]]], [[[112, 146], [112, 185]], [[86, 148], [56, 140]]]), p((106, 66), (102, 84), (94, 136), [[[102, 110], [106, 134]]], [[[128, 148], [112, 185]], [[84, 172], [54, 142]]])],
 'pistol': [p((100, 38), (100, 56), (98, 108), [[[116, 78], [138, 84]]], [[[98, 146], [98, 185]], [[116, 142], [136, 172]]]), p((104, 72), (96, 88), (78, 136), [[[118, 96], [140, 94]]], [[[112, 142], [98, 185]], [[114, 136], [150, 146]]])],
 'thrust': [p((36, 124), (54, 132), (100, 166), [[[76, 150], [98, 152]]], [[[136, 142], [140, 185]]]), p((36, 132), (54, 134), (104, 136), [[[78, 130], [102, 122]]], [[[142, 140], [142, 185]]])],
 'puente-una': [p((40, 175), (58, 174), (110, 174), [[[80, 180], [100, 182]]], [[[140, 140], [150, 182]], [[146, 150], [180, 134]]]), p((40, 175), (58, 174), (106, 146), [[[80, 180], [100, 182]]], [[[142, 134], [150, 182]], [[142, 128], [178, 112]]])],
 'patada-polea': [p((106, 40), (104, 58), (98, 108), [[[116, 80], [136, 82]]], [[[98, 146], [98, 185]], [[102, 146], [98, 183]]]), p((114, 44), (108, 60), (98, 108), [[[118, 82], [138, 84]]], [[[98, 146], [98, 185]], [[76, 138], [48, 162]]])],
 'talones-sentado': [p((84, 60), (84, 80), (84, 138), [[[96, 110], [116, 130]]], [[[122, 140], [122, 182]]]), p((84, 60), (84, 80), (84, 138), [[[96, 108], [116, 122]]], [[[122, 130], [120, 176]]])],
 'abductores': [p(*_s.values(), dos([[80, 104], [82, 128]]), dos([[90, 146], [88, 185]]), True), p(*_s.values(), dos([[80, 104], [80, 128]]), dos([[66, 142], [62, 183]]), True)],
 'buenos-dias': [p(*_d.values(), [[[90, 76], [102, 62]]], _pie), p((146, 92), (130, 95), (80, 110), [[[122, 114], [136, 102]]], [[[96, 146], [96, 185]], [[98, 146], [98, 185]]])],
 'femoral-sentado': [p(*_m.values(), [[[84, 112], [96, 132]]], [[[118, 142], [156, 150]]]), p(*_m.values(), [[[84, 112], [96, 132]]], [[[118, 142], [104, 178]]])],
 'hiperextension': [p((146, 152), (136, 136), (100, 112), [[[122, 146], [140, 146]]], [[[78, 144], [56, 176]]]), p((142, 56), (130, 72), (100, 112), [[[124, 94], [138, 80]]], [[[78, 144], [56, 176]]])],
 'y-inclinado': [p((142, 74), (128, 88), (88, 130), [[[132, 114], [134, 140]]], [[[66, 158], [42, 183]]]), p((142, 74), (128, 88), (88, 130), [[[150, 74], [172, 58]]], [[[66, 158], [42, 183]]])],
 'oso': [p((152, 110), (138, 120), (72, 124), [[[137, 152], [136, 182]]], [[[88, 160], [54, 178]]]), p((152, 108), (138, 117), (70, 114), [[[137, 150], [136, 182]]], [[[86, 152], [54, 178]]])],
 'pullover-polea': [p((112, 42), (106, 60), (94, 110), [[[128, 56], [150, 42]]], _pie), p((112, 42), (106, 60), (94, 110), [[[114, 88], [116, 114]]], _pie)],
 'flexion-pared': [p((114, 42), (106, 59), (94, 108), [[[126, 62], [146, 66]], [[131, 69], [155, 71]]], [[[86, 146], [76, 185]]]), p((136, 48), (124, 64), (102, 109), [[[126, 86], [146, 66]], [[127, 90], [155, 71]]], [[[90, 147], [76, 185]]])],
 'pica-alta': [p((142, 152), (138, 136), (104, 92), [[[146, 160], [150, 185]]], [[[76, 114], [46, 136]]]), p((148, 172), (142, 157), (106, 104), [[[164, 164], [152, 185]]], [[[76, 122], [46, 138]]])],
 'remo-puerta': [p((82, 50), (86, 67), (98, 114), [[[110, 76], [136, 84]]], [[[110, 148], [116, 185]]]), p((98, 42), (98, 60), (100, 111), [[[80, 82], [106, 86]]], [[[108, 148], [116, 185]]])],
 'press-maquina': [p(*_m.values(), [[[66, 106], [92, 98]]], _sen), p(*_m.values(), [[[102, 90], [130, 92]]], _sen)],
 'triceps-maquina': [p(*_m.values(), [[[64, 104], [90, 104]]], _sen), p(*_m.values(), [[[72, 112], [88, 136]]], _sen)],
 'crunch-maquina': [p((78, 58), (78, 78), (78, 140), [[[96, 86], [92, 62]]], _sen), p((114, 84), (100, 96), (78, 140), [[[120, 106], [122, 82]]], _sen)],
 'crunch-declinado': [p((38, 166), (54, 160), (102, 140), [[[62, 142], [46, 152]]], [[[132, 116], [158, 146]]]), p((86, 80), (88, 98), (102, 140), [[[106, 92], [94, 76]]], [[[132, 116], [158, 146]]])],
 'suspension': [p((158, 134), (142, 138), (98, 150), [[[142, 162], [142, 184]]], [[[68, 150], [38, 148]]]), p((158, 132), (142, 136), (98, 143), [[[142, 160], [142, 184]]], [[[68, 147], [38, 148]]])],
 'escalador-suspension': [p((158, 132), (142, 136), (98, 146), [[[142, 160], [142, 184]]], [[[68, 148], [38, 148]]]), p((158, 132), (142, 136), (98, 138), [[[142, 160], [142, 184]]], [[[126, 160], [92, 158]]])],
 'curl-inclinado': [p((72, 62), (76, 82), (92, 140), [[[72, 112], [74, 142]]], [[[132, 142], [132, 185]]]), p((72, 62), (76, 82), (92, 140), [[[74, 112], [98, 92]]], [[[132, 142], [132, 185]]])],
 'press-sentado': [p(*_s.values(), dos([[76, 102], [80, 80]]), _fs, True), p(*_s.values(), dos([[84, 52], [92, 26]]), _fs, True)],
 'triceps-inclinado': [p((54, 100), (66, 114), (100, 150), [[[70, 82], [46, 84]]], [[[134, 144], [138, 185]]]), p((54, 100), (66, 114), (100, 150), [[[70, 82], [76, 52]]], [[[134, 144], [138, 185]]])],
 'pallof': [p(*_d.values(), [[[94, 82], [114, 78]]], _pie), p(*_d.values(), [[[124, 72], [150, 74]]], _pie)],
 'circulos': [p(*_f.values(), dos([[72, 72], [48, 78]]), _fp, True), p(*_f.values(), dos([[74, 52], [52, 40]]), _fp, True)],
 'cruce-bajo': [p(*_f.values(), dos([[78, 82], [62, 104]]), _fp, True), p(*_f.values(), dos([[86, 78], [96, 60]]), _fp, True)],
 'cruce-alto': [p(*_f.values(), dos([[74, 50], [52, 36]]), _fp, True), p(*_f.values(), dos([[84, 82], [97, 102]]), _fp, True)],
 'giro-polea': [p(*_f.values(), [[[80, 76], [56, 78]], [[96, 80], [62, 84]]], _fp, True), p(*_f.values(), esp([[[80, 76], [56, 78]], [[96, 80], [62, 84]]]), _fp, True)],
 'fondos-suelo': [p((82, 86), (84, 104), (106, 150), [[[74, 134], [70, 182]]], [[[138, 146], [148, 185]]]), p((80, 106), (84, 124), (108, 172), [[[60, 146], [70, 182]]], [[[140, 150], [148, 185]]])],
 'fondos-pies-altos': [p((84, 56), (84, 76), (96, 132), [[[72, 102], [74, 130]]], [[[134, 134], [170, 136]]]), p((82, 82), (84, 102), (98, 160), [[[58, 112], [74, 130]]], [[[136, 146], [170, 136]]])],
 'frontal': [p(*_d.values(), [[[122, 64], [106, 54]]], _pie), p((106, 62), (100, 80), (82, 130), [[[124, 88], [108, 78]]], [[[116, 142], [100, 185]]])],
 'prensa': [p((40, 112), (52, 126), (82, 162), [[[70, 158], [90, 164]]], [[[96, 124], [126, 130]]]), p((40, 112), (52, 126), (82, 162), [[[70, 158], [90, 164]]], [[[112, 134], [140, 112]]])],
 'pared': [p((84, 50), (84, 68), (86, 118), [[[90, 96], [96, 120]]], [[[106, 150], [118, 185]]]), p((84, 78), (84, 96), (84, 147), [[[92, 122], [114, 140]]], [[[122, 147], [118, 185]]])],
 'fondos-suelo': [p((80, 106), (78, 124), (106, 160), [[[70, 154], [66, 183]]], [[[138, 146], [150, 185]]]), p((76, 122), (74, 141), (106, 172), [[[50, 158], [66, 183]]], [[[138, 150], [150, 185]]])],
 'crunch-inverso': [p((40, 174), (58, 174), (104, 176), [[[80, 180], [104, 182]]], [[[118, 142], [138, 172]]]), p((40, 174), (58, 174), (102, 168), [[[80, 180], [104, 182]]], [[[92, 131], [126, 118]]])],
})
def en_banco(o, sube=42):
    b = lambda q: (q[0], q[1] - sube); cx, cy = b(o['cadera']); return p(b(o['cabeza']), b(o['cuello']), (cx, cy), [[b(x) for x in r] for r in o['brazos']], [[[cx + 38, cy + 2], [cx + 42, 185]]])
for _n in ('press-banca', 'press-mancuernas', 'aperturas', 'pullover', 'press-frances'): G[_n + '-banco'] = [en_banco(o) for o in G[_n]]
def sube(o, a, piernas=True): f = lambda q: (q[0], q[1] - a); return {**o, 'cabeza': f(o['cabeza']), 'cuello': f(o['cuello']), 'cadera': f(o['cadera']), 'brazos': [[f(x) for x in r] for r in o['brazos']], 'piernas': [[f(x) for x in r] for r in o['piernas']] if piernas else [[[o['cadera'][0] + 37, o['cadera'][1] - a + 1], [o['cadera'][0] + 41, 185]]]}
G['elev-piernas-banco'] = [sube(o, 42) for o in G['elev-piernas']]; G['curl-fem'] = [sube(o, 40) for o in G['curl-fem']]; G['press-inclinado'] = [sube(o, 32, False) for o in G['press-inclinado']]
# el cajón mide 40 cm: el pie que sube va encima desde el principio y al final los dos
G['step-up'] = [p((99, 38), (95, 57), (90, 109), [[[96, 83], [101, 107]]], [[[126, 113], [122, 148]], [[92, 147], [86, 185]]]), p((120, 1), (118, 20), (118, 72), [[[117, 46], [122, 70]]], [[[121, 110], [121, 148]], [[125, 110], [125, 148]]])]
# remo con toalla: las manos no se mueven (la toalla va atada a la puerta); es el cuerpo el que va hacia ella
G['remo-puerta'] = [p((76, 53), (82, 70), (99, 116), [[[108, 78], [134, 84]]], [[[111, 150], [120, 185]]]), p((116, 42), (113, 60), (114, 111), [[[100, 86], [134, 84]]], [[[118, 148], [120, 185]]])]
def _remo(y, py): return [p((70 + a, y - 80), (71 + a, y - 60), (72, y), [m], [[[108, y - 10], [142, py]]]) for a, m in ((6, [[96, y - 36], [126, y - 26]]), (-3, [[56, y - 30], [90, y - 24]]))]
G['remo-sentado'] = _remo(143, 152); G['remo-sentado-en-casa'] = _remo(178, 182)                       # en la polea, sobre su asiento; en casa, sentado en el suelo
# pica: al bajar, la cabeza va por delante de las manos y los codos hacia atrás
G['pike'] = [p((143, 165), (138, 150), (101, 109), [[[150, 166], [160, 185]]], [[[77, 146], [52, 185]]]), p((168, 173), (152, 164), (113, 124), [[[134, 176], [158, 185]]], [[[85, 150], [52, 185]]])]
G['pica-alta'] = [p((142, 152), (138, 136), (104, 92), [[[146, 160], [150, 185]]], [[[76, 114], [46, 136]]]), p((166, 173), (151, 160), (114, 118), [[[132, 172], [150, 185]]], [[[80, 128], [46, 136]]])]
G['bulgara'][1]['piernas'][1][1] = [56, 140]
# de lado, mirando a la polea (de frente, la máquina quedaba a la espalda)
_dp = [[[99, 147], [99, 185]]]
G['face-pull'] = [p((101, 38), (99, 56), (99, 108), [[[124, 58], [150, 52]]], _dp), p((99, 38), (97, 56), (99, 108), [[[84, 62], [106, 46]]], _dp)]
G['ext-polea'] = [p((102, 39), (100, 57), (98, 108), [[[99, 86], [121, 74]]], _dp), p((102, 39), (100, 57), (98, 108), [[[97, 86], [106, 109]]], _dp)]
G['hack'] = [p((63, 44), (71, 62), (92, 110), [[[82, 84], [88, 62]]], [[[110, 145], [118, 185]]]), p((80, 82), (88, 100), (108, 147), [[[99, 122], [105, 100]]], [[[143, 157], [118, 185]]])]      # espalda en el respaldo inclinado, que baja por su carril
G['salto'][1]['brazos'] = [[(lambda c: [c[0] + 3, c[1] - 30])(G['salto'][1]['cuello']), (lambda c: [c[0] + 5, c[1] - 56])(G['salto'][1]['cuello'])]]
G['rueda'] = [p((144, 120), (128, 126), (78, 141), [[[130, 152], [132, 177]]], [[[70, 179], [36, 182]]]), p((160, 162), (146, 156), (104, 140), [[[168, 167], [188, 177]]], [[[70, 179], [36, 182]]])]
G['pike'][0] = p((160, 146), (148, 133), (98, 110), [[[149, 158], [150, 185]]], [[[86, 146], [76, 185]]]); G['pike'][1] = p((168, 172), (153, 158), (112, 120), [[[131, 172], [150, 185]]], [[[94, 152], [76, 185]]])
for _n in ('russian',): G[_n] = [(lambda o, a: {**o, **{c: (o[c][0], o[c][1] + a) for c in ('cabeza', 'cuello', 'cadera')}, **{c: [[(x, y + a) for x, y in m] for m in o[c]] for c in ('brazos', 'piernas')}})(o, 178 - o['cadera'][1]) for o in G[_n]]
_n0, _h0 = G['bicicleta'][0]['cuello'], G['bicicleta'][0]['cabeza']
for _o in G['bicicleta']: _c, _h = _o['cuello'], _o['cabeza']; _o['brazos'] = [[(_c[0] + 8, _c[1] - 25), (_h[0] + 1, _h[1] - 8)]]              # manos junto a la cabeza
# banco declinado: piernas dobladas sobre un rodillo y empeines debajo del otro
for _o in G['crunch-declinado']: _o['piernas'] = [[[134, 118], [156, 149]]]
for _o in G['tijera']: _o['frente'] = True
# variantes que hacen otra cosa que el ejercicio de su grupo (primer brazo o pierna: el del fondo; segundo: el de delante)
G['talones'][1].update(cabeza=(101, 28), cuello=(101, 46), cadera=(100, 98), brazos=[[[97, 74], [99, 96]]], piernas=[[[99, 137], [103, 174]]])
G['talon-una'] = [cambia(o, brazos=[[(112, o['cuello'][1] + 24), (126, o['cuello'][1] + 34)]], piernas=[[(106, o['cadera'][1] + 38), (84, o['cadera'][1] + 60)], o['piernas'][0]]) for o in G['talones']]
G['prensa-una'] = [cambia(o, piernas=[[(112, 143), (114, 182)], o['piernas'][0]]) for o in G['prensa']]
_a, _z = G['superman']; G['superman-alterno'] = [cambia(_a, brazos=_a['brazos'] * 2, piernas=_a['piernas'] * 2), p((162, 167), (146, 171), (96, 178), [[(156, 163), (182, 152)], [(150, 178), (176, 180)]], [[(60, 179), (22, 180)], [(60, 169), (22, 158)]])]
_a = G['flexiones'][0]; _m2 = [(140, 156), (140, 182)]; G['toques-hombro'] = [cambia(_a, brazos=[_m2, _m2]), cambia(_a, brazos=[_m2, [(156, 150), (147, 134)]])]; G['arrastre'] = [cambia(_a, brazos=[_m2, [(142, 156), (148, 180)]]), cambia(_a, brazos=[_m2, [(126, 156), (120, 180)]])]
G['plancha-rodillas'] = [p((156, 145), (140, 150), (98, y), G['plancha'][0]['brazos'], [[(66, 183), (32, 184)]]) for y in (164, 159)]
_a = G['plancha'][0]; G['plancha-pierna'] = [cambia(_a, piernas=_a['piernas'] * 2), cambia(_a, piernas=[_a['piernas'][0], [(66, 150), (30, 138)]])]
_a = G['crunch-declinado'][0]; G['press-declinado'] = [cambia(_a, brazos=[[(54 + a, 160 - b), (54 + c, 160 - d)]]) for a, b, c, d in ((24, 8, 17, 25), (13, 28, 15, 53))]
G['hollow'] = [p((38, 160), (54, 166), (100, 178), [[(32, 154), (8, 146)]], [[(138, 168), (174, 156)]]), p((40, 156), (55, 163), (100, 178), [[(34, 148), (12, 137)]], [[(138, 165), (173, 150)]])]
G['toques-talon'] = [p((46, 152), (60, 161), (100, 178), [[(82, 171), (104, 172)]] * 2, [[(128, 146), (138, 184)]]), p((48, 151), (62, 160), (100, 178), [[(80, 170), (100, 170)], [(88, 172), (114, 178)]], [[(128, 146), (138, 184)]])]
G['colgado-recto'] = [G['colgado'][0], cambia(G['colgado'][1], piernas=[[(138, 111), (175, 114)]])]
G['fondos-asistidos'] = [cambia(o, piernas=[[(102, o['cadera'][1] + 39), (64, o['cadera'][1] + 41)]]) for o in G['fondos']]
G['pistol'] = [cambia(G['pistol'][0], brazos=[[(96, 80), (117, 96)], [(118, 72), (142, 76)]], piernas=[[(98, 146), (98, 185)], [(120, 140), (150, 162)]]), cambia(G['pistol'][1], brazos=[[(88, 110), (117, 96)], [(120, 98), (144, 92)]])]      # una mano en el respaldo, que está a su lado: la pierna estirada pasa libre
for _n in ('remo', 'curl-concentrado'):                                                                                 # a una mano: la otra se apoya en la rodilla
    for _o in G[_n]: _k = _o['piernas'][0][0]; _c = _o['cuello']; _o['brazos'] = [[((_c[0] + _k[0]) / 2 - 8, (_c[1] + _k[1]) / 2), (_k[0] + 5, _k[1] - 8)], _o['brazos'][-1]]
for _o in G['curl-concentrado']: _k = _o['piernas'][0][0]; _o['brazos'][0] = [_o['brazos'][0][0], (_k[0] - 5, _k[1] - 9)]
for _o in G['goblet']: _c = _o['cuello']; _o['brazos'] = [[(_c[0] + 9, _c[1] + 31), (_c[0] + 13, _c[1] + 19)]]          # la pesa, pegada al pecho y no delante de la cara
G['remo-invertido'] = [p((23, 164), (41, 169), (92, 175), [[(30, 142), (52, 119)]], [[(130, 179), (168, 183)]]), p((31, 128), (48, 137), (96, 156), [[(72, 138), (52, 119)]], [[(132, 170), (168, 183)]])]      # boca arriba, los talones en el suelo
G['curl'][1] = cambia(G['curl'][1], brazos=dos([(85, 84), (87, 68)]))
_a = G['flexiones']; G['flexiones-mano-alta'] = [cambia(o, brazos=[[(o['brazos'][0][0][0], o['brazos'][0][0][1] - 8), (140, 168)], [tuple(q) for q in o['brazos'][0]]]) for o in _a]
G['jalon-uno'] = [cambia(o, brazos=[o['brazos'][0], [(128, 114), (117, 134)]]) for o in G['jalon']]
G['rot-una'] = [cambia(o, brazos=[a, [(118, 84), (111, 106)]]) for o, a in zip(G['rot-externa'], ([(84, 82), (106, 88)], [(84, 82), (60, 84)]))]
G['ext-una'] = [cambia(o, brazos=[[(86, 82), (99, 104)], o['brazos'][0]]) for o in G['ext-cabeza']]; G['ext-polea-una'] = [cambia(o, brazos=[[(84, 82), (99, 104)], o['brazos'][0]]) for o in G['ext-polea']]
G['fondos-sillas'] = [p((100, 53), (100, 71), (100, 123), dos([(62, 80), (70, 98)]), dos([(90, 160), (93, 170)]), True), p((100, 29), (100, 47), (100, 99), dos([(72, 72), (70, 98)]), dos([(90, 137), (93, 158)]), True)]
G['plancha-lateral'] = [cambia(o, brazos=[[(70, 181), (50, 183)], o['brazos'][1]], piernas=[[o['piernas'][0][0], (162, 180)]]) for o in G['plancha-lateral']]
G['arana'] = [cambia(G['y-inclinado'][0], brazos=[[(131, 114), b]]) for b in ((133, 139), (149, 97))]
_a = p((138, 44), (132, 61), (114, 110), [[(100, 82), (92, 108)], [(150, 88), (128, 96)]], [[(94, 144), (80, 185)], [(110, 146), (96, 185)]], True); G['lateral-inclinado'] = [_a, cambia(_a, brazos=[[(90, 57), (66, 44)], _a['brazos'][1]])]
for _n in G: G[_n] = [{**_o, 'n': _n} for _o in G[_n]]
_O = {}
for _l in open(f'{D}/gym.txt'):
    if '|' in _l and _l[0] != '#': _a = [x.strip() for x in _l.split('|')]; _O[_a[0]] = _a[1:]                # ejercicio: [postura, qué se ve, 'casa' o 'gym']
for _k, _v in _O.items():
    if _v[0] == 'elev-piernas' and ('banco' in _k or _k == 'dragon-flag-progresion'): _v[0] = 'elev-piernas-banco'
EJ = _O; TX = {}
for _l in open(f'{D}/posturas.txt'):
    if '|' in _l and _l[0] != '#': _a = [x.strip() for x in _l.split('|')]; TX[_a[0]] = _a[1:]
def texto(ej, t):
    """Lo que hace el cuerpo en ese momento, sin el material de las manos (se añade después, en 3D, pegado a ellas)."""
    n = EJ[ej][0]; b = n.endswith('-banco') and n != 'fondos-banco'; v, a, z = TX[n[:-6] if b else n]; x = f'{v}, {a if t < 50 else z}'
    if b: x = x.replace('lying on back on a mat, knees bent', 'lying flat on back on a gym bench, face up').replace('lying on back,', 'lying flat on back on a gym bench, face up,')
    if 'silla' in ej or 'sofa' in ej or (EJ[ej][2] == 'casa' and n in ('fondos-banco', 'curl-concentrado', 'curl-inclinado')): x = x.replace('a bench', 'a wooden chair')
    if 'mesa' in ej: x = x.replace('a low bar', 'the edge of a sturdy wooden table').replace('the low bar', 'the table')
    if ej == 'fondos-entre-dos-sillas': x = x.replace('parallel bars', 'two sturdy chairs')
    return x
def material(ej):
    """Qué lleva en las manos (o qué tira de ellas): se dibuja aparte y nunca cambia de forma a mitad del ejercicio."""
    n, _, l = EJ[ej]; f = bool(G[n][0].get('frente')); v = ' ' + ej.replace('-', ' ') + ' '
    if ej in ('remo-en-t', 'remo-en-punta-con-barra'): return 'landmine'
    if ej == 'extension-a-una-mano-con-botella': return 'botella'
    if ej in ('curl-con-agarre-cruzado', 'curl-inclinado-sentado-en-silla'): return 'botella'
    if 'botella' in v: return 'botella' if 'una mano' not in v else 'botella-una'
    if 'garrafa' in v: return 'garrafa'
    if 'mochila' in v: return 'mochilas' if 'mochilas' in v else 'mochila'
    if ' banda' in v: return 'banda'
    if 'toalla' in v: return 'toalla'
    if 'balon' in v: return 'balon'
    if ej == 'rueda-abdominal': return 'rueda'
    if ' disco ' in v: return 'disco'
    if 'polea' in v or ej in ('pallof-press', 'jalon-al-pecho', 'jalon-con-agarre-cerrado', 'jalon-con-agarre-supino'): return 'jalon' if n in ('jalon', 'jalon-uno') else 'polea'
    if 'lastre' in v or 'lastrada' in v: return {'flexiones': 'disco-espalda', 'plancha': 'disco-espalda', 'dominada': 'disco-cintura', 'fondos': 'disco-cintura', 'fondos-banco': 'disco-regazo', 'bicicleta': 'disco'}.get(n, '')
    if ' barra z ' in v or ej == 'curl-21': return 'barra-z'
    if ej == 'hip-thrust-con-barra': return 'barra-cadera'
    if n in ('sentadilla-barra', 'frontal'): return 'barra-hombros'
    if ' barra ' in v or ej in ('press-en-smith', 'press-declinado', 'press-cerrado', 'jm-press', 'remo-pendlay', 'remo-en-t', 'peso-muerto', 'peso-muerto-convencional', 'curl-con-agarre-inverso'): return 'barra'
    if 'sentadilla goblet' in v or ej in ('sentadilla-con-mancuerna', 'extension-sobre-la-cabeza-con-mancuerna', 'pullover-con-mancuerna'): return 'mancuerna-vertical'
    if 'mancuerna' in v or ej in ('press-arnold', 'press-de-hombros', 'push-press', 'curl-zottman', 'curl-concentrado', 'curl-de-biceps', 'peso-muerto-rumano', 'press-con-agarre-neutro', 'aperturas-inclinadas', 'elevaciones-laterales-inclinado', 'y-raise-en-banco-inclinado', 'curl-arana', 'plancha-con-arrastre'): return 'mancuerna'
    if ej == 'elevacion-de-talones-sentado': return 'disco-regazo'
    return ''
# Seis gimnasios y seis rincones para entrenar en casa: cada profesor, los suyos
LUGARES = {
 'lia': ('bright boutique gym with big windows and plants', 'sunny living room with a big window and plants'),
 'awa': ('rooftop open air gym, city skyline, golden hour', 'colorful patio with clay walls and cactus'),
 'kofi': ('industrial loft gym, brick walls, warm lamps', 'wooden terrace facing the sea, morning sun'),
 'hugo': ('alpine gym, wood beams, snowy mountains outside', 'cozy cabin living room, wood walls'),
 'wei': ('modern dark gym, neon teal lights, mirrors', 'minimal apartment, city at dusk outside'),
 'freya': ('glass greenhouse gym among ferns, soft daylight', 'garden lawn with flowers, spring morning')}
ROPA = dict(lia='coral t-shirt and long black leggings', awa='yellow t-shirt and long purple leggings', kofi='red t-shirt and long black joggers', hugo='grey t-shirt and long navy joggers', wei='black t-shirt and long teal joggers', freya='mint green t-shirt and long plum leggings')
PROFES = list(LUGARES)
def postura(ej):
    """La pareja de posturas del ejercicio; en casa puede tener su propia versión (sin máquina)."""
    n = EJ[ej][0]; return G[n + '-en-casa'] if EJ[ej][2] == 'casa' and n + '-en-casa' in G else G[n]
def reparte():
    """{ejercicio: profesor}. Dentro de cada grupo de movimiento van rotando: dos ejercicios parecidos nunca los hace la misma persona."""
    out, n = {}, 0
    for k in EJ: out[k] = os.environ.get('PROFE') or PROFES[n % 6]; n += 1
    return out
def grupos():
    """[(profesor, lugar, [ejercicio…])] con lo que falta según hechas.txt."""
    h = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set(); R = reparte(); out = {}
    for k, (_, _, l) in EJ.items():
        if any(f'gym-{k}_{t}' not in h for t in (0, 25, 50, 75, 100)): out.setdefault((R[k], l), []).append(k)
    return [(q, l, v) for (q, l), v in out.items()]
# ---------- anatomía: huesos con medidas humanas (altura 160 en el dibujo); de frente un hueso puede verse más corto, nunca más largo
BRAZO, ANTE, MUSLO, PIERNA = 27.5, 25., 39., 38.
APOYA = {'flexiones', 'flexiones-rodillas', 'flexiones-inclinadas', 'flexiones-declinadas', 'flexion-pared', 'pike', 'pica-alta', 'escaladores', 'escalador-suspension', 'suspension', 'oso', 'bird-dog', 'gato-vaca', 'patada-gluteo', 'fondos-suelo', 'fondos-banco', 'fondos-pies-altos', 'remo-invertido', 'remo-puerta', 'toques-hombro', 'arrastre', 'pistol', 'flexiones-mano-alta'}      # manos quietas en el suelo, la silla o la barra
CUELGA = {'dominada', 'colgado', 'colgado-recto', 'fondos', 'fondos-asistidos', 'fondos-sillas'}; CODO = {'plancha', 'plancha-lateral', 'plancha-rodillas', 'plancha-pierna'}
FONDO = {'face-pull', 'aperturas', 'aperturas-banco', 'pajaros', 'crunch', 'bicicleta', 'crunch-declinado', 'crunch-maquina', 'sentadilla-barra', 'frontal', 'buenos-dias', 'plancha', 'plancha-lateral', 'superman', 'superman-alterno'}      # de perfil, pero con los codos hacia quien mira
ESTIRA = {'elev-frontal', 'elev-lateral', 'circulos', 'sentadilla', 'peso-muerto', 'pullover-polea'}; RODILLA = {'flexiones-rodillas', 'rueda'}                     # brazos siempre rectos · rodillas en el suelo
def _rumbo(a, b): d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6; return (b[0] - a[0]) / d, (b[1] - a[1]) / d, d
def _codo(h, c, m, a, b, plano):
    """La articulación de en medio con h y m fijos: huesos a y b enteros (de perfil) o lo más cerca posible de donde estaba (de frente)."""
    ux, uy, d = _rumbo(h, m); d = min(d, a + b - .01); d = max(d, abs(a - b) + .01); x = (a * a - b * b + d * d) / (2 * d); y = math.sqrt(max(0, a * a - x * x)); lado = 1 if (c[0] - h[0]) * -uy + (c[1] - h[1]) * ux >= 0 else -1
    if not plano:
        q = [c[0], c[1]]
        for _ in range(40):
            for o, r in ((h, a), (m, b)):
                vx, vy, l = _rumbo(o, q)
                if l > r: q = [o[0] + vx * r, o[1] + vy * r]
        return q
    return [h[0] + ux * x - uy * y * lado, h[1] + uy * x + ux * y * lado]
def anatomia(k, n, f):
    for a, b, m in E17[0]:                                                                    # el hombro sube con el brazo
        ux, uy, _ = _rumbo(k[a], k[b]); cx, cy, _ = _rumbo(k[11 if a == 5 else 12], k[a]); s = max(0, ux * cx + uy * cy); k[a][0] += cx * 6.5 * s + ((k[11 if a == 5 else 12][0] - k[a][0]) * .22 * s if f else 0); k[a][1] += cy * 6.5 * s
    if n in CODO: return k
    plano = not f and n not in FONDO; recto = lambda q, a, b, c: (lambda u, v: u[0] * v[0] + u[1] * v[1] > .93)(_rumbo(q[a], q[b]), _rumbo(q[b], q[c]))
    for lado, (a, b, m) in enumerate(E17[0]):
        ux, uy, d = _rumbo(k[a], k[m]); L = BRAZO + ANTE; R = n in ESTIRA and (plano or d > .8 * L) or recto(k, a, b, m) and (plano or (f and d > .8 * L))
        if n in APOYA or n in CUELGA:
            if d > L * .985 or R:
                e = (L * .985 - d); dx, dy = -ux * e, -uy * e; cabeza = (0, 1, 2, 3, 4) if lado == 0 or not f else ()
                for i in {a, *cabeza}: k[i][0] += dx; k[i][1] += dy
                w = 1. if n in CUELGA else .45
                for i in (11 + lado, *((13 + lado, 15 + lado) if n in CUELGA else ())): k[i][0] += dx * w; k[i][1] += dy * w
        elif R or d > L * .985: k[m][0], k[m][1] = k[a][0] + ux * L * .985, k[a][1] + uy * L * .985
        k[b][0], k[b][1] = _codo(k[a], k[b], k[m], BRAZO, ANTE, plano)
    for a, b, m in E17[1]:
        ux, uy, d = _rumbo(k[a], k[m]); L = MUSLO + PIERNA; suelo = k[m][1] > 172; R = recto(k, a, b, m)
        if n in RODILLA:
            vx, vy, _ = _rumbo(k[b], k[m]); y = 179; k[b][0], k[b][1] = k[a][0] - math.sqrt(max(0, MUSLO ** 2 - (y - k[a][1]) ** 2)), y; k[m][0], k[m][1] = k[b][0] + vx * PIERNA, min(182, y + vy * PIERNA); continue
        if not f and R and (not suelo or abs(ux) > .7) or d > L * .99: r = L * .985; k[m][0], k[m][1] = (k[a][0] + (1 if ux >= 0 else -1) * math.sqrt(max(0, r * r - (k[m][1] - k[a][1]) ** 2)), k[m][1]) if suelo else (k[a][0] + ux * r, k[a][1] + uy * r)
        if R and not f: q = MUSLO / L; k[b][0], k[b][1] = k[a][0] + (k[m][0] - k[a][0]) * q + (1.2 if abs(ux) < .5 else 0), k[a][1] + (k[m][1] - k[a][1]) * q; continue      # de pie la pierna va recta
        k[b][0], k[b][1] = _codo(k[a], k[b], k[m], MUSLO, PIERNA, not f)
    return k
# ---------- esqueleto de 17 puntos en un lienzo de 480
E17 = [(5, 7, 9), (6, 8, 10)], [(11, 13, 15), (12, 14, 16)]
def puntos(o, hombre):
    """De la postura en palitos a las 17 articulaciones, con hombros y caderas de adulto."""
    f = o.get('frente'); c, n, h = o['cabeza'], o['cuello'], o['cadera']; k = [[0., 0., 0.] for _ in range(17)]
    lu = math.hypot(c[0] - n[0], c[1] - n[1]) or 1; u = ((c[0] - n[0]) / lu, (c[1] - n[1]) / lu); w = (-u[1], u[0])      # hacia arriba y hacia donde mira
    pt = lambda a, b: [c[0] + u[0] * b + w[0] * a, c[1] + u[1] * b + w[1] * a, 1.]
    t = (n[0] - h[0], n[1] - h[1]); lt = math.hypot(*t) or 1; t = (t[0] / lt, t[1] / lt); d = (-t[1], t[0]) if f else (0, 0)
    if f: k[0], k[1], k[2], k[3], k[4] = pt(0, -1), pt(3.6, 2.5), pt(-3.6, 2.5), pt(7, 1), pt(-7, 1)
    else: k[0], k[1], k[3] = pt(8.5, -1), pt(6.5, 2.5), pt(-1, 1)
    sh, ca = ((19 if hombre else 15), (8.5 if hombre else 9)) if f else (0, 0)
    br, pi = list(o['brazos']), list(o['piernas'])
    if f: br.sort(key=lambda b: -b[0][0] - b[1][0]); pi.sort(key=lambda b: -b[0][0] - b[1][0])                       # su izquierda queda a la derecha de la imagen
    base = [n[0] - t[0] * 3, n[1] - t[1] * 3]
    for i in (0, 1):
        s = 1 if i == 0 else -1; e = 0 if f or len(br) > 1 else (1.5 if i else -1.5); g = 0 if f or len(pi) > 1 else (1.5 if i else -1.5)
        a, b, m = E17[0][i]; r = br[min(i, len(br) - 1)]; k[a] = [base[0] + d[0] * sh * s + e, base[1] + d[1] * sh * s, 1.]; ab = sh * .35 * s if f else 0
        k[b] = [r[0][0] + d[0] * ab * 1. + e, r[0][1], 1.]; k[m] = [r[1][0] + d[0] * ab * .6 + e, r[1][1], 1.]
        a, b, m = E17[1][i]; r = pi[min(i, len(pi) - 1)]; k[a] = [h[0] + d[0] * ca * s + g, h[1] + d[1] * ca * s, 1.]; k[b] = [r[0][0] + g, r[0][1], 1.]; k[m] = [r[1][0] + g, r[1][1] - (3 if r[1][1] > 176 else 0), 1.]
    return anatomia(k, o['n'], f)
# ---------- apoyos: dónde está el suelo y a qué altura queda cada articulación cuando se apoya en él
SUELO = 189.4; PIE = {'plano': 7.5, 'arriba': 5., 'empeine': 5., 'puntas': 13.}; EMPEINE = {'bird-dog', 'gato-vaca', 'patada-gluteo', 'rueda', 'flexiones-rodillas', 'plancha-rodillas', 'superman', 'superman-alterno'}; PUNTAS = {'oso', 'escaladores', 'y-inclinado', 'arana', 'flexiones-inclinadas'}
def pie(k, i, n, suelo=SUELO, z=1., margen=12.):
    """Cómo toca el suelo este pie: planta plana, talón con la punta arriba, empeine, dedos (plancha) o puntillas. None: está en el aire."""
    if n in CUELGA or n in ('hiperextension', 'prensa') or k[i][1] < suelo - 22 * z: return None
    if n in ('talones', 'talones-sentado', 'talon-una') and k[i][1] < suelo - 10.5 * z: return 'puntillas' if k[i][0] > k[i - 2][0] - 10 * z else None
    ux, uy, _ = _rumbo(k[i - 2], k[i]); mx, my = k[0][0] - k[3][0], k[0][1] - k[3][1]; l = math.hypot(mx, my) or 1; mx /= l; my /= l
    t = 'arriba' if n == 'remo-invertido' else 'puntas' if n in PUNTAS else 'plano' if uy > .5 or n == 'hack' else 'arriba' if my < -.5 or (my < .5 and ux * mx > 0) else 'empeine' if n in EMPEINE else 'puntas'
    return t if k[i][1] > suelo - (PIE[t] + margen) * z else None
def apoya(k, ej):
    """Lo que está casi en el suelo se apoya de verdad en él; nada lo atraviesa."""
    n = EJ[ej][0]; f = postura(ej)[0].get('frente')
    if n in CUELGA: return k
    def baja(i, h, m=7.):
        if k[i][1] > SUELO - h - m: k[i][1] = SUELO - h
    for i in (15, 16):
        t = 'plano' if f and k[i][1] > 176 else None if f else pie(k, i, n, margen=8.)
        if t in PIE: baja(i, PIE[t], 9.)
    if f: return k
    for i in (13, 14): baja(i, 6.5)
    for i in (5, 6, 11, 12): baja(i, 10.)
    for i in (7, 8): baja(i, 5., 5.)
    if not material(ej) or n in APOYA or n == 'rueda':
        for i in (9, 10): baja(i, 9. if material(ej) == 'rueda' else 4.5)
    c = sum(k[i][1] for i in (0, 1, 3)) / 3; d = SUELO - 11.5 - c
    if d < 7:
        for i in range(5): k[i][1] += d
    return k
def _gira(a, b, t):
    """A medio camino: el tronco en línea recta; brazos y piernas giran, así no encogen."""
    k = [[a[i][0] * (1 - t) + b[i][0] * t, a[i][1] * (1 - t) + b[i][1] * t, min(a[i][2], b[i][2])] for i in range(17)]
    for c in (*E17[0], *E17[1]):
        for q, h in zip(c, c[1:]):
            u, v = [a[h][j] - a[q][j] for j in (0, 1)], [b[h][j] - b[q][j] for j in (0, 1)]; l = math.hypot(*u) * (1 - t) + math.hypot(*v) * t; x, y = math.atan2(u[1], u[0]), math.atan2(v[1], v[0]); r = (y - x + math.pi) % (2 * math.pi) - math.pi
            k[h][0], k[h][1] = k[q][0] + l * math.cos(x + r * t), k[q][1] + l * math.sin(x + r * t)
    fijos = [i for i in (15, 16, 9, 10) if math.hypot(a[i][0] - b[i][0], a[i][1] - b[i][1]) < 8]                       # lo que se apoya no se desliza: el cuerpo se mueve alrededor
    if fijos:
        dx, dy = (sum((a[i][j] * (1 - t) + b[i][j] * t) - k[i][j] for i in fijos) / len(fijos) for j in (0, 1)); k = [[x + dx, y + dy, z] for x, y, z in k]
    return k
JUNTAS = {'landmine', 'mancuerna-vertical', 'mochila', 'garrafa', 'balon', 'disco', 'rueda', 'polea', 'toalla', 'botella-una'}      # una sola cosa cogida con las dos manos
BR = {5: (3, -1), 7: (4, -1.5), 9: (5.5, -3), 6: (-3, 0), 8: (-4, 0), 10: (-5.5, 0)}; PI = {11: (3, -1), 13: (5.5, -2.5), 15: (7.5, -4), 12: (-3, 0), 14: (-5.5, 0), 16: (-7.5, 0)}
def fondo(ej):
    """De perfil se ven los dos lados del cuerpo: cuánto se adelanta y sube cada articulación del lado de allá (izquierdo) y cuánto se atrasa la de acá."""
    P = postura(ej); A = P[0]; d = {}; una = lambda c: all(len(o[c]) < 2 or all(math.hypot(a[0] - b[0], a[1] - b[1]) < 14 for a, b in zip(*o[c][:2])) for o in P)      # las dos piernas (o brazos) van juntas todo el ejercicio
    if A.get('frente'): return d
    ma = 1.5 if material(ej) in JUNTAS or A['n'] in ('pallof', 'russian', 'goblet') else 5.5
    if una('brazos'): d.update({5: (3, -1), 7: ((3 + ma) / 2, -1.5), 9: (ma, -ma * .55), 6: (-3, 0), 8: (-(3 + ma) / 2, 0), 10: (-ma, 0)})
    if A['n'] == 'flexion-pared': d.update({7: (3, -2), 9: (1, -3.5), 8: (-3, 0), 10: (-1, 0)})                      # las dos palmas en la misma pared
    if una('piernas'): d.update(PI)
    return d
def esqueleto(ej, t, hombre, lado=480):
    """Las articulaciones del ejercicio en el momento t (0 a 100), centradas en el lienzo con el mismo encuadre para todo el movimiento."""
    A, B = (puntos(o, hombre) for o in postura(ej)); T = [q for k in (A, B) for q in k if q[2]]; x0, x1, y0, y1 = min(q[0] for q in T), max(q[0] for q in T), min(q[1] for q in T), max(q[1] for q in T)
    z = min(2.25, 340 / max(1, y1 - y0), (340 if ej.startswith(('superman', 'hollow')) else 372) / max(1, x1 - x0)); cx = (x0 + x1) / 2; s = lado * .86; A, B = apoya(A, ej), apoya(B, ej); k = A if t == 0 else B if t == 100 else _gira(A, B, t / 100)
    if 0 < t < 100:                                                                                                  # nada atraviesa el suelo a medio camino
        for (a, b, m), l1, l2 in [(c, BRAZO, ANTE) for c in E17[0]] + [(c, MUSLO, PIERNA) for c in E17[1]]:
            if k[m][1] > 185: k[m][1] = 184.9; k[b][0], k[b][1] = _codo(k[a], k[b], k[m], l1, l2, False)
            k[b][1] = min(k[b][1], 183)
    D = fondo(ej)
    for i in D:
        if i % 2: k[i][:2] = k[i + 1][:2] = [(k[i][0] + k[i + 1][0]) / 2, max(k[i][1], k[i + 1][1])]
    if not postura(ej)[0].get('frente'):                                                                             # zancadas y subidas: cuando los pies se juntan, también se distinguen los dos
        for (a, b), F in (((9, 10), BR), ((15, 16), PI)):
            w = max(0, 1 - math.hypot(k[a][0] - k[b][0], k[a][1] - k[b][1]) / 18) if a not in D else 0
            if w: D = {**D, **{i: (x * w, y * w) for i, (x, y) in F.items()}}
    for i, (dx, dy) in D.items(): k[i][0] += dx; k[i][1] += dy
    return [[(q[0] - cx) * z + lado / 2, s - (185 - q[1]) * z, q[2]] for q in k]
if __name__ == '__main__':
    if sys.argv[1] == 'hoja':
        import cv2, numpy as np; os.environ.setdefault('HILOS', '1'); import pose
        F = []
        for e in dict.fromkeys(v[0] for v in EJ.values()):
            ej = next(k for k, v in EJ.items() if v[0] == e)
            for t in (0, 50, 100): c = pose.dibuja(pose.op(np.array(esqueleto(ej, t, True))), 170, 170 / 480, um=.02); cv2.putText(c, e if t == 0 else str(t), (3, 12), 0, .36, (255, 255, 255), 1); F.append(c)
        n = 15; F += [np.zeros((170, 170, 3), np.uint8)] * (-len(F) % n); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(F[i:i + n]) for i in range(0, len(F), n)])[..., ::-1])
    else: print(sum(len(v) for _, _, v in grupos()) * 5)
