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
    """Par canónico: sin «~» delante (si lo hay, se refleja todo) y en orden; el resto se saca con espejo/reversa."""
    a, b = norm(a), norm(b)
    if a.endswith('~'): a, b = norm(gira(a)), norm(gira(b))
    x, y = sorted([a, b])
    if x.endswith('~'): x, y = sorted([norm(gira(x)), norm(gira(y))])
    return x, y
# Profesores dibujados: la de siempre ('', yoga y gimnasio) y otros que se generan después. La app elige el más parecido
# al personaje que haya escogido la persona (movil/src/components/video-dibujado.tsx).
PERSONAS = {
    '': ('the same serene woman in her thirties, long dark brown hair in a loose braid, warm olive skin, calm face with gentle expression', 'yoga gym', 'her'),
    'awa': ('the same serene woman in her thirties, deep dark brown skin, curly black hair tied up in a bun, calm face with gentle smile', 'yoga', 'her'),
    'wei': ('the same calm East Asian man in his thirties, short black hair, clean shaven, gentle expression', 'yoga', 'his'),
    'hugo': ('the same fit man in his thirties, fair skin, short blond hair, light stubble, friendly expression', 'gym', 'his'),
    'kofi': ('the same fit man in his thirties, dark brown skin, shaved head, short black beard, friendly expression', 'gym', 'his'),
    'freya': ('the same fit woman in her thirties, fair skin with freckles, long red hair in a ponytail, friendly expression', 'gym', 'her'),
}
ORDEN_PERSONAS = ['', 'awa', 'wei', 'hugo', 'kofi', 'freya']
PERSONA = os.environ.get('PERSONA', '')
def clips():
    tipos = PERSONAS[PERSONA][1]
    out = []
    for f in sorted(FORMAS):
        if not f.endswith('~'): out.append(('quieta', f))
    pares = sorted({canon(*k.split('>')) for k in DATOS['pares']})
    out += [('paso', a, b) for a, b in pares]
    out += [('gym', g) for g in sorted(GYM)]
    return [c for c in out if ('gym' if c[0] == 'gym' else 'yoga') in tipos]
def nombre(c): return {'quieta': lambda: 'quieta-' + c[1], 'paso': lambda: f'paso-{c[1]}__{c[2]}', 'gym': lambda: 'gym-' + c[1]}[c[0]]()

