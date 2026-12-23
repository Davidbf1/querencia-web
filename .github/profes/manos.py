# Segunda pasada solo para las manos: se recortan, se repintan a tamaño grande y vuelven a su sitio.
# En la imagen entera una mano ocupa 80 píxeles y los dedos salen fundidos; ampliada, el pintor sí los dibuja bien.
# Uso: python manos.py <carpeta de entrada> <carpeta de salida> [postura,postura]   (cada imagen con su .json)
import glob, json, os, sys, time, cv2, numpy as np, torch
from PIL import Image
COMO = {'rezo': 'two hands pressed together in prayer position, straight fingers', 'pecho': 'two hands pressed together in prayer position, straight fingers', 'vientre': 'two hands resting one over the other on the belly, relaxed fingers', 'arriba': 'open raised hands, straight fingers together',
        'rodillas': 'one relaxed hand resting palm down on the knee, fingers gently together', 'cuello': 'one relaxed hand resting palm down on the knee, fingers gently together', 'montana': 'one relaxed hand hanging beside the thigh', 'tumbado': 'one relaxed hand lying on the mat, fingers gently together', 'pies': 'two bare feet of a person sitting cross-legged, one foot resting beside the other, five toes on each foot', 'agarre': 'one closed fist gripping a thin bar, fingers wrapped around it, thumb over the fingers', 'suelo': 'one hand flat on the floor, fingers spread, supporting weight'}
def como(n):
    if '__' in n: a, b, t = *n.split('_', 2)[2].rsplit('_', 1)[0].split('__'), int(n.rsplit('_', 1)[1]); n = b if t >= 50 else a          # a medio camino, lo de la postura más cercana
    return next((c for c in ('vientre', 'rezo', 'pecho', 'arriba', 'rodillas', 'cuello', 'montana', 'tumbado') if c in n), 'rodillas' if 'sentado' in n else 'montana')
def pide(piel, ropa, que):
    bien = 'anatomically correct feet, ankles, heels and toes, no hands' if que == COMO['pies'] else 'anatomically perfect hand, five fingers'
    return f'3d animated feature film still, close-up of {que}, {bien}, {piel}, {ropa}, soft cinematic light, detailed render'
def cajas(k, T=1024, pies=False):
    """Un cuadro por mano; si están juntas, uno para las dos."""
    k = np.asarray(k, float) * [T / 480, T / 480, 1]; H = []
    for c, w in ((7, 9), (8, 10)):
        if k[w][2] > .02: v = k[w][:2] - k[c][:2]; H.append((k[w][:2] + v * .34))
    r = 100 if len(H) < 2 or np.hypot(*(H[0] - H[1])) > 150 else 125
    if r == 125: H = [(H[0] + H[1]) / 2]
    c = [(int(np.clip(h[0], r, T - r)), int(np.clip(h[1], r, T - r)), r) for h in H]
    if pies: h = (k[15][:2] + k[16][:2]) / 2; c.append((int(np.clip(h[0], 130, T - 130)), int(np.clip(h[1], 130, T - 130)), 130))
    return c
class Juez:
    """Detector de manos: nota de 0 a 1 según lo claras que se ven las 21 articulaciones y lo proporcionados que están los dedos."""
    def __init__(self):
        import mediapipe as mp; from mediapipe.tasks import python as P; from mediapipe.tasks.python import vision as V
        self.mp, self.d = mp, V.HandLandmarker.create_from_options(V.HandLandmarkerOptions(base_options=P.BaseOptions(model_asset_path=os.environ.get('MANOS', '/home/user/herr/manos/hand_landmarker.task')), num_hands=2, min_hand_detection_confidence=.1, min_hand_presence_confidence=.1))
    def __call__(self, z):
        q = self.d.detect(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.resize(z, (660, 660), interpolation=cv2.INTER_AREA)))); N = []
        for a, w in zip(q.handedness, q.hand_world_landmarks):
            P = np.array([[l.x, l.y, l.z] for l in w]); L = np.array([sum(np.linalg.norm(P[i + 1] - P[i]) for i in range(f, f + 3)) for f in (5, 9, 13, 17)]) / np.linalg.norm(P[9] - P[0]); ideal = np.array([.86, .95, .88, .7])
            N.append(a[0].score * float(np.exp(-np.abs(L - ideal).mean() * 2)))
        return max(N, default=0.)
