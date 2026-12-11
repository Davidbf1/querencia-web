# Vídeos dibujados (acuarela detallada) de yoga, gimnasio y meditación: la misma profesora moviéndose con fluidez.
# AnimateLCM (movimiento coherente) + ControlNet OpenPose: el esqueleto sale de nuestras posturas (videos.json, volcado desde
# src/domain/volcado-videos.test.ts) y se interpola por ÁNGULOS de cada articulación, así los brazos y piernas giran en arco
# como los de una persona, en vez de atravesar el cuerpo en línea recta. Todo gratis (CPU / GitHub Actions).
# Uso: python3 videos.py <trozo> <trozos> [--solo id ...]  → out/videos/<id>.mp4
#   Tipos de clip: «quieta-<forma>» (respirar en la postura, en bucle), «paso-<a>__<b>» (de una postura a otra),
#   «gym-<patrón>» (ida y vuelta de una repetición). Los lados contrarios («~») y el sentido inverso se sacan
#   después con ffmpeg (espejo y reversa), sin volver a generar.
import json, math, os, subprocess, sys, time, zlib
D = os.path.dirname(os.path.abspath(__file__))
DATOS = json.load(open(os.path.join(D, 'videos.json')))
FORMAS, GYM = DATOS['formas'], DATOS['gym']

# ---------- Lista de clips (determinista, igual en todos los trozos) ----------
def gira(x): return x[:-1] if x.endswith('~') else x + '~'
def norm(f): return f if FORMAS.get(f, {}).get('frente') or not f.endswith('~') else f[:-1]
def canon(a, b):
    """Par canónico: en orden; el otro sentido se saca dando la vuelta al vídeo en el tiempo. Nunca con espejo: al empalmar
    un clip reflejado con otro normal, la profesora se invierte (cambia de brazo, la trenza de lado)."""
    return tuple(sorted([norm(a), norm(b)]))
# Profesores dibujados: la de siempre ('', yoga y gimnasio) y otros que se generan después. La app elige el más parecido
# al personaje que haya escogido la persona (movil/src/components/video-dibujado.tsx).
PERSONAS = {
    '': ('the same serene woman in her thirties, long dark brown hair in a loose braid, warm olive skin, calm face with gentle expression', 'yoga gym', 'her'),
    'awa': ('the same serene woman in her thirties, deep dark brown skin, curly black hair tied up in a bun, calm face with gentle smile', 'yoga gym', 'her'),
    'wei': ('the same calm East Asian man in his thirties, short black hair, clean shaven, gentle expression', 'yoga gym', 'his'),
    'hugo': ('the same fit man in his thirties, fair skin, short blond hair, light stubble, friendly expression', 'yoga gym', 'his'),
    'kofi': ('the same fit man in his thirties, very dark brown skin, short black hair, short black beard, friendly expression', 'yoga gym', 'his'),
    'freya': ('the same fit woman in her thirties, fair skin with freckles, long red hair in a ponytail, friendly expression', 'yoga gym', 'her'),
    # Lía rehecha (más natural, como el resto): va a videos/lia/ y la app la usa en lugar de la de siempre al terminar.
    'lia': ('the same serene woman in her thirties, warm olive skin, long dark brown hair in a loose braid, calm face with gentle expression', 'yoga gym', 'her'),
}
ORDEN_PERSONAS = ['', 'awa', 'wei', 'hugo', 'kofi', 'freya']
PERSONA = os.environ.get('PERSONA', '')
# Por fases: primero el gimnasio de todos los profesores (lo que más se ve) y luego el yoga de todos.
TIPO = os.environ.get('TIPO') or 'gym'
FASES = [(p, 'gym') for p in ORDEN_PERSONAS] + [(p, 'yoga') for p in ORDEN_PERSONAS]
def clips():
    tipos = TIPO if TIPO in PERSONAS[PERSONA][1] else ''
    out = []
    for f in sorted(FORMAS):
        if norm(f) == f: out.append(('quieta', f))  # cada lado, dibujado de verdad
    pares = sorted({canon(*k.split('>')) for k in DATOS['pares']})
    out += [('paso', a, b) for a, b in pares]
    out += [('gym', g) for g in sorted(GYM)]
    out = [c for c in out if ('gym' if c[0] == 'gym' else 'yoga') in tipos]
    # Primero lo que más se ve: los ejercicios del gimnasio y entrenos, luego las posturas sentadas de las meditaciones,
    # luego el resto de posturas y al final los pasos de una a otra (mientras faltan, la app enseña la postura).
    orden = lambda c: (0 if c[0] == 'gym' else 1 if c[0] == 'quieta' and c[1].startswith('sentado') else 2 if c[0] == 'quieta' else 3)
    return sorted(out, key=orden)
def nombre(c): return {'quieta': lambda: 'quieta-' + c[1], 'paso': lambda: f'paso-{c[1]}__{c[2]}', 'gym': lambda: 'gym-' + c[1]}[c[0]]()

# ---------- Esqueleto OpenPose (perfil con un solo ojo/oreja; de frente con los dos) ----------
COL = [(255,0,0),(255,85,0),(255,170,0),(255,255,0),(170,255,0),(85,255,0),(0,255,0),(0,255,85),(0,255,170),(0,255,255),(0,170,255),(0,85,255),(0,0,255),(85,0,255),(170,0,255),(255,0,255),(255,0,170),(255,0,85)]
LIMBS = [(1,2),(1,5),(2,3),(3,4),(5,6),(6,7),(1,8),(8,9),(9,10),(1,11),(11,12),(12,13),(1,0),(0,14),(14,16),(0,15),(15,17)]
def dos(xs): return [xs[0], xs[0]] if len(xs) == 1 else xs
def puntos(p, S):
    if isinstance(p, list): return p  # ya calculado (calcado de un vídeo real, en píxeles)
    E = S / 512 * 2.3; O = (S - 200 * E) / 2
    T = lambda xy: (O + xy[0] * E, O + xy[1] * E)
    cab, cue, cad = p['cabeza'], p['cuello'], p['cadera']
    br, pi = dos(p['brazos']), dos(p['piernas'])
    k = [None] * 18
    # Cuánto mira a cámara (1 de frente, 0 de perfil; en las transiciones, un valor intermedio): hombros, caderas, ojos y
    # orejas giran poco a poco y a la vez que brazos y piernas, en vez de saltar de frente a perfil a mitad de camino.
    g = float(p.get('frente') or 0)
    dx = p.get('mira') or (1 if cab[0] >= cue[0] else -1)  # hacia dónde mira de perfil
    L = lambda f, s: (s[0] + (f[0] - s[0]) * g, s[1] + (f[1] - s[1]) * g)
    ojo, oreja, ojo2, oreja2 = (15, 16, 14, 17) if dx > 0 else (14, 17, 15, 16)
    fr = {0: (cab[0], cab[1] + 3), 14: (cab[0] - 4, cab[1] - 2), 15: (cab[0] + 4, cab[1] - 2), 16: (cab[0] - 9, cab[1]), 17: (cab[0] + 9, cab[1])}
    pe = {0: (cab[0] + 7 * dx, cab[1] + 2), ojo: (cab[0] + 4 * dx, cab[1] - 2), oreja: (cab[0] - 4 * dx, cab[1])}
    pe[ojo2], pe[oreja2] = pe[ojo], pe[oreja]  # el ojo y la oreja de detrás, escondidos tras los de delante
    for i in (0, ojo, oreja): k[i] = L(fr[i], pe[i])
    if g >= .4:
        for i in (ojo2, oreja2): k[i] = L(fr[i], pe[i])
    k[2] = L((cue[0] - 12, cue[1] + 4), (cue[0] - 2, cue[1] + 4)); k[5] = L((cue[0] + 12, cue[1] + 4), (cue[0] + 2, cue[1] + 4))
    k[8] = L((cad[0] - 8, cad[1]), (cad[0] - 2, cad[1])); k[11] = L((cad[0] + 8, cad[1]), (cad[0] + 2, cad[1]))
    k[1] = tuple(cue)
    k[3], k[4] = br[0][0], br[0][1]; k[6], k[7] = br[1][0], br[1][1]
    k[9], k[10] = pi[0][0], pi[0][1]; k[12], k[13] = pi[1][0], pi[1][1]
    return [T(x) if x else None for x in k]
