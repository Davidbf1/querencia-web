# Todas las posturas de yoga de la app (coordenadas de guia.ts / yoga-clases.ts / ejercicio.ts) en el mismo esqueleto.
import re, json, math, sys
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
YOGA = [n for n in M.POS if not n.startswith('_')]
if __name__ == '__main__':
    from PIL import Image
    ns = sorted(YOGA); cols = 9; c = Image.new('RGB', (cols * 160, ((len(ns) + cols - 1) // cols) * 160), 'white')
    for i, n in enumerate(ns):
        c.paste(M.dibuja(M.POS[n], M.PERS['awa'], 0, 'awa').resize((160, 160)), ((i % cols) * 160, (i // cols) * 160))
    c.save('/home/user/dibujo/med/yoga.png'); print(len(ns), ns)
    print('faltan', sorted(set(open('/dev/stdin').read().split()) - set(YOGA)))