# ---------- Esqueleto OpenPose (perfil con un solo ojo/oreja; de frente con los dos) ----------
COL = [(255,0,0),(255,85,0),(255,170,0),(255,255,0),(170,255,0),(85,255,0),(0,255,0),(0,255,85),(0,255,170),(0,255,255),(0,170,255),(0,85,255),(0,0,255),(85,0,255),(170,0,255),(255,0,255),(255,0,170),(255,0,85)]
LIMBS = [(1,2),(1,5),(2,3),(3,4),(5,6),(6,7),(1,8),(8,9),(9,10),(1,11),(11,12),(12,13),(1,0),(0,14),(14,16),(0,15),(15,17)]
def dos(xs): return [xs[0], xs[0]] if len(xs) == 1 else xs
def puntos(p, S):
    E = S / 512 * 2.3; O = (S - 200 * E) / 2
    T = lambda xy: (O + xy[0] * E, O + xy[1] * E)
    cab, cue, cad = p['cabeza'], p['cuello'], p['cadera']
    br, pi = dos(p['brazos']), dos(p['piernas'])
    k = [None] * 18
    if p.get('frente'):
        k[0] = (cab[0], cab[1] + 3); k[14] = (cab[0] - 4, cab[1] - 2); k[15] = (cab[0] + 4, cab[1] - 2); k[16] = (cab[0] - 9, cab[1]); k[17] = (cab[0] + 9, cab[1])
        k[2] = (cue[0] - 12, cue[1] + 4); k[5] = (cue[0] + 12, cue[1] + 4); k[8] = (cad[0] - 8, cad[1]); k[11] = (cad[0] + 8, cad[1])
    else:
        # Hacia dónde mira: la cara va hacia el lado contrario de la nuca respecto al cuello.
        dx = 1 if cab[0] >= cue[0] else -1
        k[0] = (cab[0] + 7 * dx, cab[1] + 2); k[14] = (cab[0] + 4 * dx, cab[1] - 2); k[16] = (cab[0] - 4 * dx, cab[1])
        k[2] = (cue[0] - 2, cue[1] + 4); k[5] = (cue[0] + 2, cue[1] + 4); k[8] = (cad[0] - 2, cad[1]); k[11] = (cad[0] + 2, cad[1])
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
def mezcla(A, B, t):
    def seg(o, pa, pb, qa, qb, pref=0.0):
        (ang0, l0), (ang1, l1) = polar(pa, qa), polar(pb, qb)
        d = giro(ang0, ang1, pref); g, l = ang0 + d * t, l0 + (l1 - l0) * t
        return [o[0] + math.cos(g) * l, o[1] + math.sin(g) * l], d
    cad = [A['cadera'][i] + (B['cadera'][i] - A['cadera'][i]) * t for i in range(2)]
    cue, dt = seg(cad, A['cadera'], B['cadera'], A['cuello'], B['cuello'])
    r = {'frente': A.get('frente') if t < .5 else B.get('frente'), 'cadera': cad, 'cuello': cue,
         'cabeza': seg(cue, A['cuello'], B['cuello'], A['cabeza'], B['cabeza'], dt)[0]}
    bA, bB, pA, pB = dos(A['brazos']), dos(B['brazos']), dos(A['piernas']), dos(B['piernas'])
    r['brazos'] = []
    for i in range(2):
        codo, d = seg(cue, A['cuello'], B['cuello'], bA[i][0], bB[i][0])
        r['brazos'].append([codo, seg(codo, bA[i][0], bB[i][0], bA[i][1], bB[i][1], d)[0]])
    r['piernas'] = []
    for i in range(2):
        rod, d = seg(cad, A['cadera'], B['cadera'], pA[i][0], pB[i][0])
        r['piernas'].append([rod, seg(rod, pA[i][0], pB[i][0], pA[i][1], pB[i][1], d)[0]])
    return r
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
  'lateral': 'standing side bend, one arm reaching overhead', 'silla': 'chair pose, knees bent as if sitting, arms raised', 'diosa': 'goddess pose, wide squat, knees bent outward',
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
PESO = {'barra': ', holding a barbell', 'mancuernas': ', holding dumbbells', 'barra-alta': ', hanging from a pull-up bar', 'pecho': ', using a gym machine'}
MUJER = ('beautiful detailed watercolor and ink illustration of ' + PERSONAS[PERSONA][0] + ', '
         'natural proportions, expressive hands and feet, full body visible')
YOGA_P = MUJER + ', wearing a soft lavender fitted t-shirt and ' + ('light grey yoga pants' if PERSONAS[PERSONA][2] == 'his' else 'light grey yoga leggings') + ', barefoot on a sage green yoga mat, {d}, sunlit wooden yoga studio with large windows, plants and bamboo, detailed background, soft natural light'
GYM_P = MUJER + ', wearing a lavender sports t-shirt, ' + ('black training shorts' if PERSONAS[PERSONA][2] == 'his' else 'black leggings') + ' and white sneakers, doing {d} exercise{w}, bright modern gym with equipment and big windows, detailed background, soft light'
NEG = 'photo, photograph, 3d render, text, watermark, signature, extra limbs, extra arms, extra legs, extra fingers, missing limbs, deformed hands, bad anatomy, fused body, cropped, nsfw, nude, multiple people, flicker, blurry'
def desc(f): return YOGA.get(f.rstrip('~'), f.rstrip('~').replace('-', ' ')).replace(' her ', f' {PERSONAS[PERSONA][2]} ')

# ---------- Revisión automática: ¿la persona dibujada está en la postura que toca? ----------
UMBRAL = 0.09  # distancia media de las articulaciones (en fracción de la imagen); calibrado: bien ≈ 0.02–0.07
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