def esqueleto(p, S):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (S, S), 'black'); d = ImageDraw.Draw(im); k = puntos(p, S); w = max(4, S // 64)
    for i, (a, b) in enumerate(LIMBS):
        if k[a] and k[b]: d.line([k[a], k[b]], fill=COL[i], width=w)
    for i, x in enumerate(k):
        if x: d.ellipse([x[0] - w * .6, x[1] - w * .6, x[0] + w * .6, x[1] + w * .6], fill=COL[i])
    return im

# ---------- Interpolación por ángulos (cadena cadera→cuello→cabeza, cuello→codo→mano, cadera→rodilla→pie) ----------
def polar(a, b): return math.atan2(b[1] - a[1], b[0] - a[0]), math.dist(a, b)
def giro(a0, a1, pref=0.0):
    """Cuánto gira un tramo. Si el giro es casi media vuelta (dos caminos posibles), sigue el sentido del tramo padre:
    así el antebrazo acompaña al brazo en vez de girar al revés y cruzarse por delante del cuerpo."""
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
    if abs(d) > 2.3 and pref and (d > 0) != (pref > 0): d -= math.copysign(2 * math.pi, d)
    return d
def cruza_cabeza(a0, d, h0, dh, n=24):
    """¿El brazo pasaría por encima de la cabeza hasta el otro lado? (de lado a lado por arriba: imposible sin arrancarlo).
    Mira el ángulo del brazo respecto a la dirección cuello→cabeza a lo largo del giro."""
    arriba = lambda h: abs((h + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < math.pi / 4
    if not (arriba(h0) and arriba(h0 + dh)): return False  # solo con el cuerpo erguido (en el perro la cabeza va entre los brazos)
    rel = lambda t: (a0 + d * t - (h0 + dh * t) + math.pi) % (2 * math.pi) - math.pi
    if abs(rel(0)) < .3: return False
    xs = [rel(k / n) for k in range(n + 1)]
    return any((x > 0) != (y > 0) and abs(x) < math.pi / 2 and abs(y) < math.pi / 2 for x, y in zip(xs, xs[1:]))
def miembro(o_t, oA, mA, oB, mB, ops, suelo, t, rodeo=False):
    """Un brazo o una pierna (origen→articulación→punta) de A a B. Prueba los caminos posibles y se queda con el más
    humano: que el codo o la rodilla no se cierre sobre sí mismo (el antebrazo o la espinilla atravesando el hueso de
    arriba), que nada se meta bajo el suelo y, a igualdad, el giro más corto. Si todos fallan, el miembro va en línea
    recta, acortándose como cuando gira hacia la cámara."""
    (a0, l0), (a1, l1) = polar(oA, mA[0]), polar(oB, mB[0])
    (f0, m0), (f1, m1) = polar(mA[0], mA[1]), polar(mB[0], mB[1])
    def camino(d, df):
        def f(s):
            o = o_t(s); g, l = a0 + d * s, l0 + (l1 - l0) * s
            j = [o[0] + math.cos(g) * l, o[1] + math.sin(g) * l]; gf, lf = f0 + df * s, m0 + (m1 - m0) * s
            return [j, [j[0] + math.cos(gf) * lf, j[1] + math.sin(gf) * lf]]
        return f
    def recto(s):
        o = o_t(s); L = lambda p, q, P, Q: [p[0] - P[0] + (q[0] - Q[0] - p[0] + P[0]) * s, p[1] - P[1] + (q[1] - Q[1] - p[1] + P[1]) * s]
        j = L(mA[0], mB[0], oA, oB); e = L(mA[1], mB[1], oA, oB)
        return [[o[0] + j[0], o[1] + j[1]], [o[0] + e[0], o[1] + e[1]]]
    ang = lambda o, j, e: angulo3(o, j, e)
    ext = min(ang(oA, *mA), ang(oB, *mB), 60) - 20
    def nota(f, giro_total, extra=0):
        S = [(o_t(k / 12), f(k / 12)) for k in range(13)]
        cierra = max(0, ext - min(ang(o, j, e) for o, (j, e) in S))
        hunde = max(max(0, j[1] - suelo, e[1] - suelo) for _, (j, e) in S)
        return cierra * 3 + hunde * 2 + giro_total * 8 + extra
    cands = []
    for d in ops:
        dfs = [giro(f0, f1, d)]
        if rodeo and (dfs[0] > 0) != (d > 0): dfs = [dfs[0] - math.copysign(2 * math.pi, dfs[0])]
        dfs.append(dfs[0] - math.copysign(2 * math.pi, dfs[0]))
        cands += [(nota(camino(d, df), abs(d) + abs(df) + (0 if k == 0 else 1)), camino(d, df)) for k, df in enumerate(dfs)]
    cands.append((nota(recto, 0, 60), recto))
    return min(cands, key=lambda c: c[0])[1](t)
def angulo3(a, b, c):
    v1, v2 = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
    n = math.hypot(*v1) * math.hypot(*v2)
    return math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / n)))) if n else 180
def mezcla(A, B, t, solo_tronco=False):
    def seg(o, pa, pb, qa, qb, pref=0.0):
        (ang0, l0), (ang1, l1) = polar(pa, qa), polar(pb, qb)
        d = giro(ang0, ang1, pref); g, l = ang0 + d * t, l0 + (l1 - l0) * t
        return [o[0] + math.cos(g) * l, o[1] + math.sin(g) * l], d
    cad = [A['cadera'][i] + (B['cadera'][i] - A['cadera'][i]) * t for i in range(2)]
    cue, dt = seg(cad, A['cadera'], B['cadera'], A['cuello'], B['cuello'])
    r = {'frente': giro_frente(A, B, t), 'mira': mira(A, B), 'cadera': cad, 'cuello': cue,
         'cabeza': seg(cue, A['cuello'], B['cuello'], A['cabeza'], B['cabeza'], dt)[0]}
    if solo_tronco: return r
    bA, bB, pA, pB = dos(A['brazos']), dos(B['brazos']), dos(A['piernas']), dos(B['piernas'])
    r['brazos'] = []
    suelo = max([A['cadera'][1], B['cadera'][1]] + [y for p in pA + pB + bA + bB for _, y in p]) + 1
    c_t = lambda s: [A['cadera'][k] + (B['cadera'][k] - A['cadera'][k]) * s for k in range(2)]
    o_t = lambda s: mezcla(A, B, s, solo_tronco=True)['cuello']
    hA, hB = polar(A['cuello'], A['cabeza'])[0], polar(B['cuello'], B['cabeza'])[0]
    dh = giro(hA, hB, dt)
    for i in range(2):
        (a0, l0), (a1, l1) = polar(A['cuello'], bA[i][0]), polar(B['cuello'], bB[i][0])
        d = giro(a0, a1)
        # De frente, un brazo que da casi media vuelta (de abajo a arriba o al revés) sube y baja por su propio lado,
        # nunca cruzando por delante del cuerpo al lado del otro brazo (el 0 está a la izquierda de la imagen). Si las dos
        # manos van juntas todo el rato (sujetando algo, como en el leñador), se mueven juntas.
        juntas = lambda P: math.dist(dos(P['brazos'])[0][1], dos(P['brazos'])[1][1]) < .4 * math.dist(P['cadera'], P['cuello'])
        if float(A.get('frente') or 0) >= .5 and float(B.get('frente') or 0) >= .5 and abs(d) > 1.6 and not (juntas(A) and juntas(B)):
            lado = math.pi if i == 0 else 0.0; alt = d - math.copysign(2 * math.pi, d)
            lejos = lambda dd: abs((a0 + dd / 2 - lado + math.pi) % (2 * math.pi) - math.pi)
            if lejos(alt) < lejos(d) - .3: d = alt
            r['brazos'].append(miembro(o_t, A['cuello'], bA[i], B['cuello'], bB[i], [d], suelo, t)); continue
        rodeo = cruza_cabeza(a0, d, hA, dh)
        # Por encima de la cabeza al otro lado no se puede: el brazo da la vuelta por abajo y por delante (y el antebrazo
        # gira en el mismo sentido, si no se dobla sobre la cara).
        # Casi media vuelta (dos caminos parecidos): nunca por encima de la cabeza si se puede ir por abajo y por delante.
        if not rodeo and abs(d) > 2.6:
            pasa = lambda dd: any(abs((a0 + dd * k / 12 - hA - dh * k / 12 + math.pi) % (2 * math.pi) - math.pi) < .35 for k in range(1, 12))
            alt = d - math.copysign(2 * math.pi, d)
            rodeo = pasa(d) and not pasa(alt)
        if rodeo: d -= math.copysign(2 * math.pi, d)
        r['brazos'].append(miembro(o_t, A['cuello'], bA[i], B['cuello'], bB[i], [d], suelo, t, rodeo))
    r['piernas'] = []
    for i in range(2):
        (a0, _), (a1, _) = polar(A['cadera'], pA[i][0]), polar(B['cadera'], pB[i][0])
        d = giro(a0, a1)
        ops = [d, d - math.copysign(2 * math.pi, d)] if abs(d) > 2.6 else [d]
        r['piernas'].append(miembro(c_t, A['cadera'], pA[i], B['cadera'], pB[i], ops, suelo, t))
    return r
def giro_frente(A, B, t):
    fa, fb = float(A.get('frente') or 0), float(B.get('frente') or 0)
    return fa + (fb - fa) * t
def mira(A, B):
    """Hacia dónde mira la postura de perfil (la de llegada si las dos lo son)."""
    for p in (B, A):
        if not p.get('frente'): return p.get('mira') or (1 if p['cabeza'][0] >= p['cuello'][0] else -1)
    return None
def lineal(A, B, t):
    """Punto a punto en línea recta: para doblarse hacia delante mirando a cámara (el tronco se acorta, no gira de lado)."""
    L = lambda a, b: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
    r = {'frente': giro_frente(A, B, t), 'mira': mira(A, B)}
    for k in ('cadera', 'cuello', 'cabeza'): r[k] = L(A[k], B[k])
    for k in ('brazos', 'piernas'): r[k] = [[L(a[0], b[0]), L(a[1], b[1])] for a, b in zip(dos(A[k]), dos(B[k]))]
    return r
