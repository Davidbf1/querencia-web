"""El camino de los arcos: agua quieta, arcos de Querencia y cuencos de luz; la cámara avanza al paso de una respiración y la noche morada se hace amanecer rosa.
python arcos.py <ancho> <alto> <muestras> <fotogramas…|a-b/paso> <salida>"""
import bpy, math, sys, random
W, H, SPP, CUALES, SAL = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
N, FPS = 288, 24                                              # 12 segundos
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.frame_start, S.frame_end = 0, N; S.render.fps = FPS
lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (0, 2, 4)) + (1.,)
random.seed(3)
def clave(o, prop, f, v, idx=-1): setattr(o, prop, v); o.keyframe_insert(prop, frame=f, index=idx)
def nodos(m): m.use_nodes = True; t = m.node_tree; t.nodes.clear(); return t, (lambda k, **p: [n := t.nodes.new(k), [setattr(n, a, b) for a, b in p.items()]][0]), t.links.new
# ---------- cielo: cambia de la noche al amanecer
w = bpy.data.worlds.new('cielo'); S.world = w; t, n, L = nodos(w)
co = n('ShaderNodeTexCoord'); sep = n('ShaderNodeSeparateXYZ'); L(co.outputs['Generated'], sep.inputs[0])
def rampa(paradas):
    r = n('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'EASE'; e = r.color_ramp.elements
    while len(e) > 1: e.remove(e[0])
    e[0].position, e[0].color = paradas[0][0], lin(paradas[0][1])
    for p, c in paradas[1:]: k = e.new(p); k.color = lin(c)
    L(sep.outputs['Z'], r.inputs[0]); return r
noche = rampa([(0, '7a4d9e'), (.05, '5a3f96'), (.16, '3a2a78'), (.4, '1f1650'), (1, '110b33')])
alba = rampa([(0, 'ffd9b8'), (.04, 'ffb3a6'), (.12, 'f590b0'), (.27, 'c481c8'), (.45, '7a66c0'), (1, '4b459c')])
mz = n('ShaderNodeMix', data_type='RGBA'); L(noche.outputs[0], mz.inputs[6]); L(alba.outputs[0], mz.inputs[7])
for f, v in ((0, .12), (150, .55), (N, 1.)): clave(mz.inputs[0], 'default_value', f, v)
# nubes finas, estiradas, teñidas de rosa
mp = n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 9); L(co.outputs['Generated'], mp.inputs[0]); nu = n('ShaderNodeTexNoise', noise_dimensions='4D'); nu.inputs['Scale'].default_value = 2.1; nu.inputs['Detail'].default_value = 7; nu.inputs['Distortion'].default_value = .5; L(mp.outputs[0], nu.inputs['Vector'])
for f, v in ((0, 2.), (N, 2.12)): clave(nu.inputs['W'], 'default_value', f, v)
rn = n('ShaderNodeMapRange'); rn.inputs[1].default_value, rn.inputs[2].default_value = .5, .78; L(nu.outputs[0], rn.inputs[0]); al = n('ShaderNodeMapRange'); al.inputs[1].default_value, al.inputs[2].default_value = .02, .14; L(sep.outputs['Z'], al.inputs[0])
mu = n('ShaderNodeMath', operation='MULTIPLY'); L(rn.outputs[0], mu.inputs[0]); L(al.outputs[0], mu.inputs[1]); mu2 = n('ShaderNodeMath', operation='MULTIPLY'); mu2.inputs[1].default_value = .75; L(mu.outputs[0], mu2.inputs[0])
col = n('ShaderNodeMix', data_type='RGBA'); col.inputs[6].default_value = lin('6a4a9c'); col.inputs[7].default_value = lin('ffc4c9'); [clave(col.inputs[0], 'default_value', f, v) for f, v in ((0, 0.), (N, 1.))]
cn = n('ShaderNodeMix', data_type='RGBA'); L(mu2.outputs[0], cn.inputs[0]); L(mz.outputs[2], cn.inputs[6]); L(col.outputs[2], cn.inputs[7])
# estrellas que se apagan
vo = n('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 150; L(co.outputs['Generated'], vo.inputs['Vector']); es = n('ShaderNodeMapRange'); es.inputs[1].default_value, es.inputs[2].default_value, es.inputs[3].default_value, es.inputs[4].default_value = .0, .055, 1., 0.; L(vo.outputs['Distance'], es.inputs[0])
az = n('ShaderNodeSeparateColor'); L(vo.outputs['Color'], az.inputs[0]); po = n('ShaderNodeMath', operation='POWER'); po.inputs[1].default_value = 5; L(az.outputs[0], po.inputs[0]); e1 = n('ShaderNodeMath', operation='MULTIPLY'); L(es.outputs[0], e1.inputs[0]); L(po.outputs[0], e1.inputs[1]); e2 = n('ShaderNodeMath', operation='MULTIPLY'); L(e1.outputs[0], e2.inputs[0]); [clave(e2.inputs[1], 'default_value', f, v) for f, v in ((0, 2.2), (130, .5), (200, 0.))]
e3 = n('ShaderNodeMath', operation='MULTIPLY'); L(e2.outputs[0], e3.inputs[0]); L(al.outputs[0], e3.inputs[1])
su = n('ShaderNodeMix', data_type='RGBA', blend_type='ADD'); su.inputs[0].default_value = 1; L(cn.outputs[2], su.inputs[6]); L(e3.outputs[0], su.inputs[7]); bg = n('ShaderNodeBackground'); L(su.outputs[2], bg.inputs[0]); [clave(bg.inputs[1], 'default_value', f, v) for f, v in ((0, .55), (N, 1.05))]
L(bg.outputs[0], n('ShaderNodeOutputWorld').inputs[0])
# ---------- bruma: lo lejano se tiñe del color del horizonte (barato y sin ruido)
def bruma(t, n, L, sh, d0=14, d1=95, tope=.93):
    c = n('ShaderNodeCameraData'); r = n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = d0, d1, tope; L(c.outputs['View Distance'], r.inputs[0]); q = n('ShaderNodeMix', data_type='RGBA'); q.inputs[6].default_value, q.inputs[7].default_value = lin('5f4499'), lin('ffc3b0'); [clave(q.inputs[0], 'default_value', f, v) for f, v in ((0, .05), (150, .5), (N, 1.))]
    e = n('ShaderNodeEmission'); L(q.outputs[2], e.inputs[0]); [clave(e.inputs[1], 'default_value', f, v) for f, v in ((0, .5), (N, .95))]; m = n('ShaderNodeMixShader'); L(r.outputs[0], m.inputs[0]); L(sh, m.inputs[1]); L(e.outputs[0], m.inputs[2]); L(m.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
def mate(nombre, color, rug=.5, sss=0., brillo=None, **k):
    m = bpy.data.materials.new(nombre); t, n, L = nodos(m); p = n('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = lin(color); p.inputs['Roughness'].default_value = rug; p.inputs['Subsurface Weight'].default_value = sss
    if sss: p.inputs['Subsurface Radius'].default_value = (.3, .15, .1); p.inputs['Subsurface Scale'].default_value = .25
    if brillo: p.inputs['Emission Color'].default_value = lin(brillo[0]); p.inputs['Emission Strength'].default_value = brillo[1]
    bruma(t, n, L, p.outputs[0], **k); return m
# ---------- agua
bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 100, 0)); ag = bpy.context.object; m = bpy.data.materials.new('agua'); t, n, L = nodos(m); p = n('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value = lin('2a1f57'); p.inputs['Roughness'].default_value = .035; p.inputs['IOR'].default_value = 1.6; p.inputs['Specular IOR Level'].default_value = .85
g = n('ShaderNodeNewGeometry'); alt = None
for esc, fz, d in ((.55, .5, 2), (2.6, .28, 3)):
    q = n('ShaderNodeTexNoise', noise_dimensions='4D'); q.inputs['Scale'].default_value = esc; q.inputs['Detail'].default_value = d; mpp = n('ShaderNodeMapping'); mpp.inputs['Scale'].default_value = (1, .45, 1); L(g.outputs['Position'], mpp.inputs[0]); L(mpp.outputs[0], q.inputs['Vector']); [clave(q.inputs['W'], 'default_value', f, v) for f, v in ((0, 0.), (N, 1.6))]
    b = n('ShaderNodeBump'); b.inputs['Strength'].default_value = fz * .32; b.inputs['Distance'].default_value = .06; L(q.outputs[0], b.inputs['Height'])
    if alt: L(alt.outputs[0], b.inputs['Normal'])
    alt = b
L(alt.outputs[0], p.inputs['Normal']); bruma(t, n, L, p.outputs[0], d0=25, d1=150, tope=.8); ag.data.materials.append(m)
# ---------- arcos: la forma del logo, un tubo de marfil
def arco(y, x, ancho, alto, gr, mat):
    c = bpy.data.curves.new('arco', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = gr; c.bevel_resolution = 10; c.use_fill_caps = True; s = c.splines.new('POLY'); P = [(-ancho, z) for z in [-.6 + (alto - ancho + .6) * i / 10 for i in range(10)]] + [(-ancho * math.cos(a), alto - ancho + ancho * math.sin(a)) for a in [math.pi * i / 48 for i in range(49)]] + [(ancho, z) for z in [-.6 + (alto - ancho + .6) * i / 10 for i in range(9, -1, -1)]]
    s.points.add(len(P) - 1)
    for q, (u, v) in zip(s.points, P): q.co = (u, 0, v, 1)
    s.use_smooth = True; o = bpy.data.objects.new('arco', c); o.location = (x, y, 0); c.materials.append(mat); S.collection.objects.link(o); return o
marfil, lav = mate('marfil', 'fff3ea', .38, .25), mate('lavanda', 'e6dcff', .38, .25)
for i in range(9): arco(5 + i * 7.2, 0, 2.35, 6.1, .3, marfil if i % 2 else lav)
# ---------- cuencos de luz que flotan
cu = mate('cuenco', 'ffd3bd', .45, .35, d1=120); luz = bpy.data.materials.new('luz'); t, n, L = nodos(luz); e = n('ShaderNodeEmission'); e.inputs[0].default_value = lin('ffb27a'); [clave(e.inputs[1], 'default_value', f, v) for f, v in ((0, 16.), (N, 6.))]; L(e.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
for i in range(15):
    lado = -1 if i % 2 else 1; x, y = lado * (1.25 + .35 * random.random()), 3.2 + i * 3.7 + random.uniform(-.5, .5); r = random.uniform(.2, .27)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y, 0)); o = bpy.context.object; me = o.data
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > .002], context='VERTS'); b.to_mesh(me); b.free(); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = -.022; bv = o.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3; me.materials.append(cu); [setattr(f, 'use_smooth', True) for f in me.polygons]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r * .36, location=(0, 0, -r * .22)); lz = bpy.context.object; lz.data.materials.append(luz); lz.parent = o
    pl = bpy.data.lights.new('p', 'POINT'); pl.color = lin('ffb27a')[:3]; pl.shadow_soft_size = .1; [clave(pl, 'energy', f, v) for f, v in ((0, 14.), (N, 5.))]; po = bpy.data.objects.new('p', pl); po.location = (0, 0, .16); po.visible_glossy = False; po.parent = o; S.collection.objects.link(po)
    a, fase = .016, random.uniform(0, 6.28)
    for f in range(0, N + 1, 12): o.location.z = .15 + a * math.sin(f / FPS * 1.5 + fase); o.rotation_euler = (.03 * math.sin(f / FPS * 1.1 + fase), .03 * math.cos(f / FPS * 1.3 + fase), 0); o.keyframe_insert('location', index=2, frame=f); o.keyframe_insert('rotation_euler', frame=f)
