"""Paisajes de Querencia en 3D, en bucle: la cámara avanza un número entero de «pasos» del mundo, que se repite, así que el final empalma con el principio sin ir nunca hacia atrás.
python mundo.py <escena> <ancho> <alto> <muestras> <a-b[/paso]|a,b,c> <carpeta>"""
import bpy, bmesh, math, os, random, sys, time, mathutils
E, W, H, SPP, CUALES, SAL = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
FPS, N, CRUCE = 12, 168, 14                                     # 14 s de bucle y algo más de un segundo para fundir el agua y las nubes (montar.py)
T = N / FPS; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; random.seed(sum(map(ord, E)))
CADA = []                                                       # lo que cambia en cada fotograma: funciones de los segundos
def lin(h): return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in (int(h[i:i + 2], 16) for i in (0, 2, 4))) + (1.,)
def nodos(m):
    m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    def n(k, **p):
        x = t.nodes.new('ShaderNode' + k); [setattr(x, a, b) for a, b in p.items()]; return x
    return n, t.links.new
sale = lambda n: n('OutputMaterial').inputs[0]
def mates(n, L, op, a, b):
    x = n('Math', operation=op)
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): x.inputs[i].default_value = v
        elif v is not None: L(v, x.inputs[i])
    return x.outputs[0]