def tronco(p): return polar(p['cadera'], p['cuello'])[0]
def brazos_arriba(p):
    """Los dos brazos apuntan hacia arriba (a menos de 50° de la vertical)."""
    return all(abs((polar(p['cuello'], b[1])[0] + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi) < .87 for b in dos(p['brazos']))
def arriba_de_frente(p):
    """La misma postura, de frente, con los dos brazos estirados sobre la cabeza (cada uno un poco hacia su lado)."""
    q = json.loads(json.dumps(p)); q['frente'] = 1.0; q.pop('mira', None)
    c = q['cuello']; br = dos(q['brazos']); out = []
    for i, b in enumerate(br):
        l1, l2 = math.dist(c, b[0]), math.dist(b[0], b[1]); a = -math.pi / 2 + (-.2 if i == 0 else .2)
        codo = [c[0] + math.cos(a) * l1, c[1] + math.sin(a) * l1]
        out.append([codo, [codo[0] + math.cos(a) * l2, codo[1] + math.sin(a) * l2]])
    q['brazos'] = out
    return q
def trayecto(A, B, t):
    """El camino de una postura a otra como lo haría una persona.
    - De frente y doblándose hacia delante (o volviendo): el tronco se acorta hacia la cámara, no gira de lado.
    - De boca abajo a boca arriba (la cabeza cambia de lado): primero se sienta y luego se tumba, nada de voltear el cuerpo
      en el aire ni de girar las piernas alrededor de la cadera."""
    d = giro(tronco(A), tronco(B))
    if A.get('frente') and B.get('frente') and abs(d) > 2.6: return lineal(A, B, t)
    # De pie a apoyarse en el suelo boca abajo (o al revés): se dobla hacia delante, apoya las manos y entonces baja;
    # nada de caer en bloque como un árbol.
    de_pie = lambda p: p['cadera'][1] <= 135 and abs(tronco(p) + math.pi / 2) < .5
    apoyo = lambda p: not p.get('frente') and p['cadera'][1] >= 124 and abs(tronco(p)) < .8 and p['cabeza'][0] > p['cadera'][0]
    for X, Y, s in ((A, B, t), (B, A, 1 - t)):
        if de_pie(X) and apoyo(Y):
            M = FORMAS['flexion-adelante']
            return mezcla(X, M, s * 2) if s < .5 else mezcla(M, Y, s * 2 - 1)
    # De frente con los brazos abiertos a perfil con los brazos arriba (o al revés): primero suben los dos brazos, cada uno
    # por su lado, hasta juntarse sobre la cabeza, y luego gira el cuerpo. Así ningún brazo cruza por encima de la cabeza
    # al otro lado ni se intercambian: el de delante y el de detrás se encuentran en el medio.
    for X, Y, s in ((A, B, t), (B, A, 1 - t)):
        if X.get('frente') and not Y.get('frente') and brazos_arriba(Y) and not brazos_arriba(X):
            M = arriba_de_frente(mezcla(X, Y, .5))
            return mezcla(X, M, s * 2) if s < .5 else mezcla(M, Y, s * 2 - 1)
    lado = lambda p: p['cabeza'][0] > p['cadera'][0]
    if not A.get('frente') and not B.get('frente') and lado(A) != lado(B) and abs(d) > 1.75:
        M = FORMAS['sentado']
        return mezcla(A, M, t * 2) if t < .5 else mezcla(M, B, t * 2 - 1)
    return mezcla(A, B, t)
def respira(p, k):
    """La misma postura con el pecho algo más abierto (k de 0 a 1): para el bucle de respirar en la postura."""
    q = json.loads(json.dumps(p))
    dy = -1.6 * k
    for c in ('cuello', 'cabeza'): q[c] = [q[c][0], q[c][1] + dy]
    q['brazos'] = [[[x, y + dy] for x, y in b] for b in dos(q['brazos'])]
    return q
suave = lambda t: t * t * (3 - 2 * t)
def curva(n, quieto=2):
    """0→1 con un par de fotogramas quietos en cada extremo: arrancar y llegar con calma, como una persona."""
    m = n - 2 * quieto
    return [0.0] * quieto + [suave(i / (m - 1)) for i in range(m)] + [1.0] * quieto

# ---------- Descripción de cada postura (guía al modelo, además del esqueleto) ----------
YOGA = {
  'montana': 'standing upright in mountain pose, arms relaxed by her sides', 'brazos-arriba': 'standing with both arms raised straight overhead, palms together',
  'flexion-adelante': 'standing forward fold, folding at the hips, hands towards the floor', 'media-flexion': 'standing half forward fold, flat back, hands on shins',
  'perro': 'downward facing dog pose, body in an inverted V shape, hips high, hands and feet on the mat', 'guerrero1': 'warrior one pose, front knee bent, arms raised overhead',
  'guerrero2': 'warrior two pose, wide stance, front knee bent, arms extended to the sides at shoulder height', 'guerrero3': 'warrior three pose, balancing on one leg, torso and back leg horizontal',
  'arbol': 'tree pose, standing on one leg, the other foot pressed against the inner thigh, hands together at the chest', 'arbol-arriba': 'tree pose, standing on one leg, foot on the inner thigh, arms raised overhead',
  'nino': "child's pose, kneeling, sitting back on her heels, forehead resting on the mat, arms stretched forward", 'cobra': 'cobra pose, lying on her belly, chest lifted, hands under the shoulders',
  'esfinge': 'sphinx pose, lying on her belly, propped up on her forearms', 'vaca': 'cow pose on hands and knees, belly dropping, chest and gaze lifted, back arched',
  'gato': 'cat pose on hands and knees, back rounded up towards the ceiling, chin tucked', 'cuadrupedia': 'on hands and knees, tabletop position, flat back',
  'puente': 'bridge pose, lying on her back, knees bent, hips lifted', 'triangulo': 'triangle pose, legs wide, one hand down to the shin, other arm reaching up',
  'lateral': 'standing side bend, one arm reaching overhead', 'silla': 'utkatasana, standing on her feet in a half squat, empty space under her hips, knees bent, arms raised', 'diosa': 'goddess pose, wide squat, knees bent outward',
  'pliegue-ancho': 'wide legged standing forward fold', 'zancada-baja': 'low lunge, back knee on the mat', 'zancada-arriba': 'low lunge with arms raised overhead',
  'plancha-alta': 'high plank pose, straight body, arms extended', 'plancha': 'forearm plank, straight body', 'mariposa': 'seated butterfly pose, soles of the feet together, knees open',
  'sentado': 'sitting cross-legged in meditation, straight back, hands resting on the knees', 'sentado-pecho': 'sitting cross-legged, one hand on her chest',
  'sentado-vientre': 'sitting cross-legged, hands on her belly', 'sentado-rezo': 'sitting cross-legged, hands together in prayer at the chest',
  'sentado-arriba': 'sitting cross-legged, arms raised overhead', 'sentado-rodillas': 'sitting cross-legged, hands on the knees', 'sentado-cuello-izq': 'sitting cross-legged, head tilted gently to one side',
  'sentado-cuello-der': 'sitting cross-legged, head tilted gently to the other side', 'cuello-izq': 'sitting, head tilted gently to one side', 'cuello-der': 'sitting, head tilted gently to the other side',
  'sentado-pliegue': 'seated forward fold, legs straight, reaching towards the feet', 'torsion-sentada': 'seated spinal twist', 'tumbado': 'lying on her back in relaxation, corpse pose, eyes closed',
  'tumbado-vientre': 'lying on her back, hands on her belly', 'rodillas-pecho': 'lying on her back hugging both knees to the chest', 'torsion-tumbado': 'lying on her back, knees dropped to one side in a gentle twist',
  'bebe-feliz': 'happy baby pose, lying on her back holding her feet, knees bent',
}
GYM_TXT = {k: k.replace('-', ' ') for k in GYM}
PESO = {'barra-alta': ', hanging from a pull-up bar'}
# Sin nada en las manos (ver material.EN_MANO): ni pesas ni máquinas, que aparecían y desaparecían. Solo el apoyo fijo.
MANOS_VACIAS = ', empty hands closed in loose fists'
SIN_PESAS = ', dumbbell, dumbbells, barbell, weights, weight plate, kettlebell, gym machine, cable machine, rope, handle, object in hands, holding an object'
APOYO = {'aperturas': 'lying on a flat gym bench', 'curl-concentrado': 'sitting on a gym bench', 'curl-predicador': 'sitting on a gym bench',
         'curl-fem': 'lying face down on a gym bench', 'ext-cuad': 'sitting on a gym bench', 'prensa': 'sitting on a gym bench',
         'pec-deck': 'sitting on a gym bench', 'jalon': 'sitting on a gym bench', 'press-banca': 'lying on a flat gym bench',
         'press-frances': 'lying on a flat gym bench', 'press-inclinado': 'lying on an incline gym bench', 'press-mancuernas': 'lying on a flat gym bench',
         'pullover': 'lying on a flat gym bench', 'remo': 'one knee on a gym bench', 'remo-sentado': 'sitting on the floor, legs extended', 'rueda': 'kneeling on a yoga mat'}
def equipo(ej, txt):
    """El texto del material sin nada que se lleve en la mano."""
    if not any(w in txt for w in ('dumbbell', 'barbell', 'machine', 'cable', 'handle', 'rope', 'wheel', 'band')): return txt
    return APOYO.get(ej, '')
# El texto va por trozos de 75 «tokens» (embeber) para que CLIP lo lea entero: ropa, postura y persona siempre iguales.
# Cara: ojos cerrados con calma en yoga y mirada baja en el gimnasio; los ojos abiertos dibujados daban «mal rollo».
CORTO = {'': 'woman with a long dark braid down her back, olive skin', 'awa': 'african woman in her thirties, very dark brown skin, curly black hair tied up in a bun',
         'wei': 'adult east asian man in his thirties, masculine face, broad shoulders, short black hair', 'hugo': 'muscular adult man in his thirties, masculine face, short blond hair, blond stubble beard',
         'kofi': 'muscular adult african man in his thirties, very dark brown skin, short black hair, short black beard', 'freya': 'woman in her thirties with bright red hair in a ponytail, freckles',
         'lia': 'woman in her thirties, warm olive skin, long dark brown hair in a loose braid'}
ROPA = 'white yoga pants' if PERSONAS[PERSONA][2] == 'his' else 'white leggings'
# Ropa y fondo con el estilo de la app: minimalista y algo futurista, en lavanda, rosa y morado.
TOP = 'wearing a sleek fitted white long-sleeved top with thin lavender trim, '
FONDO = 'plain very light lavender background, simple flat wash, clean empty space, clear dark ink outline around the whole body, body clearly separated from the background'
PRON = 'him' if PERSONAS[PERSONA][2] == 'his' else 'her'
CARA = 'calm' if PERSONAS[PERSONA][2] == 'his' else 'beautiful calm'
# Corto (cabe en un trozo de CLIP): lo primero, cuerpo entero y la postura; la cara sencilla y con los ojos cerrados.
CARA_SIMPLE = 'simple minimalist face drawn with few clean lines, closed eyes as two small calm curves, tiny nose, small soft closed-lip smile'
YOGA_P = ('full body wide shot, {d}, ' + CORTO[PERSONA] + ', ' + TOP + ROPA + ', ' + CARA_SIMPLE + ', '
          'on a thin lavender yoga mat, ' + FONDO)
GYM_P = ('full body wide shot, doing {d} exercise{w}, ' + CORTO[PERSONA] + ', ' + TOP +
         ('white jogger pants' if PERSONAS[PERSONA][2] == 'his' else 'white leggings') + ', white sneakers, ' + CARA_SIMPLE + ', ' + FONDO)
NEG = ('faded body, transparent body, ghostly, body blending into background, disappearing limbs, washed out figure, glowing circle behind, detailed face, realistic eyes, stick, cane, staff, pole, sword, brush, teenager, kid, young boy, schoolboy, photo, photograph, photorealistic, realistic, 3d, cgi, cinematic lighting, shiny skin, curtain, drapes, cape, shawl, wings, circle, halo, mandala, frame, border, green top, green shirt, teal top, blue top, room, window, curtain, plants, wall decoration, furniture, wooden floor, chair, stool, bench, seat, furniture, box, crate, cabinet, bare arms, sleeveless, short sleeves, third arm, flying hair, loose strands, floating objects, close-up, portrait, headshot, face only, cropped body, staring eyes, wide open eyes, creepy eyes, uncanny face, '
      'distorted face, asymmetric eyes, mole, blemish, skin marks, scar, mustache on woman, crop top, bare midriff, ornate patterns, 3d render, text, watermark, signature, extra limbs, extra arms, extra legs, extra fingers, missing limbs, deformed hands, bad anatomy, fused body, cropped, nsfw, nude, multiple people, flicker, blurry')
# Con material calcado de un vídeo real no se prohíben barras, bancos ni cajas (antes se borraban la barra y el banco).
NEG_CALCO = ', '.join(x for x in NEG.split(', ') if x not in ('stick', 'cane', 'staff', 'pole', 'chair', 'stool', 'bench', 'seat', 'furniture', 'box', 'crate', 'cabinet', 'floating objects'))
ESTILO = os.environ.get('ESTILO', 'detailed watercolor illustration, delicate ink outlines, soft watercolor washes, clean modern illustration style')
def embeber(pipe, texto, neg):
    """Texto y negativo en trozos de hasta 75 tokens, cortando entre frases y empezando cada trozo con el estilo (así
    ningún trozo empuja hacia la foto); se codifican por separado y se unen (CLIP solo lee 77 de una vez)."""
    import torch
    tok, enc = pipe.tokenizer, pipe.text_encoder
    largo = lambda t: len(tok(t, add_special_tokens=False).input_ids)
    def trozos(t, cab):
        out, cur = [], cab
        for f in [x.strip() for x in t.split(',') if x.strip()]:
            if cur != cab and largo(cur + ', ' + f) > 75: out.append(cur); cur = cab
            cur = cur + ', ' + f if cur else f
        return out + [cur]
    tp, tn = trozos(texto, ESTILO), trozos(neg, '')
    # Siempre 3 trozos (231 tokens): el pipeline une texto y negativo y deben medir lo mismo. Se rellena repitiendo el
    # texto desde el principio.
    n = 3; tp, tn = (tp * n)[:n], (tn * n)[:n]  # repetir un trozo entero no cambia lo que «lee» la atención
    def cod(ts):
        with torch.no_grad():
            return torch.cat([enc(tok(t, padding='max_length', max_length=77, truncation=True, return_tensors='pt').input_ids)[0] for t in ts], 1)
    return cod(tp), cod(tn)
def textos_largos(pipe):
    """Que el pipeline (también FreeNoise, que pasa los textos en listas) codifique los textos largos con embeber."""
    import torch
    orig = pipe.encode_prompt
    def encode_prompt(prompt=None, device=None, num_images_per_prompt=1, do_classifier_free_guidance=True, negative_prompt=None, *a, **k):
        ps = [prompt] if isinstance(prompt, str) else prompt
        if not ps or not all(isinstance(x, str) for x in ps) or k.get('prompt_embeds') is not None:
            return orig(prompt, device, num_images_per_prompt, do_classifier_free_guidance, negative_prompt, *a, **k)
        ns = [negative_prompt or ''] * len(ps) if not isinstance(negative_prompt, list) else negative_prompt
        pares = [embeber(pipe, x, y) for x, y in zip(ps, ns)]
        pe = torch.cat([x for x, _ in pares]).repeat_interleave(num_images_per_prompt, 0).to(device)
        ne = torch.cat([y for _, y in pares]).repeat_interleave(num_images_per_prompt, 0).to(device)
        return pe, (ne if do_classifier_free_guidance else None)
    pipe.encode_prompt = encode_prompt
def desc(f): return YOGA.get(f.rstrip('~'), f.rstrip('~').replace('-', ' ')).replace(' her ', f' {PERSONAS[PERSONA][2]} ')

# ---------- Revisión automática: ¿la persona dibujada está en la postura que toca? ----------
UMBRAL = float(os.environ.get('UMBRAL', 0.13))  # distancia media de las articulaciones (en fracción de la imagen); calibrado: bien ≈ 0.02–0.07
# Los fallidos se marcan con la versión del criterio: los que fallaron con el criterio anterior (más estricto) se vuelven a intentar.
CRITERIO = 'v6'
def leer_malos(f):
    return {l.split()[0] for l in open(f) if len(l.split()) > 1 and l.split()[1] == CRITERIO} if f and os.path.exists(f) else set()
def articulaciones(det, img, S):
    import numpy as np
    for r in det.detect_poses(np.array(img.convert('RGB').resize((S, S)))):
        return [None if q is None else (q.x, q.y) for q in r.body.keypoints]
    return None


def movimiento(det, fr, poses, S):
    """Cuánto se mueve de verdad respecto a lo que pide el esqueleto (1 = todo, 0 = nada).
    Sin esto pasaban vídeos en los que la persona se queda quieta: de pie, la postura «a» y la «b» se parecen
    tanto (solo cambian los brazos) que el parecido medio daba bien aunque no hiciera el ejercicio."""
    a = puntos(poses[0], S)
    m = max(range(len(poses)), key=lambda i: sum(math.dist(a[j], puntos(poses[i], S)[j]) for j in range(1, 14) if a[j] and puntos(poses[i], S)[j]))
    b = puntos(poses[m], S)
    mueven = [j for j in range(1, 14) if a[j] and b[j] and math.dist(a[j], b[j]) / S > 0.04]
    if not mueven: return 1.0
    ka, kb = articulaciones(det, fr[0], S), articulaciones(det, fr[m], S)
    if not ka or not kb: return 0.0
    hecho = pedido = 0.0
    for j in mueven:
        pedido += math.dist(a[j], b[j]) / S
        if ka[j] and kb[j]: hecho += min(math.dist(ka[j], kb[j]), math.dist(a[j], b[j]) / S)
    return hecho / pedido


def parecido(det, img, p, S):
    import numpy as np
    obj = puntos(p, S); mejor = 1.0
    for r in det.detect_poses(np.array(img.convert('RGB').resize((S, S)))):
        k = r.body.keypoints; ds = []; falta = 0
        for i in range(1, 14):
            if obj[i] is None: continue
            if k[i] is None: falta += 1; continue
            ds.append(math.dist((k[i].x, k[i].y), (obj[i][0] / S, obj[i][1] / S)))
        if ds and falta < 4: mejor = min(mejor, sum(ds) / len(ds) + 0.02 * falta)
    return mejor


# ---------- Retoque de caras: a cuerpo entero la cara ocupa pocos píxeles y sale deforme ----------
# Como el «detailer» de las imágenes, pero en vídeo: se recorta la cara de cada fotograma siguiendo la cabeza, se
# vuelve a dibujar ampliada (AnimateDiff vídeo a vídeo, todos los fotogramas a la vez para que no parpadee) y se pega
# con el borde difuminado.
# Boca: una sonrisa suave y cerrada (con «tiny mouth» salían bocas caídas o torcidas).
CARA_P = ('simple minimalist symmetrical face drawn with few clean ink lines, {ojos}, tiny nose, small soft closed-lip smile with corners slightly up, flat soft skin tone, ' )
CARA_NEG = ('deformed face, distorted face, asymmetric eyes, crossed eyes, extra eyes, mole, blemish, skin marks, scar, '
            'mustache, ugly, bad anatomy, blurry, photo, frown, sad face, downturned mouth, drooping mouth, crooked mouth, open mouth, teeth')
def centros_cara(det, frames, poses, S):
    """Centro y tamaño de la cara en cada fotograma: lo detectado (nariz, ojos, orejas) o, si no, el esqueleto guía."""
    import numpy as np
    cs, tams, vista, manos = [], [], [], []
    for im, p in zip(frames, poses):
        pts, tam, mm = None, None, []
        for r in det.detect_poses(np.array(im.convert('RGB').resize((S, S)))):
            k = r.body.keypoints
            cara = [k[i] for i in (0, 14, 15, 16, 17) if k[i] is not None]
            if k[0] is not None and len(cara) >= 3:
                pts = (sum(x.x for x in cara) / len(cara) * S, sum(x.y for x in cara) / len(cara) * S)
                if k[1] is not None: tam = 2.6 * math.dist((k[0].x * S, k[0].y * S), (k[1].x * S, k[1].y * S))
                mm = [(k[i].x * S, k[i].y * S) for i in (4, 7) if k[i] is not None]
                break
        vis = pts is not None
        if pts is None:
            q = puntos(p, S)
            if q[0] and q[1]: pts = q[0]; tam = 2.6 * math.dist(q[0], q[1])
            else: pts = (S / 2, S / 4); tam = None
        cs.append(pts); tams.append(tam); vista.append(vis); manos.append(mm)
    # Suavizado (la cabeza no salta) y un tamaño fijo para todo el clip.
    lado = int(min(max(sorted(t for t in tams if t)[len(tams) // 2] if any(tams) else S / 6, S / 9), S / 3.5))
    sm = []
    for i in range(len(cs)):
        v = cs[max(0, i - 1):i + 2]; sm.append((sum(x for x, _ in v) / len(v), sum(y for _, y in v) / len(v)))
    # Con una mano delante de la cara no se retoca (el redibujado se comería la mano).
    vista = [v and not any(math.dist(m, c) < lado * .45 for m in mm) for v, mm, c in zip(vista, manos, sm)]
    return sm, lado, vista
def retocar_caras(v2v, det, frames, poses, S, prompt, semilla, fuerza=0.55, ip=None):
    from PIL import Image, ImageDraw, ImageFilter
    import torch
    cs, lado, vista = centros_cara(det, frames, poses, S)
    # De espaldas no hay cara que arreglar (y se inventaría una en la nuca): esos fotogramas se dejan como están.
    if sum(vista) < len(vista) / 3: return [f.resize((S, S)) for f in frames], None, lado
    cajas = [(int(min(max(x - lado / 2, 0), S - lado)), int(min(max(y - lado / 2, 0), S - lado))) for x, y in cs]
    recortes = [f.resize((S, S)).crop((x, y, x + lado, y + lado)).resize((CARA_LADO, CARA_LADO), Image.LANCZOS) for f, (x, y) in zip(frames, cajas)]
    out = v2v(video=recortes, prompt=prompt, negative_prompt=CARA_NEG, strength=fuerza, num_inference_steps=PASOS, guidance_scale=1.5,
              height=CARA_LADO, width=CARA_LADO, generator=torch.Generator().manual_seed(semilla), **({'ip_adapter_image_embeds': ip} if ip else {})).frames[0]
    m = Image.new('L', (lado, lado), 0); ImageDraw.Draw(m).ellipse((lado * .25, lado * .18, lado * .75, lado * .85), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(lado / 12))
    res = []
    for f, c, (x, y), v in zip(frames, out, cajas, vista):
        g = f.resize((S, S)).copy()
        if v: g.paste(c.resize((lado, lado), Image.LANCZOS), (x, y), m)
        res.append(g)
    return res, cajas, lado

FPS = 14
# En los ejecutores gratuitos (CPU) cada paso de un clip tarda ~8 min: con LCM 6 pasos bastan, y la cara se retoca a 384 px.
PASOS = int(os.environ.get('PASOS', 6))
CARA_LADO = int(os.environ.get('CARA_LADO', 384))
IP_FUERZA = float(os.environ.get('IP', 0.5))  # cuánto se parece a la referencia
GUIA = float(os.environ.get('GUIA', 2.0))  # cuánto obedece al texto (y a lo prohibido)
_rife = None
def intermedios(frames, salida, fps):
    """Vídeo con 2 fotogramas inventados por RIFE (rife49, ONNX en CPU) entre cada par de reales: movimiento natural sin las
    estelas del flujo óptico de ffmpeg."""
    global _rife
    import numpy as np, tempfile, onnxruntime as ort
    from PIL import Image
    if _rife is None:
        from huggingface_hub import hf_hub_download
        _rife = ort.InferenceSession(hf_hub_download('yuvraj108c/rife-onnx', 'rife49_ensemble_True_scale_1_sim.onnx'), providers=['CPUExecutionProvider'])
    A = [np.asarray(f.convert('RGB'), dtype=np.float32).transpose(2, 0, 1)[None] / 255 for f in frames]
    out = []
    for x, y in zip(A, A[1:]):
        out.append(x)
        for t in (1 / 3, 2 / 3): out.append(_rife.run(None, {'img0': x, 'img1': y, 'timestep': np.array([t], np.float32)})[0])
    out.append(A[-1])
    with tempfile.TemporaryDirectory() as d:
        for i, o in enumerate(out): Image.fromarray((np.clip(o[0].transpose(1, 2, 0), 0, 1) * 255).astype('uint8')).save(f'{d}/{i:03d}.png')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', f'{d}/%03d.png', '-c:v', 'libx264', '-crf', '24',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', salida], check=True)

def cortes(frames):
    """¿Hay un corte o un fogonazo? Lo que cambia la imagen de un fotograma al siguiente, comparado con lo normal en ese
    clip: un movimiento suave cambia poco y parecido cada vez; un salto (cambia el fondo, la ropa o la persona) se dispara."""
    import numpy as np
    a = [np.asarray(f.convert('L').resize((96, 96)), dtype=np.float32) for f in frames]
    d = [float(np.abs(x - y).mean()) for x, y in zip(a, a[1:])]
    return max(d) / (sorted(d)[len(d) // 2] + 1.0)
def trozos_con_referencia():
    """Con la referencia (IP-Adapter), el texto que recibe cada capa es (texto, [imagen]) y el reparto por trozos de
    diffusers solo sabe partir tensores: se enseña a partir también esa pareja, fotograma a fotograma."""
    import torch
    from diffusers.pipelines import free_noise_utils as F
    if getattr(F.SplitInferenceModule, '_con_ref', False): return
    orig = F.SplitInferenceModule.forward
    def forward(self, *args, **kw):
        e = kw.get('encoder_hidden_states')
        if not (isinstance(e, tuple) and 'encoder_hidden_states' in self.input_kwargs_to_split): return orig(self, *args, **kw)
        hs = torch.split(kw.pop('hidden_states'), self.split_size, self.split_dim); kw.pop('encoder_hidden_states')
        tx = torch.split(e[0], self.split_size, self.split_dim)
        ims = [torch.split(x, self.split_size, self.split_dim) for x in e[1]]
        res = [self.module(*args, hidden_states=h, encoder_hidden_states=(t, [x[j] for x in ims]), **kw) for j, (h, t) in enumerate(zip(hs, tx))]
        if isinstance(res[0], torch.Tensor): return torch.cat(res, self.split_dim)
        return tuple(torch.cat(z, self.split_dim) for z in zip(*res))
    F.SplitInferenceModule.forward = forward; F.SplitInferenceModule._con_ref = True
def main():
    import torch
    from diffusers import AnimateDiffControlNetPipeline, AnimateDiffVideoToVideoPipeline, ControlNetModel, LCMScheduler, MotionAdapter
    from diffusers.utils import export_to_gif
    torch.set_num_threads(os.cpu_count() or 4)
    from PIL import Image
    trozo, trozos = int(sys.argv[1]), int(sys.argv[2])
    solo = sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else None
    S = int(os.environ.get('LADO', 448))  # entre 384 (caras peores) y 512 (el doble de lento)
    OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'videos')); os.makedirs(OUT, exist_ok=True)
    lista = [c for i, c in enumerate(clips()) if (nombre(c) in solo if solo else i % trozos == trozo)]
    HECHOS = os.environ.get('HECHOS', OUT)
    # Los que ya fallaron tres veces no se reintentan solos (se ven con el avatar); se pueden pedir con --solo.
    malos = set() if solo else leer_malos(os.environ.get('FALLIDOS'))
    lista = [c for c in lista if nombre(c) not in malos and not os.path.exists(os.path.join(OUT, nombre(c) + '.mp4')) and not os.path.exists(os.path.join(HECHOS, nombre(c) + '.mp4'))]
    print(len(lista), 'clips', flush=True)
    if not lista: return
    adapter = MotionAdapter.from_pretrained('wangfuyun/AnimateLCM', torch_dtype=torch.float32)
    cn = ControlNetModel.from_pretrained('lllyasviel/control_v11p_sd15_openpose', torch_dtype=torch.float32)
    # Con vídeo real que calcar (calco.py), un segundo ControlNet de profundidad: la barra, las pesas o la máquina salen donde están.
    import calco, revisar
    hay_calco = any(c[0] == 'gym' and calco.info(c[1]) for c in lista)
    import material
    hay_mat = any(c[0] == 'gym' for c in lista)
    # Cada ControlNet, con su sitio en la lista: pose siempre; profundidad si hay calcos; garabato del material en el gimnasio.
    cns = [cn]
    if hay_calco: cns.append(ControlNetModel.from_pretrained('lllyasviel/control_v11f1p_sd15_depth', torch_dtype=torch.float32))
    if hay_mat: cns.append(ControlNetModel.from_pretrained('lllyasviel/control_v11p_sd15_scribble', torch_dtype=torch.float32))
    cn = cns if len(cns) > 1 else cn
    pipe = AnimateDiffControlNetPipeline.from_pretrained('Lykon/dreamshaper-8', motion_adapter=adapter, controlnet=cn, torch_dtype=torch.float32)
    pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config, beta_schedule='linear')
    pipe.load_lora_weights('wangfuyun/AnimateLCM', weight_name='AnimateLCM_sd15_t2v_lora.safetensors', adapter_name='lcm')
    pipe.set_adapters(['lcm'], [0.8])
    # La misma profesora (cara, ropa, fondo) en todos los clips: una imagen de referencia fija por profesor (IP-Adapter).
    # Se calcula una vez y se libera el codificador de imágenes, que ocupa mucho.
    ref = os.path.join(D, 'referencias', (PERSONA or 'principal') + '.png'); ip = None
    # Recortada, sin el círculo morado de detrás: la referencia lo contagiaba a todos los vídeos y el cuerpo se fundía con él.
    if os.path.exists(ref.replace('.png', '-limpia.png')): ref = ref.replace('.png', '-limpia.png')
    if os.path.exists(ref):
        from PIL import Image
        pipe.load_ip_adapter('h94/IP-Adapter', subfolder='models', weight_name='ip-adapter-plus_sd15.safetensors', image_encoder_folder='models/image_encoder')
        with torch.no_grad():
            ip = pipe.prepare_ip_adapter_image_embeds(ip_adapter_image=Image.open(ref).convert('RGB'), ip_adapter_image_embeds=None, device='cpu',
                                                      num_images_per_prompt=1, do_classifier_free_guidance=True)
        pipe.image_encoder = None; import gc; gc.collect()
        pipe.set_ip_adapter_scale(IP_FUERZA)
    pipe.vae.enable_slicing()
    try: pipe.unet.set_attention_slice('auto')
    except Exception: pass
    pipe.enable_free_noise(context_length=16, context_stride=4)
    # Con 24–36 fotogramas no cabe en 16 GB de golpe: la red se pasa por trozos (mismo resultado, menos memoria).
    pipe.enable_free_noise_split_inference(spatial_split_size=256, temporal_split_size=8)
    if ip: trozos_con_referencia()
    textos_largos(pipe)
    # Para el retoque de caras: el mismo modelo (comparte pesos, no ocupa más memoria) sin el esqueleto.
    v2v = AnimateDiffVideoToVideoPipeline(vae=pipe.vae, text_encoder=pipe.text_encoder, tokenizer=pipe.tokenizer, unet=pipe.unet,
                                          motion_adapter=adapter, scheduler=pipe.scheduler)
    from controlnet_aux.open_pose import OpenposeDetector
    det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
    prof = None
    if hay_calco:
        from controlnet_aux import MidasDetector
        prof = MidasDetector.from_pretrained('lllyasviel/Annotators')
    t0 = time.time(); presupuesto = float(os.environ.get('MINUTOS', 1e9)) * 60
    for c in lista:
        n = nombre(c)
        if c[0] == 'quieta':
            # Respirar en la postura: el pecho sube y baja una vez; el bucle no se corta (empieza y acaba igual).
            N = 28; p = FORMAS[c[1]]  # 2 s a 14 fotogramas reales por segundo
            poses = [respira(p, (1 - math.cos(2 * math.pi * i / N)) / 2) for i in range(N)]
            prompt = YOGA_P.format(d=desc(c[1]) + ', breathing calmly')
        elif c[0] == 'paso':
            N = 28; a, b = FORMAS[c[1]], FORMAS[c[2]]
            poses = [trayecto(a, b, t) for t in curva(N, 3)]
            prompt = YOGA_P.format(d=f"moving smoothly from {desc(c[1]).split(',')[0]} into {desc(c[2]).split(',')[0]}")
        else:
            # Una repetición completa: ida, un instante arriba, vuelta.
            N = 42; a, b = GYM[c[1]]  # 3 s
            if c[1] in material.BANCO: a, b = material.en_banco(a), material.en_banco(b)  # tumbada sobre un banco, no en el suelo
            ida = curva(21, 2)
            poses = [mezcla(a, b, t) for t in ida] + [mezcla(a, b, 1 - t) for t in ida]
            peso = a.get('peso') or b.get('peso') or ''
            prompt = GYM_P.format(d=GYM_TXT[c[1]], w=PESO.get(peso, ''))
        hondo, neg, mat = None, NEG, None
        inf = calco.info(c[1]) if c[0] == 'gym' else None
        # Agarrado a una barra fija o a las paralelas las manos no van vacías.
        vacias = '' if c[0] != 'gym' or material.tipo(c[1], poses, peso) in ('barra-alta', 'barra-baja', 'paralelas') else MANOS_VACIAS
        if inf:
            try: _, poses, hondo = calco.preparar(det, prof, inf, N, S)
            except Exception as e: print('calco fallido', n, e, flush=True); continue
            q, equipo_txt = calco.EJ[c[1]]; equipo_txt = equipo(c[1], equipo_txt)
            prompt = GYM_P.format(d=q.replace(' exercise', ''), w=((', ' + equipo_txt) if equipo_txt else '') + vacias)
            neg = NEG_CALCO + SIN_PESAS
        elif c[0] == 'gym':
            mat = material.imagenes(c[1], poses, S, puntos, peso)
            if mat:
                q, desc_mat = calco.EJ[c[1]]; desc_mat = equipo(c[1], desc_mat)
                prompt = GYM_P.format(d=GYM_TXT[c[1]], w=((', ' + desc_mat) if desc_mat else PESO.get(peso, '')) + vacias)
                neg = NEG_CALCO + SIN_PESAS
            else:
                apoyo = equipo(c[1], calco.EJ.get(c[1], ('', ''))[1])
                prompt = GYM_P.format(d=GYM_TXT[c[1]], w=((', ' + apoyo) if apoyo else PESO.get(peso, '')) + vacias)
                neg = (NEG_CALCO if apoyo else NEG) + SIN_PESAS
        if time.time() - t0 > presupuesto:
            print('sin tiempo: se deja para la próxima vez', n, flush=True); break
        imgs = [esqueleto(p, S) for p in poses]
        # Hasta tres intentos (otra semilla y más fuerza del esqueleto); cada uno se revisa con un detector de posturas.
        bueno, notas, mejor = None, [], None
        for k, (semilla, fuerza) in enumerate([(1234 if c[0] != 'gym' else 4321, 1.0), (777, 1.25), (2024, 1.45), (99, 1.15)][int(os.environ.get('PRIMER', 0)):]):
            negro = [Image.new('RGB', (S, S), 'black')] * N
            cond, fz = [imgs], [fuerza]
            if hay_calco: cond.append(hondo or negro); fz.append(0.65 if hondo else 0.0)
            if hay_mat: cond.append(mat or negro); fz.append(0.8 if mat else 0.0)
            if len(cond) == 1: cond, fz = imgs, fuerza
            out = pipe(prompt=prompt, negative_prompt=neg, conditioning_frames=cond, num_frames=N, width=S, height=S, num_inference_steps=PASOS, decode_chunk_size=2,
                       guidance_scale=GUIA, controlnet_conditioning_scale=fz, generator=torch.Generator().manual_seed(semilla), ip_adapter_image_embeds=ip)
            fr = out.frames[0]
            # La postura se mira en uno de cada cuatro fotogramas (y el último), no solo en cinco sueltos.
            # Antes contaba el peor fotograma: con un solo fotograma en el que el detector no ve a la persona (pasa mucho tumbados)
            # se tiraba un clip bueno. Ahora cuenta el percentil 80: hasta uno de cada cinco fotogramas revisados puede fallar.
            ps = sorted(parecido(det, fr[i], poses[i], S) for i in sorted(set(list(range(0, N, 4)) + [N - 1])))
            nota = ps[int(0.8 * (len(ps) - 1))]
            if ps[-1] >= 0.999: notas.append('desaparece'); nota = 1.0
            salto = cortes(fr)
            notas.append(round(nota, 3) if salto < 3 else f'corte{salto:.1f}')
            mov = movimiento(det, fr, poses, S)
            if nota <= UMBRAL and mov < 0.5: notas.append(f'quieto{mov:.2f}'); nota = 1.0
            if nota <= UMBRAL and salto < 3:
                # Revisión fotograma a fotograma (revisar.py): ningún brazo, pierna u objeto aparece, desaparece ni salta.
                esperado = {j: all(puntos(p, S)[j] is not None for p in poses) for j in revisar.ARTIC}
                problemas = revisar.revisar(det, fr, S, esperado, con_boca=False)
                if not problemas: bueno = fr; break
                notas.append('/'.join(problemas)); nota = max(nota, UMBRAL + 0.01)
            if salto < 3 and (mejor is None or nota < mejor[0]): mejor = (nota, fr)
            if time.time() - t0 > presupuesto: break
        if bueno is None:
            print('MAL', n, notas, flush=True)
            with open(os.path.join(OUT, f'fallidos-{trozo}.txt'), 'a') as fh: fh.write(f'{n} {CRITERIO} {notas}\n')
            # El mejor intento se guarda aparte (gif, no se publica) para ver qué ha fallado.
            if mejor: os.makedirs(os.path.join(OUT, 'revisar'), exist_ok=True); export_to_gif(mejor[1], os.path.join(OUT, 'revisar', n + '.gif'), fps=FPS)
            continue
        ojos = 'closed eyes as two small calm curves'
        # En el recorte de la cara la referencia (cuerpo entero) estorbaría: se apaga mientras se retoca.
        if ip: v2v.set_ip_adapter_scale(0.0)
        # La cara se retoca y se revisa la boca (cerrada, no caída ni torcida); si sale mal, otra semilla. Sin una boca buena no se publica.
        base, cara_ok = bueno, None
        for s2 in (semilla, semilla + 11, semilla + 23):
            hecho, _, _ = retocar_caras(v2v, det, base, poses, S, CORTO[PERSONA] + ', ' + CARA_P.format(ojos=ojos) + 'watercolor illustration, soft ink outlines', s2, ip=ip)
            mb, _ = revisar.boca(det, hecho, revisar.cuerpo(det, hecho, S), S)
            if not mb: cara_ok = hecho; break
            notas.append('/'.join(mb))
        if cara_ok is None:
            print('MAL', n, notas, flush=True)
            with open(os.path.join(OUT, f'fallidos-{trozo}.txt'), 'a') as fh: fh.write(f'{n} {CRITERIO} {notas}\n')
            if ip: pipe.set_ip_adapter_scale(IP_FUERZA)
            continue
        bueno = cara_ok
        if ip: pipe.set_ip_adapter_scale(IP_FUERZA)
        # Entre cada par de fotogramas reales, dos intermedios inventados por RIFE (red de interpolación): 14 → 42 por segundo.
        intermedios(bueno, os.path.join(OUT, n + '.mp4'), FPS * 3)
        # Los intermedios también se revisan: ahí un brazo o un objeto puede «parpadear».
        m2 = revisar.manchas(revisar.leer_mp4(os.path.join(OUT, n + '.mp4'), 1)[1])[0]
        if m2:
            os.remove(os.path.join(OUT, n + '.mp4')); notas.append('intermedios: ' + '/'.join(m2))
            print('MAL', n, notas, flush=True)
            with open(os.path.join(OUT, f'fallidos-{trozo}.txt'), 'a') as fh: fh.write(f'{n} {CRITERIO} {notas}\n')
            continue
        print('ok', n, notas, flush=True)

# ---------- Plan B: que ningún vídeo falte ----------
# Si AnimateLCM no consigue un clip bueno en sus intentos (la persona desaparece, se queda quieta o hay un corte), se hace
# de otra forma que no falla: se dibujan unos pocos fotogramas clave en acuarela (imagen fija con el esqueleto, la misma
# profesora por la referencia y la misma semilla en todos) y RIFE inventa el movimiento entre ellos. Siempre sale un
# vídeo: de varios intentos se queda con el que mejor sigue la postura, aunque no llegue al umbral.
def todos_los_malos(f):
    return {l.split()[0] for l in open(f) if l.strip()} if f and os.path.exists(f) else set()

def fundido(K, por_tramo, quieto=4):
    """Fotogramas entre cada par de fotogramas clave, inventados por RIFE (con una pausa corta al principio y al final)."""
    global _rife
    import numpy as np, onnxruntime as ort
    from PIL import Image
    if _rife is None:
        from huggingface_hub import hf_hub_download
        _rife = ort.InferenceSession(hf_hub_download('yuvraj108c/rife-onnx', 'rife49_ensemble_True_scale_1_sim.onnx'), providers=['CPUExecutionProvider'])
    A = [np.asarray(k.convert('RGB'), dtype=np.float32).transpose(2, 0, 1)[None] / 255 for k in K]
    a_img = lambda x: Image.fromarray((np.clip(x[0].transpose(1, 2, 0), 0, 1) * 255).astype('uint8'))
    out = [K[0]] * quieto
    for j, (x, y) in enumerate(zip(A, A[1:])):
        out.append(K[j])
        for i in range(1, por_tramo):
            out.append(a_img(_rife.run(None, {'img0': x, 'img1': y, 'timestep': np.array([suave(i / por_tramo)], np.float32)})[0]))
    return out + [K[-1]] * quieto

def respirar(img, n):
    """Respirar en una postura fija: el cuerpo se estira un poco hacia arriba y vuelve (bucle sin corte)."""
    from PIL import Image
    w, h = img.size; out = []
    for i in range(n):
        k = 1 + 0.014 * (1 - math.cos(2 * math.pi * i / n)) / 2
        g = img.resize((w, int(h * k)), Image.LANCZOS)
        out.append(g.crop((0, g.size[1] - h, w, g.size[1])))
    return out

def guardar_mp4(frames, salida, fps):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for i, f in enumerate(frames): f.convert('RGB').save(f'{d}/{i:04d}.png')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', f'{d}/%04d.png', '-c:v', 'libx264', '-crf', '24',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', salida], check=True)

