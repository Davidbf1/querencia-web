"""Recorta los personajes de la rama «avatar» y los deja sin fondo, todos con el mismo encuadre: los pies de la postura base tocan el borde de abajo,
así al cambiar de gesto el personaje no salta ni encoge. Quita también el tinte morado del estudio en los bordes.
python recorta.py <carpeta con {id}_{gesto}.webp> <salida>  → <salida>/<id>/<gesto>.webp (con transparencia)"""
import collections, glob, os, sys
import cv2, numpy as np, onnxruntime as ort
from huggingface_hub import hf_hub_download
E, S = sys.argv[1:3]; o = ort.SessionOptions(); o.enable_cpu_mem_arena = False
RED = ort.InferenceSession(os.environ.get('BIREF') or hf_hub_download('onnx-community/BiRefNet_lite-ONNX', 'onnx/model.onnx'), o, providers=['CPUExecutionProvider'])
def alfa(im):
    h, w = im.shape[:2]; L = max(h, w); q = cv2.copyMakeBorder(im, (L - h) // 2, L - h - (L - h) // 2, (L - w) // 2, L - w - (L - w) // 2, cv2.BORDER_REPLICATE)
    z = cv2.resize(q, (1024, 1024), interpolation=cv2.INTER_AREA if L > 1024 else cv2.INTER_CUBIC)
    a = RED.run(None, {RED.get_inputs()[0].name: ((z / 255. - (.485, .456, .406)) / (.229, .224, .225)).transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    if a.min() < 0 or a.max() > 1: a = 1 / (1 + np.exp(-a))
    a = cv2.resize(a.astype(np.float32), (L, L), interpolation=cv2.INTER_AREA)[(L - h) // 2:(L - h) // 2 + h, (L - w) // 2:(L - w) // 2 + w]
    a = np.clip((a - .06) / .88, 0, 1); n, et, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8))       # solo la figura: fuera motas sueltas
    if n > 2: g = 1 + int(np.argmax(st[1:, 4])); lejos = cv2.dilate((et == g).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0; a[lejos] = 0
    return a
def limpia(im, a):
    """Color propio en el borde: resta el fondo de estudio que se mezcla en el pelo y los dedos."""
    f = im.astype(np.float32); fuera = (a < .02).astype(np.float32); k = (61, 61)
    fondo = cv2.blur(f * fuera[..., None], k) / np.maximum(cv2.blur(fuera, k), 1e-3)[..., None]; b = (a > .03) & (a < .97)
    r = f.copy(); x = a[b][:, None]; r[b] = np.clip((f[b] - (1 - x) * fondo[b]) / np.maximum(x, .15), 0, 255)
    dentro = (a > .97).astype(np.float32); vec = cv2.blur(f * dentro[..., None], (15, 15)) / np.maximum(cv2.blur(dentro, (15, 15)), 1e-3)[..., None]; hay = cv2.blur(dentro, (15, 15)) > .02
    m = b & hay; r[m] = r[m] * a[m][:, None] + vec[m] * (1 - a[m][:, None]); return np.where(a[..., None] > 0, r, 0).astype(np.uint8)
P = collections.defaultdict(dict)
for f in sorted(glob.glob(f'{E}/**/*.webp', recursive=True)):
    i, g = os.path.basename(f)[:-5].rsplit('_', 1); P[i][g] = f
for i, G in P.items():
    if 'base' not in G: continue
    falta = [g for g in G if not os.path.exists(f'{S}/{i}/{g}.webp')]
    if not falta: continue
    base = cv2.imread(G['base']); ab = alfa(base); ys, xs = np.where(ab > .5); suelo, cx = int(ys.max()) + 3, int((xs.min() + xs.max()) // 2); alto = int((suelo - ys.min()) * 1.16); ancho = int(alto * .75)     # sitio para levantar los brazos
    os.makedirs(f'{S}/{i}', exist_ok=True)
    for g in falta:
        im = cv2.imread(G[g]); a = ab if g == 'base' else alfa(im); y = np.where(a > .5)[0]; s = suelo if abs(int(y.max()) - suelo) < 12 else int(y.max()) + 3
        t = np.dstack([limpia(im, a), (a * 255).astype(np.uint8)]); q = cv2.copyMakeBorder(t, alto, alto, ancho, ancho, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        q = q[s + alto - alto:s + alto, cx + ancho - ancho // 2:cx + ancho - ancho // 2 + ancho]; corta = (q[:, 0, 3].max(), q[:, -1, 3].max(), q[0, :, 3].max())
        cv2.imwrite(f'{S}/{i}/{g}.webp', cv2.resize(q, (720, 960), interpolation=cv2.INTER_AREA if ancho > 720 else cv2.INTER_CUBIC), [cv2.IMWRITE_WEBP_QUALITY, 86])
        print(i, g, 'CORTADO' if max(corta) > 60 else 'bien', flush=True)