def rango(n, L, v, a, b, c=0., d=1., suave=False):
    r = n('MapRange', interpolation_type='SMOOTHSTEP' if suave else 'LINEAR'); [setattr(r.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; L(v, r.inputs[0]); return r.outputs[0]
def mezcla(n, L, f, a, b, modo='MIX'):
    x = n('Mix', data_type='RGBA', blend_type=modo)
    for i, v in ((0, f), (6, a), (7, b)):
        if isinstance(v, str): x.inputs[i].default_value = lin(v)
        elif isinstance(v, (int, float)): x.inputs[i].default_value = v
        else: L(v, x.inputs[i])
    return x.outputs[2]
def rampa(n, L, v, paradas):
    r = n('ValToRGB'); r.color_ramp.interpolation = 'EASE'; e = r.color_ramp.elements
    while len(e) > 1: e.remove(e[0])
    e[0].position, e[0].color = paradas[0][0], lin(paradas[0][1])
    for p, c in paradas[1:]: e.new(p).color = lin(c)
    L(v, r.inputs[0]); return r.outputs[0]
# ---------- cielo
def cielo(paradas, nube=None, cuanta=.7, estrellas=0., fuerza=1., aurora=0.):
    w = bpy.data.worlds.new('w'); S.world = w; n, L = nodos(w); co = n('TexCoord').outputs['Generated']; s = n('SeparateXYZ'); L(co, s.inputs[0]); z = s.outputs['Z']; c = rampa(n, L, z, paradas); alto = rango(n, L, z, .02, .14)
    if estrellas:
        v = n('TexVoronoi'); v.inputs['Scale'].default_value = 140; L(co, v.inputs['Vector']); q = n('SeparateColor'); L(v.outputs['Color'], q.inputs[0])
        c = mezcla(n, L, 1., c, mates(n, L, 'MULTIPLY', mates(n, L, 'MULTIPLY', rango(n, L, v.outputs['Distance'], 0, .06, 1, 0), mates(n, L, 'POWER', q.outputs[0], 5)), mates(n, L, 'MULTIPLY', alto, estrellas)), 'ADD')
    if aurora:                                                  # cortinas de luz que ondean: rosa y violeta abajo, turquesa arriba
        at = n('Math', operation='ARCTAN2'); L(s.outputs['X'], at.inputs[0]); L(s.outputs['Y'], at.inputs[1]); az = at.outputs[0]; on = n('TexNoise', noise_dimensions='2D'); cb = n('CombineXYZ'); L(az, cb.inputs[0]); L(cb.outputs[0], on.inputs['Vector']); on.inputs['Scale'].default_value = 2.2; CADA.append(lambda t, i=cb.inputs[1]: setattr(i, 'default_value', .35 * t / T))
        for k, (b0, an, col, f) in enumerate(((.14, .30, '7ff0d2', 1.), (.22, .34, 'c58bff', .8), (.10, .2, 'ff9ecb', .55))):
            h0 = mates(n, L, 'ADD', mates(n, L, 'MULTIPLY', on.outputs[0], .34), b0 - .17 + .02 * k); d = mates(n, L, 'SUBTRACT', z, h0); perfil = mates(n, L, 'MULTIPLY', rango(n, L, d, -.012, .02, 0, 1, True), rango(n, L, d, .0, an, 1, 0, True))
            ry = n('TexNoise', noise_dimensions='2D'); cr = n('CombineXYZ'); L(mates(n, L, 'ADD', az, k * 3.7), cr.inputs[0]); L(cr.outputs[0], ry.inputs['Vector']); ry.inputs['Scale'].default_value = 26; ry.inputs['Detail'].default_value = 3; CADA.append(lambda t, i=cr.inputs[1], k=k: setattr(i, 'default_value', k + .05 * t / T))
            c = mezcla(n, L, mates(n, L, 'MULTIPLY', mates(n, L, 'MULTIPLY', perfil, rango(n, L, ry.outputs[0], .3, .75)), f * aurora), c, col, 'SCREEN')
    if nube:
        m = n('Mapping'); m.inputs['Scale'].default_value = (1.2, 1.2, 9); L(co, m.inputs[0]); q = n('TexNoise', noise_dimensions='4D'); q.inputs['Scale'].default_value = 2.1; q.inputs['Detail'].default_value = 7; q.inputs['Distortion'].default_value = .5; L(m.outputs[0], q.inputs['Vector']); CADA.append(lambda t, i=q.inputs['W']: setattr(i, 'default_value', 2 + .11 * t / T))
        c = mezcla(n, L, mates(n, L, 'MULTIPLY', mates(n, L, 'MULTIPLY', rango(n, L, q.outputs[0], .5, .78), alto), cuanta), c, nube)
    b = n('Background'); L(c, b.inputs[0]); b.inputs[1].default_value = fuerza; L(b.outputs[0], n('OutputWorld').inputs[0])
# ---------- materiales, con la bruma del color del horizonte
BRUMA = dict(color='ffc3b0', fuerza=.9)
def bruma(n, L, sh, d0, d1, tope):
    f = rango(n, L, n('CameraData').outputs['View Distance'], d0, d1, 0, tope, True); e = n('Emission'); e.inputs[0].default_value = lin(BRUMA['color']); e.inputs[1].default_value = BRUMA['fuerza']; m = n('MixShader'); L(f, m.inputs[0]); L(sh, m.inputs[1]); L(e.outputs[0], m.inputs[2]); L(m.outputs[0], sale(n))
def mate(color, rug=.5, sss=0., brillo=None, d0=14, d1=95, tope=.93, transl=0., varia=0.):
    m = bpy.data.materials.new('m'); n, L = nodos(m); p = n('BsdfPrincipled'); p.inputs['Base Color'].default_value = lin(color); p.inputs['Roughness'].default_value = rug
    if varia: h = n('HueSaturation'); h.inputs['Color'].default_value = lin(color); r = n('ObjectInfo').outputs['Random']; L(rango(n, L, r, 0, 1, .5 - varia * .12, .5 + varia * .12), h.inputs['Hue']); L(rango(n, L, r, 0, 1, 1 - varia, 1 + varia * .6), h.inputs['Value']); L(h.outputs[0], p.inputs['Base Color'])
    if sss: p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (.3, .15, .1); p.inputs['Subsurface Scale'].default_value = .25
    if brillo: p.inputs['Emission Color'].default_value = lin(brillo[0]); p.inputs['Emission Strength'].default_value = brillo[1]
    x = p.outputs[0]
    if transl: tr = n('BsdfTranslucent'); tr.inputs[0].default_value = lin(color); q = n('MixShader'); q.inputs[0].default_value = transl; L(x, q.inputs[1]); L(tr.outputs[0], q.inputs[2]); x = q.outputs[0]
    bruma(n, L, x, d0, d1, tope); return m
def luz(color, f):
    m = bpy.data.materials.new('l'); n, L = nodos(m); e = n('Emission'); e.inputs[0].default_value = lin(color); e.inputs[1].default_value = f; L(e.outputs[0], sale(n)); return m
def objeto(datos, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), esc=1., padre=None):
    if mat and not datos.materials: datos.materials.append(mat)
    o = bpy.data.objects.new('o', datos); o.location, o.rotation_euler, o.scale = loc, rot, (esc,) * 3 if isinstance(esc, (int, float)) else esc; o.parent = padre; S.collection.objects.link(o); return o
def malla(f, suave=True):
    b = bmesh.new(); f(b); m = bpy.data.meshes.new('x'); b.to_mesh(m); b.free(); [setattr(p, 'use_smooth', suave) for p in m.polygons]; return m
bola = lambda r=1., u=32, v=16: malla(lambda b: bmesh.ops.create_uvsphere(b, u_segments=u, v_segments=v, radius=r))
def agua(color='2a1f57', fuerza=1., rug=.035, d0=25, d1=150, tope=.8, avance=0.):
    m = bpy.data.materials.new('agua'); n, L = nodos(m); p = n('BsdfPrincipled'); p.inputs['Base Color'].default_value = lin(color); p.inputs['Roughness'].default_value = rug; p.inputs['IOR'].default_value = 1.6; p.inputs['Specular IOR Level'].default_value = .85; g = n('NewGeometry').outputs['Position']; ant = None
    for esc, fz, d in ((.55, .5, 2), (2.6, .28, 3)):
        mp = n('Mapping'); mp.inputs['Scale'].default_value = (1, .45, 1); L(g, mp.inputs[0]); q = n('TexNoise', noise_dimensions='4D'); q.inputs['Scale'].default_value = esc; q.inputs['Detail'].default_value = d; L(mp.outputs[0], q.inputs['Vector']); CADA.append(lambda t, i=q.inputs['W']: setattr(i, 'default_value', .13 * t))
        b = n('Bump'); b.inputs['Strength'].default_value = fz * .32 * fuerza; b.inputs['Distance'].default_value = .06; L(q.outputs[0], b.inputs['Height'])
        if ant: L(ant.outputs[0], b.inputs['Normal'])
        ant = b
    L(ant.outputs[0], p.inputs['Normal']); bruma(n, L, p.outputs[0], d0, d1, tope); return objeto(malla(lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=300)), m, (0, 150, 0))