# ---------- motas de luz en el aire
mo = bpy.data.materials.new('mota'); t, n, L = nodos(mo); e = n('ShaderNodeEmission'); e.inputs[0].default_value = lin('ffd9b0'); [clave(e.inputs[1], 'default_value', f, v) for f, v in ((0, 7.), (150, 4.), (N, 1.6))]; L(e.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1); base = bpy.context.object; base.data.materials.append(mo); mm = base.data; base.location = (0, -50, -50)
for i in range(90):
    o = bpy.data.objects.new('m', mm); S.collection.objects.link(o); k = random.uniform(.004, .0095); o.scale = (k, k, k); x0, y0, z0 = random.uniform(-3.4, 3.4), random.uniform(0, 45), random.uniform(.4, 5); f1, f2 = random.uniform(0, 6.3), random.uniform(0, 6.3)
    for f in range(0, N + 1, 24): q = f / FPS; o.location = (x0 + .22 * math.sin(q * .5 + f1), y0 + .15 * math.cos(q * .4 + f2), z0 + .03 * q + .12 * math.sin(q * .6 + f2)); o.keyframe_insert('location', frame=f)
# ---------- colinas lejanas
import mathutils
for k, (y, al_, c) in enumerate(((120, 9, '6a5398'), (165, 17, '7d66ac'), (215, 27, '9179bd'))):
    V, F = [], []; X = 120
    for i in range(X + 1): x = -150 + 300 * i / X; z = al_ * (.35 + .65 * (mathutils.noise.noise((x * .017 + k * 9, k * 3.1, 0)) + .5)) * (.35 + .65 * min(1, abs(x) / 55)) + .5 * mathutils.noise.noise((x * .12, k, 1)); V += [(x, y, -2), (x, y, max(.3, z))]
    F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(X)]; me = bpy.data.meshes.new('c'); me.from_pydata(V, [], F); o = bpy.data.objects.new('c', me); me.materials.append(mate('col%d' % k, c, 1., d0=40, d1=300, tope=.9)); S.collection.objects.link(o)