def motor_b():
    """ControlNet OpenPose + DreamShaper 8 + LCM-LoRA + IP-Adapter (misma profesora) y el detector de poses."""
    import torch
    from diffusers import ControlNetModel, LCMScheduler, StableDiffusionControlNetPipeline
    from PIL import Image
    cn = ControlNetModel.from_pretrained('lllyasviel/control_v11p_sd15_openpose', torch_dtype=torch.float32)
    pipe = StableDiffusionControlNetPipeline.from_pretrained('Lykon/dreamshaper-8', controlnet=cn, torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
    pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
    pipe.load_lora_weights('latent-consistency/lcm-lora-sdv1-5'); pipe.fuse_lora()
    ref = os.path.join(D, 'referencias', (PERSONA or 'principal') + '.png'); ip = None
    if os.path.exists(ref.replace('.png', '-limpia.png')): ref = ref.replace('.png', '-limpia.png')
    if os.path.exists(ref):
        pipe.load_ip_adapter('h94/IP-Adapter', subfolder='models', weight_name='ip-adapter-plus_sd15.safetensors', image_encoder_folder='models/image_encoder')
        with torch.no_grad():
            ip = pipe.prepare_ip_adapter_image_embeds(ip_adapter_image=Image.open(ref).convert('RGB'), ip_adapter_image_embeds=None, device='cpu',
                                                      num_images_per_prompt=1, do_classifier_free_guidance=True)
        pipe.set_ip_adapter_scale(IP_FUERZA)
    textos_largos(pipe)
    from controlnet_aux.open_pose import OpenposeDetector
    det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
    return pipe, det, ip

def respaldo(trozo, trozos, solo=None):
    import torch
    from diffusers import ControlNetModel, LCMScheduler, StableDiffusionControlNetPipeline
    from PIL import Image
    torch.set_num_threads(os.cpu_count() or 4)
    S = int(os.environ.get('LADO', 448))
    OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'videos')); os.makedirs(OUT, exist_ok=True)
    HECHOS = os.environ.get('HECHOS', OUT)
    malos = todos_los_malos(os.environ.get('FALLIDOS'))
    for f in os.listdir(OUT):
        if f.startswith('fallidos-'): malos |= todos_los_malos(os.path.join(OUT, f))
    hecho = lambda n: os.path.exists(os.path.join(OUT, n + '.mp4')) or os.path.exists(os.path.join(HECHOS, n + '.mp4'))
    lista = [c for i, c in enumerate(clips()) if (nombre(c) in solo if solo else (i % trozos == trozo and nombre(c) in malos)) and not hecho(nombre(c))]
    print(len(lista), 'clips por el plan B', flush=True)
    if not lista: return
    pipe, det, ip = motor_b()
    import material
    t0 = time.time(); presupuesto = float(os.environ.get('MINUTOS_B', 1e9)) * 60
    for c in lista:
        if time.time() - t0 > presupuesto: print('sin tiempo (plan B)', flush=True); break
        n = nombre(c)
        try: plan_b(c, n, pipe, det, ip, S, OUT, material)
        except Exception as e:
            print('plan B fallido', n, e, flush=True)
            with open(os.path.join(OUT, f'fallidos-b{trozo}.txt'), 'a') as fh: fh.write(f'{n} B {e!r:.80}\n')