def colinas(filas):
    for k, (y, al, c) in enumerate(filas):
        V, X = [], 140
        for i in range(X + 1): x = -y * 1.2 + 2.4 * y * i / X; z = al * (.35 + .65 * (mathutils.noise.noise((x * 2 / y + k * 9, k * 3.1, 0)) + .5)) * (.35 + .65 * min(1, abs(x) / (y * .45))) + al * .05 * mathutils.noise.noise((x * 14 / y, k, 1)); V += [(x, y, -2), (x, y, max(.3, z))]
        m = bpy.data.meshes.new('c'); m.from_pydata(V, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(X)]); o = objeto(m, mate(c, 1., d0=40, d1=300, tope=.85)); CADA.append(lambda t, o=o: setattr(o.location, 'y', camara_y(t)))      # van con la cámara: están lejísimos
def sol(color, fuerza, radio, alto, y=260, lampara=None, giro=7, alt=6):
    m = malla(lambda b: bmesh.ops.create_circle(b, cap_ends=True, segments=96, radius=radio)); o = objeto(m, luz(color, fuerza), (0, y, alto), (math.pi / 2, 0, 0)); CADA.append(lambda t: setattr(o.location, 'y', y + camara_y(t)))
    if lampara: a = bpy.data.lights.new('s', 'SUN'); a.angle = .06; a.color = lin(lampara[0])[:3]; a.energy = lampara[1]; q = objeto(a, rot=(math.radians(-90 + alt), 0, math.radians(giro))); q.visible_glossy = False
    return o
def relleno(color, energia, loc=(-7, -5, 9), rot=(52, 0, -38), t=14):
    a = bpy.data.lights.new('r', 'AREA'); a.size = t; a.energy = energia; a.color = lin(color)[:3]; o = objeto(a, loc=loc, rot=tuple(math.radians(x) for x in rot)); o.visible_glossy = False; CADA.append(lambda s: setattr(o.location, 'y', loc[1] + camara_y(s)))
# ---------- cámara: PASO metros que se repiten, VUELTAS por bucle
PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO = 7.2, 2, 1.6, 93.5, 25, 11
camara_y = lambda t: PASO * VUELTAS * t / T
def vaiven(o, a=.016, z=0., k=2):
    f = random.uniform(0, 6.28); w = 2 * math.pi * k / T; CADA.append(lambda t: (setattr(o.location, 'z', z + a * math.sin(w * t + f)), setattr(o, 'rotation_euler', (.03 * math.sin(w * t + f + 1), .03 * math.cos(w * t + f), o.rotation_euler[2]))))