# ---------- sol que asoma al fondo del camino, y su luz
sol = bpy.data.materials.new('sol'); t, n, L = nodos(sol); e = n('ShaderNodeEmission'); e.inputs[0].default_value = lin('ffe2c0'); [clave(e.inputs[1], 'default_value', f, v) for f, v in ((0, .6), (N, 7.))]; L(e.outputs[0], n('ShaderNodeOutputMaterial').inputs[0])
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=13, fill_type='NGON', location=(0, 260, -14), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.data.materials.append(sol); [clave(o, 'location', f, (0, 260, z)) for f, z in ((0, -15), (90, -12), (N, 7))]
la = bpy.data.lights.new('sol', 'SUN'); la.angle = .06; la.color = lin('ffb894')[:3]; [clave(la, 'energy', f, v) for f, v in ((0, 0.), (100, .5), (N, 3.6))]; lo = bpy.data.objects.new('sol', la); lo.rotation_euler = (math.radians(-83), 0, math.radians(7)); lo.visible_glossy = False; S.collection.objects.link(lo)
re = bpy.data.lights.new('r', 'AREA'); re.size = 14; re.energy = 260; re.color = lin('b9a4ff')[:3]; ro = bpy.data.objects.new('r', re); ro.location = (-7, -5, 9); ro.rotation_euler = (math.radians(52), 0, math.radians(-38)); ro.visible_glossy = False; S.collection.objects.link(ro)
# ---------- cámara: avanza sin cortes, muy despacio, y respira
ca = bpy.data.cameras.new('c'); ca.lens = 25; ca.sensor_fit = 'VERTICAL'; ca.sensor_height = 36; ca.dof.use_dof = True; ca.dof.aperture_fstop = 1.6; ca.dof.focus_distance = 11; co_ = bpy.data.objects.new('c', ca); S.collection.objects.link(co_); S.camera = co_
suave = lambda u: u * u * (3 - 2 * u)
for f in range(0, N + 1, 6): u = f / N; co_.location = (0, -2.2 + 21 * (.75 * u + .25 * suave(u)), 1.55 + .07 * math.sin(f / FPS * 2 * math.pi / 6) + .35 * suave(u)); co_.rotation_euler = (math.radians(92.5 + 2.2 * suave(u)), 0, 0); co_.keyframe_insert('location', frame=f); co_.keyframe_insert('rotation_euler', frame=f)
# ---------- imagen
R = S.render; R.engine = 'CYCLES'; C = S.cycles; C.device = 'CPU'; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .03; C.use_denoising = True; C.denoiser = 'OPENIMAGEDENOISE'; C.max_bounces = 5; C.diffuse_bounces = 2; C.glossy_bounces = 3; C.transmission_bounces = 2; C.sample_clamp_indirect = 4; C.caustics_reflective = C.caustics_refractive = False; R.use_persistent_data = True
R.resolution_x, R.resolution_y, R.resolution_percentage = W, H, 100; R.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = .25; R.use_motion_blur = False
Q = [int(x) for x in CUALES.split(',')] if '-' not in CUALES else list(range(int(CUALES.split('-')[0]), int(CUALES.split('-')[1].split('/')[0]) + 1, int((CUALES.split('/') + ['1'])[1])))
import os, time
for f in Q:
    d = f'{SAL}/{f:04d}.png'
    if os.path.exists(d): continue
    t0 = time.time(); S.frame_set(f); R.filepath = d; bpy.ops.render.render(write_still=True); print('FOTO', f, round(time.time() - t0, 1), flush=True)