def ids(): return torch.tensor([[1024., 1024, 0, 0, 1024, 1024]])
@torch.no_grad()
def repinta(p, e, z, m, sem, desde=2):
    """Imagen a imagen con el pintor de cuatro pasos, empezando a mitad de camino: se conserva la forma y se redibuja el detalle."""
    DT = next(p.vae.parameters()).dtype; s = p.scheduler; s.set_timesteps(4); z0 = (p.vae.encode(torch.from_numpy(z.astype(np.float32) / 127.5 - 1).permute(2, 0, 1)[None].to(DT)).latent_dist.mode() * p.vae.config.scaling_factor).float()
    ru = torch.randn(z0.shape, generator=torch.Generator().manual_seed(sem)); S = s.sigmas; x = z0 + S[desde] * ru; mm = torch.from_numpy(cv2.resize(m, (128, 128), interpolation=cv2.INTER_AREA))[None, None].float(); d = e['prompt_embeds'].dtype
    for i in range(desde, 4):
        o = p.unet((x / (S[i] ** 2 + 1) ** .5).to(d), s.timesteps[i].to(d), encoder_hidden_states=e['prompt_embeds'], added_cond_kwargs=dict(text_embeds=e['pooled_prompt_embeds'], time_ids=ids().to(d))).sample.float()
        x0 = x - S[i] * o; x = x0 + S[i + 1] * ru if os.environ.get('SDE') else x + (S[i + 1] - S[i]) * o
        if S[i + 1] > 0: x = x * mm + (z0 + S[i + 1] * ru) * (1 - mm)
    y = p.vae.decode((x / p.vae.config.scaling_factor).to(DT)).sample[0].float().permute(1, 2, 0).numpy(); return np.clip((y + 1) * 127.5, 0, 255)
def angulo(k, x, y):
    """Hacia dónde viene el antebrazo (en pasos de 15°): dos manos en el mismo punto pero con otro brazo no son la misma."""
    k = np.asarray(k, float)[:, :2] * 1024 / 480; c, w = min(((7, 9), (8, 10)), key=lambda q: np.hypot(*(k[q[1]] - (x, y)))); d = k[w] - k[c]; return round(float(np.degrees(np.arctan2(d[1], d[0]))) / 15)
def repasa(p, e, im, k, juez, semillas=(1, 2, 3), desde=2, todas=None, hechas=None, ep=None, elige={}):
    """Devuelve la imagen con las manos repintadas (la mejor de los intentos). hechas: manos ya arregladas de este mismo profesor y sitio;
    si una no se ha movido, se reutiliza tal cual y así no cambia de una imagen a otra dentro del vídeo."""
    im = im.astype(np.float32); notas = []
    yy, xx = np.mgrid[:1024, :1024]; m = np.clip((.86 - np.hypot(xx - 512, yy - 512) / 512) * 3.4, 0, 1).astype(np.float32)
    for j, (x, y, r) in enumerate(cajas(k, pies=ep is not None)):
        pie = r == 130
        z = im[y - r:y + r, x - r:x + r]; g = cv2.resize(np.clip(z, 0, 255).astype(np.uint8), (1024, 1024), interpolation=cv2.INTER_LANCZOS4); n0 = juez(g); C = []; ya = next((h for h in hechas or [] if h[2] == r and np.hypot(h[0] - x, h[1] - y) < 8 and h[4] == angulo(k, x, y)), None)
        for s in () if ya else [elige[j]] if j in elige else semillas[:2] if pie else semillas:
            q = repinta(p, ep if pie else e, g, m, s, desde); q += cv2.GaussianBlur(g.astype(np.float32) - q, (0, 0), 160)         # misma luz que alrededor
            q = np.clip(q, 0, 255); C.append((0 if pie else juez(q.astype(np.uint8)), s, q))
            if todas is not None: todas.append((g, q, j, s))
        if pie and j not in elige: notas.append((round(n0, 2), 0, 0)); continue                        # sin detector de pies: solo entra el intento elegido a ojo
        n, s, q = (0, 0, ya[3]) if ya else max(C, key=lambda c: c[0]); notas.append((round(n0, 2), round(n, 2), s))
        if ya: x, y = ya[:2]; z = im[y - r:y + r, x - r:x + r]
        elif hechas is not None: hechas.append((x, y, r, q, angulo(k, x, y)))
        a = cv2.resize(m, (2 * r, 2 * r), interpolation=cv2.INTER_AREA)[..., None]; im[y - r:y + r, x - r:x + r] = cv2.resize(q, (2 * r, 2 * r), interpolation=cv2.INTER_AREA) * a + z * (1 - a)
    return np.clip(im, 0, 255).astype(np.uint8), notas