def repetidos(n, hasta=70, desde=-6):
    """Posiciones al azar dentro de un paso, repetidas a lo largo del camino (así el bucle empalma)."""
    for i in range(n):
        y0, s = random.uniform(0, PASO), random.random(); yield i, s, [y0 + PASO * k for k in range(int(desde // PASO), int(hasta // PASO) + 1)]
# ---------- piezas
def arco(y, x, ancho, alto, gr, mat):
    c = bpy.data.curves.new('arco', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = gr; c.bevel_resolution = 10; s = c.splines.new('POLY'); P = [(-ancho, z) for z in [-.6 + (alto - ancho + .6) * i / 10 for i in range(10)]] + [(-ancho * math.cos(a), alto - ancho + ancho * math.sin(a)) for a in [math.pi * i / 48 for i in range(49)]] + [(ancho, z) for z in [-.6 + (alto - ancho + .6) * i / 10 for i in range(9, -1, -1)]]
    s.points.add(len(P) - 1); [setattr(q, 'co', (u, 0, v, 1)) for q, (u, v) in zip(s.points, P)]; s.use_smooth = True; return objeto(c, mat, (x, y, 0))
CUENCO = {}
def cuenco(x, y, r, energia=9., lampara=True):
    if not CUENCO:
        def f(b): bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=24, radius=1); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > .002], context='VERTS')
        CUENCO.update(m=malla(f), l=bola(.36, 24, 12), a=mate('f7c3b4', .45, .35, d1=120), b=luz('ffab6a', 4.))
    o = objeto(CUENCO['m'], CUENCO['a'], (x, y, 0), esc=r)
    if not o.modifiers: s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = -.1; b = o.modifiers.new('b', 'BEVEL'); b.width = .035; b.segments = 3
    objeto(CUENCO['l'], CUENCO['b'], (0, 0, -.22), padre=o); vaiven(o, .016, r * .65, random.choice((2, 3)))
    if lampara: a = bpy.data.lights.new('p', 'POINT'); a.color = lin('ffb27a')[:3]; a.energy = energia; a.shadow_soft_size = .1; q = objeto(a, loc=(0, 0, .7), padre=o); q.visible_glossy = False
    return o
def motas(cuantas=14, color='ffd9b0', f=5., alto=5, ancho=3.4, tam=(.004, .0095)):
    m, l = bola(1, 10, 6), luz(color, f)
    for i, s, Y in repetidos(cuantas, 45, 0):
        x0, z0, f1, f2, k = random.uniform(-ancho, ancho), random.uniform(.4, alto), random.uniform(0, 6.3), random.uniform(0, 6.3), random.uniform(*tam); w = 2 * math.pi / T
        for y in Y: o = objeto(m, l, esc=k); CADA.append(lambda t, o=o, y=y, x0=x0, z0=z0, f1=f1, f2=f2: setattr(o, 'location', (x0 + .22 * math.sin(w * t + f1), y + .15 * math.cos(w * t + f2), z0 + .14 * math.sin(w * t + f2))))
def caen(datos, mat, n, alto, vueltas, ancho, tam, giro=1., deriva=.3, hasta=30):
    """Pétalos o copos: caen «vueltas» veces la altura en un bucle, así el último sigue al primero."""
    for i, s, Y in repetidos(n, hasta, 0):
        x0, z0, f1, a = random.uniform(-ancho, ancho), random.uniform(0, alto), random.uniform(0, 6.3), random.uniform(*tam); w = 2 * math.pi * 2 / T; g = random.choice((1, 2)) * 2 * math.pi / T * giro
        for y in Y: o = objeto(datos, mat, esc=a); CADA.append(lambda t, o=o, y=y, x0=x0, z0=z0, f1=f1, g=g: (setattr(o, 'location', (x0 + deriva * math.sin(w * t + f1), y + deriva * .5 * math.cos(w * t + f1), (z0 - alto * vueltas * t / T) % alto)), setattr(o, 'rotation_euler', (g * t + f1, .6 * math.sin(w * t), g * t))))
ALBA = [(0, 'ffd9b8'), (.04, 'ffb3a6'), (.12, 'f590b0'), (.27, 'c481c8'), (.48, '7a66c0'), (1, '4b459c')]
# ---------- escenas
def e_arcos():
    global VUELTAS
    BRUMA.update(color='ffb9ac', fuerza=.85); cielo(ALBA, 'ffcdd0', .75, fuerza=.95); agua('2c2159'); mar, lav = mate('fff3ea', .38, .25), mate('e9dfff', .38, .25)
    for i in range(-1, 13): arco(3.6 + i * PASO, 0, 2.35, 6.1, .3, mar)
    for i, s, Y in repetidos(4, 60):
        for y in Y: cuenco((-1 if i % 2 else 1) * (1.15 + .5 * s), y, .2 + .06 * s, 5., y < 32)
    motas(); colinas(((120, 9, '6a5398'), (165, 17, '7d66ac'), (215, 27, '9179bd'))); sol('ffcf9c', 1.7, 13, 5.5, lampara=('ffb894', 3.2)); relleno('b9a4ff', 260)
def e_farolillos():
    """Noche en el lago: farolillos de papel que flotan, luna y estrellas."""
    global ALTURA, MIRA
    ALTURA, MIRA = 1.25, 95.5; BRUMA.update(color='7a5aae', fuerza=.55); cielo([(0, '8a5aa8'), (.05, '64479f'), (.16, '40307f'), (.42, '241a58'), (1, '140e3a')], '7a58a8', .5, 2.6, .85); agua('2b2163', .9, d1=170, tope=.75)
    papel = [mate(c, .7, .3, (c, f), d0=20, d1=140, tope=.6) for c, f in (('ff9d5c', .75), ('ff7f98', .6), ('ffb765', .85))]
    def f(b):
        bmesh.ops.create_cone(b, cap_ends=False, segments=40, radius1=.8, radius2=1., depth=1.35); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .1], cuts=8)
        for v in b.verts: k = 1 + .16 * math.cos(v.co.z * 1.9) + .012 * math.cos(v.co.z * 40); v.co.x *= k; v.co.y *= k
    fa, bs = [malla(f) for _ in papel], mate('6b4a63', .6)
    base = malla(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=32, radius1=1.05, radius2=1.05, depth=.1))
    for i, s, Y in repetidos(9, 75):
        lado = -1 if i % 2 else 1; x = lado * (.95 + 5.2 * s ** 1.6); r = random.uniform(.15, .24)
        for y in Y:
            o = objeto(fa[i % 3], papel[i % 3], (x, y, 0), esc=(r, r, r * 1.05)); objeto(base, bs, (0, 0, -.7), padre=o); vaiven(o, .014, r * .78, 2 + i % 2)
            if y < 26 and abs(x) < 4: a = bpy.data.lights.new('p', 'POINT'); a.color = lin('ffae78')[:3]; a.energy = 5; a.shadow_soft_size = .15; q = objeto(a, loc=(0, 0, 1.2), padre=o); q.visible_glossy = False
    m = bola(1, 64, 32); l = bpy.data.materials.new('luna'); n, L = nodos(l); z = n('TexNoise'); z.inputs['Scale'].default_value = 1.9; z.inputs['Detail'].default_value = 5; L(n('TexCoord').outputs['Object'], z.inputs['Vector']); e = n('Emission'); L(mezcla(n, L, rango(n, L, z.outputs[0], .42, .62), 'fff3e0', 'd9c3cf'), e.inputs[0]); e.inputs[1].default_value = .95; L(e.outputs[0], sale(n)); lu = objeto(m, l, esc=11); CADA.append(lambda t: setattr(lu, 'location', (-30, 250 + camara_y(t), 118))); motas(10, 'ffd7a8', 6., 2.6, 4); colinas(((130, 15, '2c2260'), (180, 27, '3a2d74'), (230, 40, '4a3a88'))); relleno('8f7bff', 120)
