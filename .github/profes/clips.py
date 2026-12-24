# De las posturas pintadas a los clips de las clases: el profesor respira en cada postura y pasa de una a otra con un desenfoque de cámara, sin cortes.
# El escenario es el mismo en todas las imágenes, así que solo se mueve la persona (y las llamas, las hojas, el agua y las motas de luz del lugar).
# Entrada: <carpeta>/<sitio>_<profesor>_<postura>.webp y su .json (puntos.py).
# Uso: python clips.py <carpeta> <salida> <trozo> <trozos> [filtro]   → <salida>/<sitio>/<profesor>/quieta-<postura>.mp4 y paso-<a>__<b>.mp4
import cv2, json, os, re, subprocess, sys, time, numpy as np
from lista import LETRA, PASOS
from lugares import LUGARES
from recorte import alfa
from vida import Vida
T, FPS = 1024, 24; LADO, CRF, HILOS = int(os.environ.get('LADO', '720')), os.environ.get('CRF', '24'), int(os.environ.get('HILOS', os.cpu_count())); QUIETO, MUEVE = 5, 2.5; R = None
SEC = {v: k for k, v in LETRA.items()}
def rife(a, b, t):
    global R
    if R is None:
        import onnxruntime as ort; from huggingface_hub import hf_hub_download
        o = ort.SessionOptions(); o.intra_op_num_threads = HILOS; f = os.environ.get('RIFE') or hf_hub_download('yuvraj108c/rife-onnx', 'rife49_ensemble_True_scale_1_sim.onnx'); R = ort.InferenceSession(f, o, providers=['CPUExecutionProvider'])
    f = lambda x: (x.transpose(2, 0, 1)[None] / 255).astype(np.float32)
    return np.clip(R.run(None, {'img0': f(a), 'img1': f(b), 'timestep': np.array([t], np.float32)})[0][0].transpose(1, 2, 0) * 255, 0, 255)
def lee(f): return cv2.cvtColor(cv2.imread(f + '.webp'), cv2.COLOR_BGR2RGB).astype(np.float32), np.array(json.load(open(f + '.json'))['k'])
def pecho(k):
    """Hacia dónde se mueve cada punto al llenarse el pecho. Sirve en cualquier postura: el eje va de la cadera a los hombros."""
    k = k[:, :2] * T / 480; h, c = k[5:7].mean(0), k[11:13].mean(0); e = h - c; largo = max(np.hypot(*e), 90); e = e / max(np.hypot(*e), 1); n = np.array([-e[1], e[0]]); an = max(abs((k[5] - k[6]) @ n), largo * .55)
    y, x = np.mgrid[0:T, 0:T].astype(np.float32); u = ((x - c[0]) * e[0] + (y - c[1]) * e[1]) / largo; v = ((x - h[0]) * n[0] + (y - h[1]) * n[1]) / an
    if abs(e[0]) > abs(e[1]):   # tumbado: solo sube el pecho y el vientre; la cabeza, los brazos apoyados y las piernas no se mueven del suelo
        g = np.exp(-np.abs((u - .5) / .46) ** 2.6) * np.exp(-(v / .72) ** 4); return x, y, np.zeros_like(x), (-6.5 * g).astype(np.float32)
    s = np.clip(u, 0, 1); s = s * s * (3 - 2 * s) * np.exp(-(v / 1.5) ** 4) * np.exp(-(np.maximum(u - 1.6, 0) / .5) ** 2); p = np.exp(-((u - .62) / .42) ** 2) * np.exp(-(v / .8) ** 4)
    sube, abre = 5. * s, 3.4 * v * p; return x, y, (sube * e[0] + abre * n[0]).astype(np.float32), (sube * e[1] + abre * n[1]).astype(np.float32)
def suave(t): return t * t * t * (t * (6 * t - 15) + 10)
class Video:
    def __init__(s, f):
        s.f = f; os.makedirs(os.path.dirname(f), exist_ok=True)
        s.p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{LADO}x{LADO}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', CRF, '-preset', 'slow', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f + '.tmp.mp4'], stdin=subprocess.PIPE)
    def pon(s, x): s.p.stdin.write(cv2.resize(x, (LADO, LADO), interpolation=cv2.INTER_AREA).clip(0, 255).astype(np.uint8).tobytes())
    def fin(s): s.p.stdin.close(); assert s.p.wait() == 0; os.replace(s.f + '.tmp.mp4', s.f)
