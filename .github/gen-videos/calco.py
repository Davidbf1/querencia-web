# Calcar el movimiento de un vídeo real: de un vídeo libre de Pexels (licencia que permite modificarlo) se sacan, fotograma a
# fotograma, el esqueleto (cómo se mueve el cuerpo) y la profundidad (dónde están la barra, las pesas, el banco o la máquina),
# y con eso se dibuja la acuarela. Así el movimiento es el de una persona real haciendo el ejercicio, no uno inventado.
# calcos/<ejercicio>.json: {url, pagina, autor, ini, fin, caja?}  (ini–fin: una repetición completa, en segundos)
import hashlib, json, math, os, subprocess, urllib.request

D = os.path.dirname(os.path.abspath(__file__))
CALCOS = os.path.join(D, 'calcos')
CACHE = os.path.expanduser('~/.cache/calcos')

# Qué buscar de cada ejercicio (en inglés, como lo nombra Pexels) y qué material tiene que verse en el dibujo.
EJ = {
    'abduccion': ('standing hip abduction exercise', ''),
    'aperturas': ('dumbbell chest fly bench', 'lying on a flat gym bench holding two dumbbells'),
    'arnold': ('arnold press dumbbell', 'holding two dumbbells'),
    'bicicleta': ('bicycle crunch exercise', 'lying on a yoga mat'),
    'bird-dog': ('bird dog exercise', 'on all fours on a yoga mat'),
    'colgado': ('dead hang pull up bar', 'hanging from a pull-up bar'),
    'cruce-poleas': ('cable crossover chest', 'pulling the handles of a cable crossover machine'),
    'crunch': ('crunch abs exercise mat', 'lying on a yoga mat'),
    'crunch-inverso': ('reverse crunch exercise', 'lying on a yoga mat'),
    'curl': ('dumbbell bicep curl', 'holding two dumbbells'),
    'curl-concentrado': ('concentration curl dumbbell', 'sitting on a gym bench holding a dumbbell'),
    'curl-fem': ('lying leg curl machine', 'lying face down on a leg curl machine'),
    'curl-predicador': ('preacher curl', 'sitting at a preacher curl bench holding a barbell'),
    'dead-bug': ('dead bug exercise', 'lying on a yoga mat'),
    'dominada': ('pull up exercise bar', 'hanging from a pull-up bar'),
    'elev-frontal': ('dumbbell front raise', 'holding two dumbbells'),
    'elev-lateral': ('dumbbell lateral raise', 'holding two dumbbells'),
    'elev-piernas': ('lying leg raise exercise', 'lying on a yoga mat'),
    'encogimientos': ('dumbbell shrug', 'holding two dumbbells'),
    'escaladores': ('mountain climbers exercise', 'on a yoga mat'),
    'ext-cabeza': ('overhead tricep extension dumbbell', 'holding one dumbbell overhead with both hands'),
    'ext-cuad': ('leg extension machine', 'sitting on a leg extension machine'),
    'ext-polea': ('tricep pushdown cable', 'pushing down the handle of a cable machine'),
    'face-pull': ('face pull cable', 'pulling a rope on a cable machine'),
    'flexiones': ('push up exercise', 'on a yoga mat'),
    'flexiones-declinadas': ('decline push up', 'feet on a bench'),
    'flexiones-inclinadas': ('incline push up bench', 'hands on a bench'),
    'flexiones-rodillas': ('knee push up', 'on a yoga mat'),
    'fondos': ('parallel bar dips', 'on parallel dip bars'),
    'fondos-banco': ('bench dips triceps', 'hands on a bench behind her'),
    'gato-vaca': ('cat cow stretch', 'on all fours on a yoga mat'),
    'goblet': ('goblet squat', 'holding one dumbbell at the chest'),
    'jalon': ('lat pulldown machine', 'sitting at a lat pulldown machine pulling the bar'),
    'marcha': ('high knees marching in place', ''),
    'pajaros': ('bent over reverse fly dumbbell', 'holding two dumbbells'),
    'pared': ('wall sit exercise', 'back against a wall'),
    'patada-gluteo': ('donkey kick glute exercise', 'on all fours on a yoga mat'),
    'patada-triceps': ('tricep kickback dumbbell', 'holding a dumbbell'),
    'pec-deck': ('pec deck machine', 'sitting on a pec deck machine'),
    'peso-muerto': ('barbell deadlift', 'holding a barbell'),
    'pike': ('pike push up', 'on a yoga mat'),
    'plancha': ('plank exercise', 'on a yoga mat'),
    'plancha-lateral': ('side plank exercise', 'on a yoga mat'),
    'prensa': ('leg press machine', 'sitting on a leg press machine'),
    'press-banca': ('barbell bench press', 'lying on a flat bench pressing a barbell'),
    'press-barra': ('barbell overhead press', 'holding a barbell'),
    'press-frances': ('skull crusher', 'lying on a bench holding a barbell'),
    'press-hombro': ('dumbbell shoulder press', 'holding two dumbbells'),
    'press-inclinado': ('incline dumbbell press', 'lying on an incline bench holding two dumbbells'),
    'press-mancuernas': ('dumbbell bench press', 'lying on a flat bench holding two dumbbells'),
    'puente': ('glute bridge exercise', 'lying on a yoga mat'),
    'pullover': ('dumbbell pullover', 'lying on a bench holding one dumbbell'),
    'push-press': ('barbell push press', 'holding a barbell'),
    'remo': ('dumbbell row', 'holding a dumbbell, one knee on a bench'),
    'remo-barra': ('barbell bent over row', 'holding a barbell'),
    'remo-invertido': ('inverted row', 'hanging under a low bar'),
    'remo-menton': ('upright row', 'holding a barbell'),
    'remo-sentado': ('seated cable row', 'sitting at a cable row machine'),
    'rot-externa': ('external rotation resistance band', 'holding a resistance band'),
    'rueda': ('ab wheel rollout', 'kneeling holding an ab wheel'),
    'russian': ('russian twist exercise', 'sitting on a yoga mat'),
    'salto': ('jump squat', ''),
    'sentadilla': ('bodyweight squat', ''),
    'sentadilla-barra': ('barbell back squat', 'barbell on her shoulders'),
    'step-up': ('step up exercise box', 'stepping onto a box'),
    'sumo': ('sumo squat', ''),
    'superman': ('superman exercise', 'lying face down on a yoga mat'),
    'talones': ('calf raises', ''),
    'tijera': ('jumping jacks', ''),
    'tijeras': ('flutter kicks exercise', 'lying on a yoga mat'),
    'v-up': ('v up abs exercise', 'on a yoga mat'),
    'woodchopper': ('cable woodchopper', 'pulling a cable handle'),
    'zancada': ('forward lunge exercise', ''),
    'zancada-lateral': ('side lunge exercise', ''),
}