def main():
    import torch
    from diffusers import AnimateDiffControlNetPipeline, ControlNetModel, LCMScheduler, MotionAdapter
    from diffusers.utils import export_to_gif
    torch.set_num_threads(os.cpu_count() or 4)
    trozo, trozos = int(sys.argv[1]), int(sys.argv[2])
    solo = sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else None
    S = int(os.environ.get('LADO', 384))
    OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'videos')); os.makedirs(OUT, exist_ok=True)
    lista = [c for i, c in enumerate(clips()) if (nombre(c) in solo if solo else i % trozos == trozo)]
    HECHOS = os.environ.get('HECHOS', OUT)
    # Los que ya fallaron tres veces no se reintentan solos (se ven con el avatar); se pueden pedir con --solo.
    malos = set() if solo else {l.split()[0] for l in open(os.environ['FALLIDOS']) if l.strip()} if os.path.exists(os.environ.get('FALLIDOS', '')) else set()
    lista = [c for c in lista if nombre(c) not in malos and not os.path.exists(os.path.join(OUT, nombre(c) + '.mp4')) and not os.path.exists(os.path.join(HECHOS, nombre(c) + '.mp4'))]
    print(len(lista), 'clips', flush=True)
    if not lista: return
    adapter = MotionAdapter.from_pretrained('wangfuyun/AnimateLCM', torch_dtype=torch.float32)
    cn = ControlNetModel.from_pretrained('lllyasviel/control_v11p_sd15_openpose', torch_dtype=torch.float32)
    pipe = AnimateDiffControlNetPipeline.from_pretrained('Lykon/dreamshaper-8', motion_adapter=adapter, controlnet=cn, torch_dtype=torch.float32)
    pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config, beta_schedule='linear')
    pipe.load_lora_weights('wangfuyun/AnimateLCM', weight_name='AnimateLCM_sd15_t2v_lora.safetensors', adapter_name='lcm')
    pipe.set_adapters(['lcm'], [0.8])
    pipe.vae.enable_slicing()
    try: pipe.unet.set_attention_slice('auto')
    except Exception: pass
    pipe.enable_free_noise(context_length=16, context_stride=4)
    from controlnet_aux.open_pose import OpenposeDetector
    det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
    t0 = time.time(); presupuesto = float(os.environ.get('MINUTOS', 1e9)) * 60
    for c in lista:
        n = nombre(c)
        if c[0] == 'quieta':
            # Respirar en la postura: el pecho sube y baja una vez; el bucle no se corta (empieza y acaba igual).
            N = 16; p = FORMAS[c[1]]
            poses = [respira(p, (1 - math.cos(2 * math.pi * i / N)) / 2) for i in range(N)]
            prompt = YOGA_P.format(d=desc(c[1]) + ', breathing calmly')
        elif c[0] == 'paso':
            N = 16; a, b = FORMAS[c[1]], FORMAS[c[2]]
            poses = [mezcla(a, b, t) for t in curva(N)]
            prompt = YOGA_P.format(d=f'moving smoothly from {desc(c[1])} into {desc(c[2])}')
        else:
            # Una repetición completa: ida, un instante arriba, vuelta.
            N = 24; a, b = GYM[c[1]]
            ida = curva(12, 1)
            poses = [mezcla(a, b, t) for t in ida] + [mezcla(a, b, 1 - t) for t in ida]
            peso = a.get('peso') or b.get('peso') or ''
            prompt = GYM_P.format(d=GYM_TXT[c[1]], w=PESO.get(peso, ''))
        if time.time() - t0 > presupuesto:
            print('sin tiempo: se deja para la próxima vez', n, flush=True); break
        imgs = [esqueleto(p, S) for p in poses]
        # Hasta tres intentos (otra semilla y más fuerza del esqueleto); cada uno se revisa con un detector de posturas.
        bueno, notas = None, []
        for k, (semilla, fuerza) in enumerate([(1234 if c[0] != 'gym' else 4321, 1.0), (777, 1.25), (2024, 1.45)]):
            out = pipe(prompt=prompt, negative_prompt=NEG, conditioning_frames=imgs, num_frames=N, width=S, height=S, num_inference_steps=6, decode_chunk_size=2,
                       guidance_scale=1.5, controlnet_conditioning_scale=fuerza, generator=torch.Generator().manual_seed(semilla))
            fr = out.frames[0]
            nota = max(parecido(det, fr[i], poses[i], S) for i in (0, N // 4, N // 2, 3 * N // 4, N - 1))
            notas.append(round(nota, 3))
            if nota <= UMBRAL: bueno = fr; break
            if time.time() - t0 > presupuesto: break
        if bueno is None:
            print('MAL', n, notas, flush=True)
            with open(os.path.join(OUT, f'fallidos-{trozo}.txt'), 'a') as fh: fh.write(f'{n} {notas}\n')
            continue
        gif = os.path.join(OUT, n + '.gif'); export_to_gif(bueno, gif, fps=8)
        # De 8 a 24 fotogramas por segundo inventando los intermedios por flujo óptico: movimiento continuo.
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', gif, '-vf', 'minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1,format=yuv420p',
                        '-c:v', 'libx264', '-crf', '26', '-movflags', '+faststart', os.path.join(OUT, n + '.mp4')], check=True)
        os.remove(gif); print('ok', n, notas, flush=True)