HOJA = lambda: malla(lambda b: (bmesh.ops.create_circle(b, cap_ends=True, segments=7, radius=1), [setattr(v.co, 'x', v.co.x * .55) for v in b.verts], [setattr(v.co, 'z', .25 * v.co.y ** 2) for v in b.verts]))
def arbol(semilla, color, alto=5.2):
    """Tronco que se abre en ramas y una copa hecha de miles de flores sueltas."""
    r = random.Random(semilla); c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 3; puntas = []
    def rama(p, d, largo, g, prof):
        s = c.splines.new('POLY'); k = 7; P = [p]
        for i in range(k): d = (d + mathutils.Vector((r.uniform(-.16, .16), r.uniform(-.16, .16), r.uniform(-.02, .13)))).normalized(); P.append(P[-1] + d * largo / k)
        s.points.add(k); [(setattr(q, 'co', (*v, 1)), setattr(q, 'radius', g * (1 - .5 * i / k))) for i, (q, v) in enumerate(zip(s.points, P))]
        if prof == 0: puntas.append(P[-1]); return
        for j in range(3 if prof > 1 else 2): a = r.uniform(0, 6.28) if prof < 2 else j * 2.1 + r.uniform(-.4, .4); q = (d + mathutils.Vector((math.cos(a), math.sin(a), .25)) * r.uniform(.55, .85)).normalized(); rama(P[-1 - (j % 2) * (prof > 1)], q, largo * r.uniform(.6, .78), g * .5, prof - 1)
        puntas.append(P[-1])
    rama(mathutils.Vector((0, 0, -.1)), mathutils.Vector((r.uniform(-.12, .12), 0, 1)), alto * .42, .17, 3)
    V, F = [], []
    for p in puntas:
        R = r.uniform(.6, 1.)
        for _ in range(520):
            u = mathutils.Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .75))); u = p + u.normalized() * R * r.random() ** .45; q = mathutils.Euler((r.uniform(0, 6.28), r.uniform(0, 6.28), r.uniform(0, 6.28))).to_matrix(); k = r.uniform(.024, .046); i = len(V); V += [tuple(u + q @ mathutils.Vector(v) * k) for v in ((-.6, -1, 0), (.6, -1, .15), (.75, .4, .1), (0, 1.1, 0), (-.75, .4, .1))]; F.append((i, i + 1, i + 2, i + 3, i + 4))
    m = bpy.data.meshes.new('copa'); m.from_pydata(V, [], F); return c, m