def laminas(trozo, trozos, solo=None):
    """Lámina en acuarela (imagen fija) de cada postura y ejercicio: el respaldo que nunca falta mientras no hay vídeo.
    Se prueban hasta 8 semillas y se queda la que mejor reproduce la pose (OpenPose)."""
    import torch
    torch.set_num_threads(os.cpu_count() or 4)
    S = int(os.environ.get('LADO', 448))
    OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'laminas')); os.makedirs(OUT, exist_ok=True)
    HECHOS = os.environ.get('HECHOS', OUT)
    todos = [c for c in clips() if c[0] in ('quieta', 'gym')]
    lista = [c for i, c in enumerate(todos) if (nombre(c) in solo if solo else i % trozos == trozo)
             and not os.path.exists(os.path.join(OUT, nombre(c) + '.webp')) and not os.path.exists(os.path.join(HECHOS, nombre(c) + '.webp'))]
    print(len(lista), 'láminas', flush=True)
    if not lista: return
    pipe, det, ip = motor_b()
    import material
    t0 = time.time(); presupuesto = float(os.environ.get('MINUTOS_L', 1e9)) * 60
    semillas = [(1234, 1.0), (777, 1.2), (2024, 1.4), (55, 1.1), (9, 1.3), (31, 1.5), (4242, 1.2), (808, 1.6)]
    for c in lista:
        if time.time() - t0 > presupuesto: print('sin tiempo (láminas)', flush=True); break
        n = nombre(c)
        if c[0] == 'quieta': pose = FORMAS[c[1]]; prompt = YOGA_P.format(d=desc(c[1]))
        else:
            a = GYM[c[1]][0]
            if c[1] in material.BANCO: a = material.en_banco(a)
            pose = a; prompt = GYM_P.format(d=GYM_TXT[c[1]], w=PESO.get(a.get('peso') or '', '') + ('' if material.tipo(c[1], [a], a.get('peso')) in ('barra-alta', 'barra-baja', 'paralelas') else MANOS_VACIAS))
        e = esqueleto(pose, S); mejor = None
        for k, (semilla, fuerza) in enumerate(semillas):
            img = pipe(prompt=prompt, negative_prompt=NEG + (SIN_PESAS if c[0] == 'gym' else ''), image=e, width=S, height=S, num_inference_steps=8, guidance_scale=1.5,
                       controlnet_conditioning_scale=fuerza, generator=torch.Generator().manual_seed(semilla), ip_adapter_image_embeds=ip).images[0]
            nota = parecido(det, img, pose, S)
            if mejor is None or nota < mejor[0]: mejor = (nota, img)
            if nota <= UMBRAL * 0.7 or (k >= 3 and mejor[0] <= UMBRAL): break
        mejor[1].save(os.path.join(OUT, n + '.webp'), 'WEBP', quality=82, method=6)
        print('lámina', n, round(mejor[0], 3), '(dudosa)' if mejor[0] > UMBRAL else '', flush=True)