def info(patron):
    f = os.path.join(CALCOS, patron + '.json')
    # Solo los revisados a ojo (hoja de fotogramas en calcos/revisar/): un vídeo mal elegido daría un ejercicio mal hecho.
    d = json.load(open(f)) if os.path.exists(f) else None
    return d if d and d.get('revisado') else None


def bajar(url):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest()[:16] + '.mp4')
    if not os.path.exists(f):
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r, open(f + '.tmp', 'wb') as o: o.write(r.read())
        os.replace(f + '.tmp', f)
    return f


def fotogramas(fichero, ini, fin, fps, ancho=640):
    """Los fotogramas entre ini y fin (s), a fps fotogramas por segundo."""
    from PIL import Image
    import io
    out = subprocess.run(['ffmpeg', '-v', 'quiet', '-ss', str(ini), '-to', str(fin), '-i', fichero, '-vf', f'fps={fps},scale={ancho}:-2',
                          '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True, check=True).stdout
    ims, i = [], 0
    while True:
        j = out.find(b'\x89PNG', i + 1)
        trozo = out[i:j] if j > 0 else out[i:]
        if trozo: ims.append(Image.open(io.BytesIO(trozo)).convert('RGB'))
        if j < 0: break
        i = j
    return ims


def esqueletos(det, ims):
    """Articulaciones (x, y en píxeles) de la persona más grande de cada fotograma; None si no se ve."""
    import numpy as np
    res = []
    for im in ims:
        mejor, area = None, 0
        for r in det.detect_poses(np.array(im)):
            k = [None if q is None else (q.x * im.width, q.y * im.height) for q in r.body.keypoints]
            xs = [p[0] for p in k if p]; ys = [p[1] for p in k if p]
            if len(xs) < 5: continue
            a = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
            if a > area: mejor, area = k, a
        res.append(mejor)
    return res


def caja(ks, W, H, extra=None):
    """Recorte cuadrado que abarca a la persona en todo el movimiento (y el material, con margen)."""
    if extra: x0, y0, x1, y1 = extra[0] * W, extra[1] * H, extra[2] * W, extra[3] * H
    else:
        pts = [p for k in ks if k for p in k[:14] if p]
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    lado = max(x1 - x0, y1 - y0) * 1.3 + 20
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (cx - lado / 2, cy - lado / 2, cx + lado / 2, cy + lado / 2)


def preparar(det, prof, inf, N, S):
    """De una repetición del vídeo real: N fotogramas recortados, su esqueleto (para el ControlNet de pose y para revisar)
    y su profundidad (para que la barra, las pesas o la máquina salgan donde están)."""
    from PIL import Image
    import numpy as np
    f = bajar(inf['url'])
    dur = inf['fin'] - inf['ini']
    ims = fotogramas(f, inf['ini'], inf['fin'], max(N / dur, 1) * 1.01)
    sel = [ims[min(len(ims) - 1, round(i * (len(ims) - 1) / (N - 1)))] for i in range(N)]
    ks = esqueletos(det, sel)
    if sum(1 for k in ks if k) < N * .7: raise ValueError('no se ve a la persona en el vídeo de referencia')
    W, H = sel[0].size
    x0, y0, x1, y1 = caja(ks, W, H, inf.get('caja'))
    lado = x1 - x0
    recortes, poses = [], []
    for im, k in zip(sel, ks):
        lienzo = Image.new('RGB', (int(lado), int(lado)), (245, 245, 245))
        lienzo.paste(im, (int(-x0), int(-y0)))
        recortes.append(lienzo.resize((S, S), Image.LANCZOS))
        poses.append(None if k is None else [None if p is None else ((p[0] - x0) / lado * S, (p[1] - y0) / lado * S) for p in k])
    # Donde no se vio a la persona, el esqueleto del fotograma más cercano.
    for i in range(N):
        if poses[i] is None: poses[i] = next(poses[j] for d in range(1, N) for j in (i - d, i + d) if 0 <= j < N and poses[j] is not None)
    hondo = []
    for r in recortes:
        d = np.array(prof(r, detect_resolution=S, image_resolution=S).convert('L').resize((S, S)), dtype=float)
        # Lo del fondo (paredes, otras máquinas lejos) se apaga: solo cuentan la persona y lo que toca.
        corte = np.percentile(d, 45); d = np.clip((d - corte) / max(1, d.max() - corte), 0, 1) * 255
        hondo.append(Image.fromarray(d.astype('uint8')).convert('RGB'))
    return recortes, poses, hondo