def e_jacarandas():
    """Paseo entre jacarandas en flor: caen pétalos y el sol entra por detrás."""
    global PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO
    PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO = 12., 1, 1.55, 96, 24, 9; BRUMA.update(color='ffcdbd', fuerza=.95); cielo([(0, 'ffe0c4'), (.08, 'ffc3b4'), (.25, 'eaa3c2'), (.5, 'a98fd6'), (1, '7f7fd0')], 'ffe3dc', .6, fuerza=1.05)
    tr = mate('5b4458', .85, d1=70); flor = [mate(c, .6, 0, d1=75, transl=.45) for c in ('b38cf0', 'c79bf2', 'e3a3df')]; A = [arbol(k + 3, None) for k in range(4)]
    for m in range(4): A[m][1].materials.append(flor[m % 3]); A[m][0].materials.append(tr)
    B = [(lado, k * 6. + (1.5 if lado > 0 else 4.4), random.choice(range(4)), random.uniform(0, 6.28), random.uniform(.9, 1.15)) for lado in (-1, 1) for k in range(2)]
    for lado, y0, k, g, e in B:
        for j in range(-1, 6): o = objeto(A[k][0], loc=(lado * 3.1, y0 + j * PASO, 0), rot=(0, 0, g), esc=e); objeto(A[k][1], padre=o)
    # suelo: camino claro con pétalos, hierba a los lados
    m = bpy.data.materials.new('suelo'); n, L = nodos(m); p = n('BsdfPrincipled'); p.inputs['Roughness'].default_value = .9; g = n('NewGeometry').outputs['Position']; s = n('SeparateXYZ'); L(g, s.inputs[0]); z = n('TexNoise'); z.inputs['Scale'].default_value = 1.3; z.inputs['Detail'].default_value = 5; cb = n('CombineXYZ'); L(s.outputs[0], cb.inputs[0])
    ang = mates(n, L, 'MULTIPLY', s.outputs[1], 2 * math.pi / PASO)                # el dibujo del suelo también se repite cada paso
    for i, op in ((1, 'SINE'), (2, 'COSINE')): L(mates(n, L, 'MULTIPLY', mates(n, L, op, ang, None), PASO / 6.283), cb.inputs[i])
    L(cb.outputs[0], z.inputs['Vector']); an = mates(n, L, 'ADD', mates(n, L, 'ABSOLUTE', s.outputs[0], None), mates(n, L, 'MULTIPLY', z.outputs[0], 1.2)); camino = rango(n, L, an, 1.75, 2.15, 1, 0, True); col = mezcla(n, L, camino, '6f8d5d', 'd9bba6'); col = mezcla(n, L, mates(n, L, 'MULTIPLY', rango(n, L, z.outputs[0], .5, .62), .8), col, 'b795e6'); L(col, p.inputs['Base Color']); bruma(n, L, p.outputs[0], 14, 80, .95); objeto(malla(lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=200)), m, (0, 100, 0))
    # briznas y pétalos caídos
    def matas(b):
        for _ in range(26):
            a, d, h = random.uniform(0, 6.28), random.uniform(0, .16), random.uniform(.12, .3); x, y = d * math.cos(a), d * math.sin(a); w = .008; q = [b.verts.new(v) for v in ((x - w, y, 0), (x + w, y, 0), (x + .4 * h * math.cos(a), y + .4 * h * math.sin(a), h))]; b.faces.new(q)
    hi = [malla(matas) for _ in range(3)]; mh = mate('7fa368', .8, d1=70, transl=.4, varia=.35)
    for i, s_, Y in repetidos(150, 40, 0):
        x = random.choice((-1, 1)) * (1.75 + 4.5 * s_ ** 1.7); a, e = random.uniform(0, 6.3), random.uniform(.8, 1.5)
        for y in Y: objeto(hi[i % 3], mh, (x, y, 0), (0, 0, a), e)
    h = HOJA(); pe = mate('c9a2f5', .6, d1=80, transl=.4, varia=.3)
    for i, s_, Y in repetidos(230, 30, 0):
        x, a, e = random.gauss(0, 1.7), random.uniform(0, 6.3), random.uniform(.02, .04)
        for y in Y: objeto(h, pe, (x, y, .012), (random.uniform(-.3, .3), random.uniform(-.3, .3), a), e)
    caen(h, pe, 34, 5., 1, 3.2, (.022, .04), hasta=26); motas(12, 'fff0d0', 4., 4, 3); sol('ffe0b4', 1.6, 20, 34, lampara=('ffd0a6', 5.), giro=5, alt=17); relleno('d8c4ff', 300)
def e_nubes():
    """Volar despacio sobre un mar de nubes al amanecer."""
    global PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO
    PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO = 40., 1, 5.2, 89, 24, 30; BRUMA.update(color='ffc4b2', fuerza=1.); cielo(ALBA, 'ffdcd6', .6, .5, 1.)
    mt = bpy.data.materials.new('n'); n, L = nodos(mt); p = n('BsdfPrincipled'); p.inputs['Base Color'].default_value = lin('fff2f3'); p.inputs['Roughness'].default_value = 1; p.inputs['Specular IOR Level'].default_value = 0; p.inputs['Subsurface Weight'].default_value = .85; p.inputs['Subsurface Radius'].default_value = (1., .55, .5); p.inputs['Subsurface Scale'].default_value = 1.2
    lw = n('LayerWeight'); lw.inputs[0].default_value = .5; z = n('TexNoise'); z.inputs['Scale'].default_value = 2.6; z.inputs['Detail'].default_value = 5; L(n('TexCoord').outputs['Object'], z.inputs['Vector']); f = rango(n, L, mates(n, L, 'ADD', lw.outputs['Facing'], mates(n, L, 'MULTIPLY', z.outputs[0], .35)), .72, 1.02, 0, 1, True); tr = n('BsdfTransparent'); q = n('MixShader'); L(f, q.inputs[0])
    # borde deshilachado: transparente de canto; y la bruma, antes de transparentar
    e = n('Emission'); e.inputs[0].default_value = lin(BRUMA['color']); e.inputs[1].default_value = BRUMA['fuerza']; m0 = n('MixShader'); L(rango(n, L, n('CameraData').outputs['View Distance'], 22, 150, 0, .96, True), m0.inputs[0]); L(p.outputs[0], m0.inputs[1]); L(e.outputs[0], m0.inputs[2]); L(m0.outputs[0], q.inputs[1]); L(tr.outputs[0], q.inputs[2]); L(q.outputs[0], sale(n))
    def bocado(k):
        def f(b):
            bmesh.ops.create_icosphere(b, subdivisions=5, radius=1)
            for v in b.verts: d = sum(g * abs(mathutils.noise.noise(v.co * e + mathutils.Vector((k * 9, 0, 0)))) for e, g in ((1.1, .55), (2.4, .3), (5., .13))); v.co *= .78 + d
        return malla(f)
    P = [bocado(k) for k in range(5)]; [m.materials.append(mt) for m in P]
    for i, s_, Y in repetidos(330, 175, -14):
        x = random.choice((-1, 1)) * (1 + 62 * s_ ** 1.5); r = random.uniform(1.5, 3.4) * (1 + abs(x) / 32); zz = -1.7 - r * .55 + 1.9 * min(1, abs(x) / 9) + random.uniform(-.7, .7) + abs(x) * .035; g = tuple(random.uniform(0, 6.3) for _ in 'xyz'); es = (r * random.uniform(1., 1.35), r, r * random.uniform(.62, .8))
        for y in Y: objeto(P[i % 5], None, (x, y, zz), (0, 0, g[2]), es)
    fondo = objeto(malla(lambda b: bmesh.ops.create_grid(b, x_segments=1, y_segments=1, size=400)), mate('e9c9dc', 1., d0=20, d1=130, tope=.97), (0, 150, -3.4)); lav = mate('fff1ea', .4, .3, d0=30, d1=170)
    for k in range(0, 5): arco(26 + k * PASO, 0, 5.4, 15.5, .62, lav)
    motas(8, 'fff0d8', 3., 9, 6, (.01, .02)); sol('ffd9a8', 1.8, 17, 12, lampara=('ffb48e', 4.6), giro=9, alt=9); relleno('b7a5ff', 1500, (-14, -8, 26), (45, 0, -35), 26)