if __name__ == '__main__':
    import figuras as F
    en, sal, que = sys.argv[1], sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else None; os.makedirs(sal, exist_ok=True); D = os.path.dirname(os.path.abspath(__file__))
    ELIGE = json.load(open(f'{D}/manos.json')) if os.path.exists(f'{D}/manos.json') else {}                       # {imagen: {mano: intento}} elegidos a ojo
    nom = lambda f: os.path.basename(f)[:-5]; hecho = set(open('manos-hechas.txt').read().split()) if os.path.exists('manos-hechas.txt') else set()
    L = [f for f in glob.glob(f'{en}/*.webp') if (not que or nom(f) in que or '_'.join(nom(f).split('_')[:2]) in que) and os.path.exists(f[:-5] + '.json') and nom(f) not in hecho]
    L.sort(key=lambda f: ('__' in f, 'cuello' in f, f)); print(len(L), 'imágenes', flush=True)                      # primero las posturas; los pasos reutilizan sus manos
    if not L: sys.exit()
    def t(f, c=None): l, q, _ = nom(f).split('_', 2); sec = {'m': 'meditacion', 'n': 'mindfulness', 'y': 'yoga'}[l[0]]; return pide(F.CARA[q].split(' with ')[0], F.ROPA[sec][q], COMO[c or como(nom(f))])
    p, E = F.carga([y for f in L for y in (t(f), t(f, 'pies'))]); J = Juez(); H = {}; S = tuple(map(int, os.environ.get('SEMILLAS', '1,2,3').split(',')))
    for f in L:
        if not F.tiempo(): print('sin tiempo'); break
        t0 = time.time(); T = []; im = np.array(Image.open(f).convert('RGB')); n = nom(f); g = '_'.join(n.split('_')[:2]) + ('t' if 'tumbado' in n else '')
        r, c = repasa(p, E[t(f)], im, json.load(open(f[:-5] + '.json'))['k'], J, S, 2, T, H.setdefault(g, []), E[t(f, 'pies')] if '_sentado' in n else None, {int(a): b for a, b in ELIGE.get(n, {}).items()})
        Image.fromarray(r).save(f'{sal}/{n}.webp', quality=94); json.dump(c, open(f'{sal}/{n}.json', 'w')); print(n, c, round(time.time() - t0), 's', flush=True)
        if T:                                                                                                         # cada mano, su antes y sus intentos, para elegir a ojo
            fil = []
            for j in dict.fromkeys(x[2] for x in T):
                v = [x for x in T if x[2] == j]; c = [cv2.resize(np.clip(a, 0, 255).astype(np.uint8), (300, 300), interpolation=cv2.INTER_AREA) for a in (v[0][0], *(x[1] for x in v))]; c = [cv2.putText(a.copy(), b, (6, 18), 0, .5, (255, 255, 255), 1, 16) for a, b in zip(c, [f'{n} {j}', *(str(x[3]) for x in v)])]; fil.append(np.hstack(c + [np.zeros_like(c[0])] * (len(S) + 1 - len(c))))
            Image.fromarray(np.vstack(fil)).save(f'{sal}/muestra-{n}.jpg', quality=88)