UMBRAL_B = float(os.environ.get('UMBRAL_B', '0.12'))

def plan_b(c, n, pipe, det, ip, S, OUT, material):
    import torch
    if True:
        if c[0] == 'quieta':
            claves = [FORMAS[c[1]]]; prompt = YOGA_P.format(d=desc(c[1]) + ', breathing calmly')
        elif c[0] == 'paso':
            a, b = FORMAS[c[1]], FORMAS[c[2]]; claves = [trayecto(a, b, t) for t in (0, .25, .5, .75, 1)]
            prompt = YOGA_P.format(d=f"moving smoothly from {desc(c[1]).split(',')[0]} into {desc(c[2]).split(',')[0]}")
        else:
            a, b = GYM[c[1]]
            if c[1] in material.BANCO: a, b = material.en_banco(a), material.en_banco(b)
            claves = [mezcla(a, b, t) for t in (0, .5, 1)]
            peso = a.get('peso') or b.get('peso') or ''
            vacias = '' if material.tipo(c[1], [a, b], peso) in ('barra-alta', 'barra-baja', 'paralelas') else MANOS_VACIAS
            prompt = GYM_P.format(d=GYM_TXT[c[1]], w=PESO.get(peso, '') + vacias)
        neg_b = NEG + SIN_PESAS if c[0] == 'gym' else NEG
        conds = [esqueleto(p, S) for p in claves]
        mejor = None
        for semilla, fuerza in [(1234, 1.0), (777, 1.2), (2024, 1.4), (55, 1.1)]:
            K = [pipe(prompt=prompt, negative_prompt=neg_b, image=e, width=S, height=S, num_inference_steps=6, guidance_scale=1.5,
                      controlnet_conditioning_scale=fuerza, generator=torch.Generator().manual_seed(semilla), ip_adapter_image_embeds=ip).images[0] for e in conds]
            nota = max(parecido(det, k, p, S) for k, p in zip(K, claves))
            print(' ', n, semilla, round(nota, 3), flush=True)
            if mejor is None or nota < mejor[0]: mejor = (nota, K)
            if nota <= UMBRAL: break
        # Puerta de calidad: si ni la mejor semilla reproduce la pose, no se publica nada (la app muestra el avatar dibujado).
        if mejor[0] > UMBRAL_B: raise RuntimeError(f'plan B sin calidad suficiente ({round(mejor[0], 3)})')
        K = mejor[1]
        if c[0] == 'quieta': frames, fps = respirar(K[0], 56), FPS * 2  # 2 s
        elif c[0] == 'paso': frames, fps = fundido(K, 20), FPS * 3     # ~2 s
        else: frames, fps = fundido(K + K[-2::-1], 30), FPS * 3        # ida y vuelta, ~3 s
        # La misma revisión fotograma a fotograma: el fundido entre claves distintas puede hacer «aparecer» un brazo o un objeto.
        import revisar
        problemas = revisar.revisar(det, frames[::3], S) + revisar.manchas(frames)[0]
        if problemas: raise RuntimeError(f'plan B con fallos: {sorted(set(problemas))}')
        guardar_mp4(frames, os.path.join(OUT, n + '.mp4'), fps)
        print('ok (plan B)', n, round(mejor[0], 3), flush=True)