def e_mar():
    """Olas largas que llegan despacio, con el sol bajo. Las frecuencias son exactas para el bucle."""
    global PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO
    PASO, VUELTAS, ALTURA, MIRA, LENTE, FOCO = 1., 0, 2.1, 91.5, 28, 16; import numpy as np; BRUMA.update(color='ffbba8', fuerza=.95); cielo(ALBA, 'ffd6d0', .8, .3, 1.)
    X, Y = 420, 620; u = np.linspace(-1, 1, X + 1); j = np.linspace(0, 1, Y + 1); yy = -3 + 260 * j ** 2.4; gx = np.outer(6 + yy * .85, u); gy = np.repeat(yy[:, None], X + 1, 1); r = np.random.default_rng(5); O = []
    for lam, a, nk in ((26, .34, 3), (17, .2, 4), (11, .12, 5), (6.5, .06, 7), (4.1, .034, 9), (2.4, .017, 12), (1.45, .009, 15), (.9, .005, 19)):
        for q in range(2 if lam > 8 else 4): an = r.normal(0, .22 if lam > 8 else .55); k = 2 * math.pi / lam; O.append((k * math.sin(an), k * math.cos(an), a * r.uniform(.6, 1.1), 2 * math.pi * nk / T, r.uniform(0, 6.28), .8 if lam > 3 else .5))
    m = bpy.data.meshes.new('mar'); I = np.arange((X + 1) * Y).reshape(Y, X + 1)[:, :-1].ravel(); m.from_pydata(np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], 1).tolist(), [], np.stack([I, I + 1, I + X + 2, I + X + 1], 1).tolist()); [setattr(q, 'use_smooth', True) for q in m.polygons]
    at = m.attributes.new('espuma', 'FLOAT', 'POINT'); mt = bpy.data.materials.new('mar'); n, L = nodos(mt); p = n('BsdfPrincipled'); at2 = n('Attribute'); at2.attribute_name = 'espuma'; g = n('NewGeometry').outputs['Position']; z = n('TexNoise', noise_dimensions='4D'); z.inputs['Scale'].default_value = 2.4; z.inputs['Detail'].default_value = 6; L(g, z.inputs['Vector']); CADA.append(lambda t: setattr(z.inputs['W'], 'default_value', .12 * t)); fo = mates(n, L, 'MULTIPLY', at2.outputs['Fac'], rango(n, L, z.outputs[0], .48, .66)); L(mezcla(n, L, fo, '33407f', 'fff1ec'), p.inputs['Base Color']); L(rango(n, L, fo, 0, 1, .09, .8), p.inputs['Roughness']); p.inputs['IOR'].default_value = 1.45; p.inputs['Specular IOR Level'].default_value = .7; bruma(n, L, p.outputs[0], 40, 250, .88); o = objeto(m, mt)
    q2 = n('Bump'); q2.inputs['Strength'].default_value = .1; q2.inputs['Distance'].default_value = .05; L(z.outputs[0], q2.inputs['Height']); L(q2.outputs[0], p.inputs['Normal'])
    def olas(t):
        zz = np.zeros_like(gx); dx = np.zeros_like(gx); dy = np.zeros_like(gx); jac = np.zeros_like(gx)
        for kx, ky, a, w, f, q in O:
            fade = np.clip(1.6 - yy * math.hypot(kx, ky) / 90, 0, 1)[:, None]; th = kx * gx + ky * gy + w * t + f; s, c = np.sin(th), np.cos(th); kk = math.hypot(kx, ky); zz += a * c * fade; dx -= q * a * kx / kk * s * fade; dy -= q * a * ky / kk * s * fade; jac += q * a * kk * c * fade
        co = np.stack([gx + dx, gy + dy, zz], -1).astype(np.float32).ravel(); m.vertices.foreach_set('co', co); at.data.foreach_set('value', np.clip((jac - .26) * 3.2, 0, 1).astype(np.float32).ravel()); m.update()
    CADA.append(olas); motas(20, 'ffe0c0', 3., 5, 5); sol('ffc98f', 1.8, 15, 8, lampara=('ffb08a', 3.6), giro=6, alt=7); relleno('a99aff', 500, (-10, -6, 14), (48, 0, -35), 20)