def derivar(base, dest):
    """Saca cada vídeo que usa la app a partir de los clips canónicos: espejo (el otro lado) y/o al revés (de b a a)."""
    os.makedirs(dest, exist_ok=True)
    tareas = {}
    for f in FORMAS: tareas['quieta-' + f] = ('quieta-' + norm(f).rstrip('~'), norm(f).endswith('~'), False)
    for k in DATOS['pares']:
        a, b = k.split('>')
        for esp in (False, True):
            x, y = (norm(gira(a)), norm(gira(b))) if esp else (norm(a), norm(b))
            if (x, y) == canon(a, b): tareas[f'paso-{a}__{b}'] = (f'paso-{x}__{y}', esp, False); break
            if (y, x) == canon(a, b): tareas[f'paso-{a}__{b}'] = (f'paso-{y}__{x}', esp, True); break
    for g in GYM: tareas['gym-' + g] = ('gym-' + g, False, False)
    tipos = PERSONAS[PERSONA][1]
    tareas = {n: x for n, x in tareas.items() if ('gym' if n.startswith('gym-') else 'yoga') in tipos}
    hechos = 0
    for n, (c, esp, rev) in tareas.items():
        src, dst = os.path.join(base, c + '.mp4'), os.path.join(dest, n + '.mp4')
        if not os.path.exists(src) or os.path.exists(dst): continue
        vf = ','.join(x for x in ['hflip' if esp else '', 'reverse' if rev else ''] if x)
        cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-i', src] + (['-vf', vf, '-c:v', 'libx264', '-crf', '26', '-pix_fmt', 'yuv420p', '-movflags', '+faststart'] if vf else ['-c', 'copy']) + [dst]
        subprocess.run(cmd, check=True); hechos += 1
    json.dump(sorted(n for n in tareas if os.path.exists(os.path.join(dest, n + '.mp4'))), open(os.path.join(dest, 'lista.json'), 'w'))
    print(hechos, 'derivados de', len(tareas), flush=True)

if __name__ == '__main__':
    if sys.argv[1:2] == ['--derivar']: derivar(sys.argv[2], sys.argv[3])
    elif sys.argv[1:2] == ['--quedan']:
        # Cuántos clips faltan (ni hechos ni fallidos): para relanzar la generación sola hasta acabar.
        hechos = {f[:-4] for f in os.listdir(sys.argv[2])} if os.path.isdir(sys.argv[2]) else set()
        malos = {l.split()[0] for l in open(sys.argv[3]) if l.strip()} if os.path.exists(sys.argv[3]) else set()
        print(sum(1 for c in clips() if nombre(c) not in hechos and nombre(c) not in malos))
    elif sys.argv[1:2] == ['--siguiente']:
        i = ORDEN_PERSONAS.index(PERSONA); print(ORDEN_PERSONAS[i + 1] if i + 1 < len(ORDEN_PERSONAS) else 'fin')
    elif sys.argv[1:2] == ['--lista']: print('\n'.join(nombre(c) for c in clips())); print(len(clips()), file=sys.stderr)
    else: main()
