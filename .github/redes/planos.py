"""La lista de planos animados que necesitan unos vídeos (redes/planos.json), para anima.yml.   python3 .github/redes/planos.py <id> [<id> …]     (desde la raíz, con voces-nuevas, voces-frases y redes3d descargadas)
La duración sale de la voz ya grabada: en TikTok el plano va casi a velocidad real y en los largos hasta 1,9 veces más despacio (menos fotogramas que calcular; los de en medio los pone RIFE en el montaje). Lo que pasa de cinco segundos se hace en trozos seguidos."""
import json, math, os, re, subprocess, sys
A = os.path.dirname(os.path.abspath(__file__)); R = subprocess.run; COLA = ' 3D animated feature film. The camera stays completely still. Smooth, slow, natural continuous motion, everything stays sharp and keeps its shape.'
SOLO = 'A person appears. A hand, fingers or an arm reaches into the picture. New objects, animals or characters appear from the edge. Powder pours, sparks burst, an explosion. Text, letters.'
TERRENO = ' The mountains, hills, ground, rocks and buildings bend, ripple, stretch or melt like waves; the landscape warps and changes shape.'   # el paisaje es firme: se mueven el aire, el agua, la hierba, las nubes y el fuego
GENTE = 'Extra hands, extra fingers, fused fingers, an extra arm, another person appears, a deformed body. New objects appear from the edge. Sparks burst, an explosion. Text, letters.'
lee = lambda f: json.load(open(f'{A}/{f}')); G = {g['id']: g for g in lee('guiones.json')}; I = {j['n']: j for j in lee('../klein/listas/redes.json')}; M = dict(l.rstrip('\n').split(' | ', 1) for l in open(f'{A}/movimiento.txt') if ' | ' in l and l[0] != '#')
def dura(f):
    for r in ('voces-nuevas', 'voces-frases'):
        b = R(['git', 'show', f'origin/{r}:{f}'], capture_output=True).stdout
        if b: i = b.rfind(b'OggS'); return int.from_bytes(b[i + 6:i + 14], 'little') / 48000
def lamina(e): t = I[e['imagen']]['texto'].split(', ', 1)[1]; return t.split('. Vertical composition')[0].split('. Wide horizontal')[0]
hay = {x.rsplit('/', 1)[-1][:-5] for x in R(['git', 'ls-tree', '-r', '--name-only', 'origin/redes3d'], capture_output=True, text=True).stdout.split()}; sal = []; falta = {}
for i in sys.argv[1:]:
    g = G[i]; F = g.get('formato'); L, P = F == 'largo', F == 'rapido'; lento = 1.9 if L else 1.35 if P else 1.65; pausa = .14 if P else .42; n = len(g['escenas']); D = [dura(f"{g['quien']}/{e['voz']}.ogg") for e in g['escenas']]
    if L and all(D): hab = sum(D); fijo = 14.5 + n * .5 + .9 * sum('capitulo' in e for e in g['escenas'][1:]) + sum(e.get('pausa', 0) for e in g['escenas']); r = max(.94, min(1, hab / (612 - fijo))); D = [d / r for d in D]; pausa = .5 + max(0, 612 - fijo - hab / r) / n
    for k, (e, d) in enumerate(zip(g['escenas'], D)):
        if e['imagen'] not in hay or not d: falta.setdefault(i, []).append(e['imagen']); continue
        s = d / (1.06 if P else 1) + pausa + e.get('pausa', 0) + (.9 if L else 0) + (0 if k < n - 1 else 14 if L else 1.8 if P else 2.9) + .15; c = max(49, math.ceil(s / lento * 24)); p = math.ceil(c / 97); c = math.ceil(c / p / 4) * 4 + 1
        sal.append(dict(n=e['imagen'], im=f"redes3d/{e['imagen']}.webp", orden=M.get(e['imagen'], lamina(e)[0].upper() + lamina(e)[1:] + '. The scene is alive with gentle natural motion: light, air, water, leaves and fabric move.') + COLA, w=1248 if L else 704, h=704 if L else 1248, cuadros=[c] * p, semilla=7, lejos=GENTE if re.search(r'\b(hands?|fingers?|person|people|man|woman|girl|boy|child|children|figure|friends?)\b', lamina(e)) else SOLO))
N = os.environ.get('SOLO'); sal = [x for x in sal if not N or x['n'] in N.split(',')]
if os.environ.get('NATURAL'):                                                                                                # solo los que el método ligero (viva.py) no sabe mover, y que aún no tienen plano
    v = open(f'{A}/viva.py').read(); ns = {'re': re}; exec(v[v.index('CLASES ='):v.index('RED = {}')], ns); ya = {x[:-4] for x in R(['git', 'ls-tree', '-r', '--name-only', 'origin/planos'], capture_output=True, text=True).stdout.split()}; sal = [x for x in sal if ns['natural'](M.get(x['n'], x['orden'])) and x['n'] not in ya]
E = [int(q) for q in os.environ.get('SEMILLAS', '').split(',') if q]
for x in sal: x['lejos'] += TERRENO
sal = [{**x, 'n': f"{x['n']}_s{q}", 'semilla': q} for q in E for x in sal] if E else sal                                      # varias tomas de cada plano, para elegir la buena a ojo (elige.py la deja en la rama planos)
json.dump(sal, open(f'{A}/{os.environ.get('LISTA', 'planos')}.json', 'w'), ensure_ascii=False, indent=0); print(len(sal), 'planos,', sum(sum(x['cuadros']) for x in sal), 'fotogramas; sin orden propia:', sum(re.sub('_s[0-9]+$', '', x['n']) not in M for x in sal), '; falta lámina o voz:', {k: len(v) for k, v in falta.items()})