def e_lluvia():
    """Lluvia mansa sobre el agua al atardecer, entre los arcos: cada gota abre su círculo."""
    global ALTURA, MIRA
    ALTURA, MIRA = 1.5, 93; BRUMA.update(color='b99bd0', fuerza=.75); cielo([(0, 'e3b0c4'), (.06, 'cc9ac6'), (.2, 'a386c4'), (.45, '7a6bb0'), (1, '564f94')], 'cdb4dc', .9, fuerza=.75); ag = agua('2a2356', .8, d0=16, d1=80, tope=.9); mar = mate('f3ebff', .32, .25, d0=9, d1=60)
    for i in range(-1, 11): arco(3.6 + i * PASO, 0, 2.35, 6.1, .3, mar)
    for i, s, Y in repetidos(3, 45):
        for y in Y: cuenco((-1 if i % 2 else 1) * (1.2 + .5 * s), y, .21, 6., y < 32)
    def anillo(b):
        R = [(.82, 0), (.93, .55), (1., 1.), (1.07, .55), (1.2, 0)]; P = [[b.verts.new((r * math.cos(a), r * math.sin(a), h)) for r, h in R] for a in [2 * math.pi * i / 40 for i in range(40)]]
        for i in range(40):
            for k in range(4): b.faces.new((P[i][k], P[i][k + 1], P[(i + 1) % 40][k + 1], P[(i + 1) % 40][k]))
    an, go = malla(anillo), malla(lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=6, radius1=1, radius2=.3, depth=1)); ma = ag.data.materials[0]; mg = bpy.data.materials.new('g'); n, L = nodos(mg); e = n('Emission'); e.inputs[0].default_value = lin('efe4ff'); e.inputs[1].default_value = .9; tr = n('BsdfTransparent'); mx = n('MixShader'); mx.inputs[0].default_value = .22; L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], sale(n)); vida = 1.4
    for i, s, Y in repetidos(230, 22, 0):
        x, f, rep = random.uniform(-4.5, 4.5), random.random(), random.choice((3, 4, 5)); per = T / rep; R = random.uniform(.16, .34)
        for y in Y:
            a, g = objeto(an, ma, (x, y, .001)), objeto(go, mg, (x, y, 5)); g.visible_shadow = False
            def cae(t, a=a, g=g, f=f, per=per, R=R):
                q = (t / per + f) % 1 * per; k = q / vida; viva = k < 1; a.scale = (.05 + R * k, .05 + R * k, max(1e-4, .011 * min(1, k * 5) * (1 - k) ** 1.3)) if viva else (1e-4,) * 3; h = (per - q) * 7.5; g.location.z = h + .1; g.scale = (.0026, .0026, .34) if h < 7 else (1e-5,) * 3
            CADA.append(cae)
    colinas(((90, 9, '6e5a9c'), (130, 16, '8570b0'))); relleno('cdb8ff', 420); sol('ffd3cf', 1.05, 10, 9, lampara=('ffc9c0', .9), alt=12)
globals()['e_' + E]()
# ---------- cámara e imagen
ca = bpy.data.cameras.new('c'); ca.lens = LENTE; ca.sensor_fit = 'VERTICAL'; ca.sensor_height = 36; ca.clip_end = 2000; ca.dof.use_dof = True; ca.dof.aperture_fstop = 1.8; ca.dof.focus_distance = FOCO; ojo = objeto(ca); S.camera = ojo; w = 2 * math.pi / T
CADA.append(lambda t: (setattr(ojo, 'location', (.1 * math.sin(w * t), camara_y(t) - 2, ALTURA + .07 * math.sin(2 * w * t))), setattr(ojo, 'rotation_euler', (math.radians(MIRA + .25 * math.sin(w * t + 1)), 0, math.radians(.35 * math.sin(w * t))))))
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.diffuse_bounces = 2; C.glossy_bounces = 3; C.transmission_bounces = 2; C.transparent_max_bounces = 14; C.sample_clamp_indirect = 4; C.caustics_reflective = C.caustics_refractive = False; R.use_persistent_data = False
R.resolution_x, R.resolution_y, R.resolution_percentage = W, H, 100; R.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .25
Q = [int(x) for x in CUALES.split(',')] if '-' not in CUALES else list(range(int(CUALES.split('-')[0]), int(CUALES.split('-')[1].split('/')[0]) + 1, int((CUALES.split('/') + ['1'])[1])))
os.makedirs(SAL, exist_ok=True)
for f in Q:
    d = f'{SAL}/{f:04d}.png'
    if os.path.exists(d): continue
    t0 = time.time(); [g(f / FPS) for g in CADA]; bpy.context.view_layer.update(); R.filepath = d; bpy.ops.render.render(write_still=True); print('FOTO', E, f, round(time.time() - t0, 1), flush=True)
