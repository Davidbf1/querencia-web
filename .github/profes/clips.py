# De las posturas pintadas a los clips de las clases: el profesor respira y sus manos pasan de una postura a otra, sin cortes.
# El escenario es el mismo en todas las imágenes, así que solo se mueve la persona (y las llamas, las motas de luz y el brillo del lugar).
# Uso: python clips.py <carpeta de pintadas> <salida> <trozo> <trozos> [filtro]   → <salida>/<sitio>/<profesor>/quieta-<postura>.mp4 y paso-<a>__<b>.mp4
import cv2, json, os, subprocess, sys, time, numpy as np
from lista import LETRA, LUGARES, PASOS
from recorte import alfa
from vida import Vida
T, FPS = 1024, 24; LADO, CRF, HILOS = int(os.environ.get('LADO', '720')), os.environ.get('CRF', '27'), int(os.environ.get('HILOS', os.cpu_count())); QUIETO, MUEVE = 5, 2.5; R = None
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
    s = np.clip(u, 0, 1); s = s * s * (3 - 2 * s) * np.exp(-(v / 1.5) ** 4) * np.exp(-(np.maximum(u - 1.6, 0) / .5) ** 2); p = np.exp(-((u - .62) / .42) ** 2) * np.exp(-(v / .8) ** 4)
    sube, abre = 5. * s, 3.4 * v * p; return x, y, (sube * e[0] + abre * n[0]).astype(np.float32), (sube * e[1] + abre * n[1]).astype(np.float32)
def suave(t): return t * t * t * (t * (6 * t - 15) + 10)
class Video:
    def __init__(s, f):
        s.f = f; os.makedirs(os.path.dirname(f), exist_ok=True)
        s.p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{LADO}x{LADO}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', CRF, '-preset', 'slow', '-tune', 'animation', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f + '.tmp.mp4'], stdin=subprocess.PIPE)
    def pon(s, x): s.p.stdin.write(cv2.resize(x, (LADO, LADO), interpolation=cv2.INTER_AREA).clip(0, 255).astype(np.uint8).tobytes())
    def fin(s): s.p.stdin.close(); assert s.p.wait() == 0; os.replace(s.f + '.tmp.mp4', s.f)
def quieta(f, sal, semilla):
    im, k = lee(f); a = np.clip(alfa(im, k), 0, 1); a = cv2.GaussianBlur(cv2.dilate(a, np.ones((5, 5))), (0, 0), 1.5); x, y, dx, dy = pecho(k); N = QUIETO * FPS; vida = Vida(im, QUIETO, semilla, tapa=a); w = Video(sal)
    for i in range(N):
        b = .5 - .5 * np.cos(2 * np.pi * i / N); m = ((x - dx * b).astype(np.float32), (y - dy * b).astype(np.float32)); q = lambda z: cv2.remap(z, *m, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        z = np.clip(q(a), 0, 1)[..., None]; w.pon(q(im) * z + vida(i / N) * (1 - z))
    w.fin()
def paso(fs, sal, sal2, semilla):
    K = [lee(f)[0] for f in fs]; n = int(MUEVE * FPS); tr = []
    for i in range(n):
        u = suave(i / (n - 1)) * (len(K) - 1); j = min(int(u), len(K) - 2); f = u - j; tr.append((K[j] if f < .015 else K[j + 1] if f > .985 else rife(K[j], K[j + 1], f)).astype(np.uint8))
    for s, orden in ((sal, tr), (sal2, tr[::-1])):
        w = Video(s)
        for z in orden: w.pon(z.astype(np.float32))
        w.fin()
if __name__ == '__main__':
    P, S, k, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); fil = sys.argv[5] if len(sys.argv) > 5 else ''; T0 = time.time()
    G = [(l, q) for q in LUGARES for l in LUGARES[q] if fil in f'{l}_{q}'][k::n]; hechos = set(open('clips-hechos.txt').read().split()) if os.path.exists('clips-hechos.txt') else set()
    for l, q in G:
        b = f'{P}/{l}_{q}_'; sem = sum(map(ord, l + q)); listo = lambda s: f'{l}/{q}/{s}' in hechos or os.path.exists(f'{S}/{l}/{q}/{s}.mp4')
        for f in sorted(x[:-5] for x in os.listdir(P) if x.startswith(f'{l}_{q}_') and x.endswith('.json') and '__' not in x):
            s = 'quieta-' + f[len(f'{l}_{q}_'):]
            if not listo(s) and time.time() - T0 < float(os.environ.get('MINUTOS', 300)) * 60: t = time.time(); quieta(f'{P}/{f}', f'{S}/{l}/{q}/{s}.mp4', sem); print(l, q, s, round(time.time() - t), 's', flush=True)
        for a, c in PASOS[SEC[l[0]]]:
            fs = [b + a, *(f'{b}{a}__{c}_{t}' for t in (25, 50, 75)), b + c]
            if not listo(f'paso-{c}__{a}') and all(os.path.exists(f + '.json') for f in fs) and time.time() - T0 < float(os.environ.get('MINUTOS', 300)) * 60: t = time.time(); paso(fs, f'{S}/{l}/{q}/paso-{a}__{c}.mp4', f'{S}/{l}/{q}/paso-{c}__{a}.mp4', sem); print(l, q, a, c, round(time.time() - t), 's', flush=True)