def derivar(base, dest):
    """Saca cada vídeo que usa la app a partir de los clips canónicos: tal cual o al revés en el tiempo (de b a a)."""
    os.makedirs(dest, exist_ok=True)
    tareas = {}
    for f in FORMAS: tareas['quieta-' + f] = ('quieta-' + norm(f), False, False)
    for k in DATOS['pares']:
        a, b = k.split('>'); x, y = norm(a), norm(b)
        tareas[f'paso-{a}__{b}'] = (f'paso-{x}__{y}', False, False) if (x, y) == canon(a, b) else (f'paso-{y}__{x}', False, True)
    for g in GYM: tareas['gym-' + g] = ('gym-' + g, False, False)
    tipos = PERSONAS[PERSONA][1]
    tareas = {n: x for n, x in tareas.items() if ('gym' if n.startswith('gym-') else 'yoga') in tipos}
    hechos = 0
    for n, (c, esp, rev) in tareas.items():
        src, dst = os.path.join(base, c + '.mp4'), os.path.join(dest, n + '.mp4')
        if not os.path.exists(src): continue  # se rehace siempre: si el clip canónico es nuevo, su espejo también
        vf = ','.join(x for x in ['hflip' if esp else '', 'reverse' if rev else ''] if x)
        cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-i', src] + (['-vf', vf, '-c:v', 'libx264', '-crf', '26', '-pix_fmt', 'yuv420p', '-movflags', '+faststart'] if vf else ['-c', 'copy']) + [dst]
        subprocess.run(cmd, check=True); hechos += 1
    json.dump(sorted(n for n in tareas if os.path.exists(os.path.join(dest, n + '.mp4'))), open(os.path.join(dest, 'lista.json'), 'w'))
    print(hechos, 'derivados de', len(tareas), flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['--derivar']: derivar(sys.argv[2], sys.argv[3])
    elif sys.argv[1:2] == ['--laminas']:
        laminas(int(sys.argv[2]), int(sys.argv[3]), sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else None)
    elif sys.argv[1:2] == ['--respaldo']:
        respaldo(int(sys.argv[2]), int(sys.argv[3]), sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else None)
    elif sys.argv[1:2] == ['--quedan']:
        # Cuántos clips faltan (ni hechos ni fallidos): para relanzar la generación sola hasta acabar.
        hechos = {f[:-4] for f in os.listdir(sys.argv[2])} if os.path.isdir(sys.argv[2]) else set()
        # Con el plan B, un clip fallido también se acaba haciendo: queda pendiente hasta que exista su vídeo.
        imposibles = {l.split()[0] for l in open(sys.argv[3]) if len(l.split()) > 1 and l.split()[1] == 'B'} if os.path.exists(sys.argv[3]) else set()
        print(sum(1 for c in clips() if nombre(c) not in hechos and nombre(c) not in imposibles))
    elif sys.argv[1:2] == ['--siguiente']:
        # «tipo persona» de la siguiente fase (persona vacía = la de siempre), o «fin».
        if PERSONA not in ORDEN_PERSONAS: print(f'yoga {PERSONA}' if TIPO != 'yoga' else 'fin')  # rehecha suelta: gym, yoga y fin
        else: i = FASES.index((PERSONA, TIPO)); print(' '.join(FASES[i + 1][::-1]).strip() if i + 1 < len(FASES) else 'fin')
    elif sys.argv[1:2] == ['--lista']: print('\n'.join(nombre(c) for c in clips())); print(len(clips()), file=sys.stderr)
    else: main()