def persona(im, k): return cv2.GaussianBlur(cv2.dilate(np.clip(alfa(im, k), 0, 1), np.ones((5, 5))), (0, 0), 1.5)
FUEGO = re.compile('candle|fire|lantern|lamp')
def vive(f, im, semilla, tapa): l, q = os.path.basename(f).split('_')[:2]; return Vida(im, QUIETO, semilla, tapa=tapa, llamas=bool(FUEGO.search(LUGARES[q][l][0])))
INI = {}   # primera imagen de cada postura quieta: los pasos salen de ella y llegan a ella, para que no haya salto
def inicio(f, semilla):
    if f not in INI: im, k = lee(f); a = persona(im, k); z = np.clip(a, 0, 1)[..., None]; INI[f] = im * z + vive(f, im, semilla, a)(0) * (1 - z)
    return INI[f]
def quieta(f, sal, semilla):
    im, k = lee(f); a = persona(im, k); x, y, dx, dy = pecho(k); N = QUIETO * FPS; vida = vive(f, im, semilla, a); w = Video(sal)
    for i in range(N):
        b = .5 - .5 * np.cos(2 * np.pi * i / N); m = ((x - dx * b).astype(np.float32), (y - dy * b).astype(np.float32)); q = lambda z: cv2.remap(z, *m, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        z = np.clip(q(a), 0, 1)[..., None]; o = q(im) * z + vida(i / N) * (1 - z); w.pon(o)
        if i == 0: INI[f] = o
    w.fin()
def lente(r):
    y, x = np.mgrid[-24:25, -24:25]; k = np.clip(r + .5 - np.hypot(x, y), 0, 1).astype(np.float32); return k / k.sum()
def paso(fa, fb, sal, sal2, semilla):
    """De una postura a otra como en el cine: la cámara se desenfoca un instante, el profesor cambia de gesto y vuelve la nitidez. Interpolar (RIFE) entre posturas lejanas hace desaparecer las manos."""
    A, B = [(np.clip(inicio(f, semilla), 0, 255) / 255) ** 2.2 for f in (fa, fb)]; n = int(MUEVE * FPS); tr = []; y, x = np.mgrid[0:T, 0:T].astype(np.float32)
    for i in range(n):
        u = i / (n - 1); m = suave(np.clip((u - .34) / .32, 0, 1)); d = suave(np.clip(min(u, 1 - u) / .42, 0, 1)); z = A * (1 - m) + B * m; e = 1 + .035 * d
        if d > .02: z = cv2.filter2D(z.astype(np.float32), -1, lente(20 * d), borderType=cv2.BORDER_REFLECT); z = cv2.remap(z, ((x - T / 2) / e + T / 2).astype(np.float32), ((y - T * .55) / e + T * .55).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        tr.append((np.clip(z, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    for s, orden in ((sal, tr), (sal2, tr[::-1])):
        w = Video(s)
        for z in orden: w.pon(z.astype(np.float32))
        w.fin()
if __name__ == '__main__':
    P, S, k, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); fil = sys.argv[5] if len(sys.argv) > 5 else ''; T0 = time.time(); tope = float(os.environ.get('MINUTOS', 300)) * 60
    F = {f[:-5] for f in os.listdir(P) if f.endswith('.json')}; G = sorted({'_'.join(f.split('_')[:2]) for f in F if fil in f})[k::n]; hechos = set(open('clips-hechos.txt').read().split()) if os.path.exists('clips-hechos.txt') else set()
    for g in G:
        INI.clear(); l, q = g.split('_'); sem = sum(map(ord, l + q)); d = f'{l}/{q}'; falta = lambda s: f'{d}/{s}' not in hechos and not os.path.exists(f'{S}/{d}/{s}.mp4') and time.time() - T0 < tope
        for p in sorted(f[len(g) + 1:] for f in F if f.startswith(g + '_')):
            if falta('quieta-' + p): t = time.time(); quieta(f'{P}/{g}_{p}', f'{S}/{d}/quieta-{p}.mp4', sem); print(g, p, round(time.time() - t), 's', flush=True)
        for a, c in PASOS[SEC[l[0]]]:
            if f'{g}_{a}' in F and f'{g}_{c}' in F and falta(f'paso-{c}__{a}'): t = time.time(); paso(f'{P}/{g}_{a}', f'{P}/{g}_{c}', f'{S}/{d}/paso-{a}__{c}.mp4', f'{S}/{d}/paso-{c}__{a}.mp4', sem); print(g, a, c, round(time.time() - t), 's', flush=True)
