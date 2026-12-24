# Inclinar la cabeza de verdad: el cuello se dobla como una caña y la cabeza va detrás, siempre con la misma cara, el mismo cuerpo y las mismas manos.
# El fondo que queda al descubierto se rellena una vez con LaMa (Apache 2.0). Nada de fundidos ni de interpolar entre dos dibujos.
# Uso: python cuello.py prepara <carpeta de bases> <carpeta de datos>   ·   python cuello.py clips <carpeta de datos> <salida> [filtro]
import cv2, glob, os, sys, time, numpy as np
from clips import FPS, QUIETO, T, Video, pecho, persona, suave, vive
GRADOS, MUEVE = 21, 4   # inclinación cómoda del cuello y lo que tarda en llegar
def limpio(im, a):
    """El sitio sin la persona (LaMa a 512 sobre el recorte de cabeza y hombros). Se quita entera: si solo se quita la cabeza, LaMa pinta una joroba con el color de la ropa."""
    import onnxruntime as ort; from huggingface_hub import hf_hub_download
    f = os.environ.get('LAMA') or hf_hub_download('Carve/LaMa-ONNX', 'lama_fp32.onnx'); r = ort.InferenceSession(f, providers=['CPUExecutionProvider'])
    m = (cv2.dilate(a, np.ones((21, 21))) > .02).astype(np.float32); y, x = np.where(m > 0); L = 640; y0 = int(np.clip(y.min() - 170, 0, T - L)); c = x[y < y.min() + 90]; x0 = int(np.clip((c.min() + c.max()) / 2 - L / 2, 0, T - L))
    c, q = im[y0:y0 + L, x0:x0 + L], m[y0:y0 + L, x0:x0 + L]; g = lambda z, i: cv2.resize(z, (512, 512), interpolation=i)
    e = {i.name: v for i, v in zip(r.get_inputs(), (g(c, cv2.INTER_AREA).transpose(2, 0, 1)[None].astype(np.float32) / 255, (g(q, cv2.INTER_NEAREST) > .5).astype(np.float32)[None, None]))}
    s = r.run(None, e)[0][0].transpose(1, 2, 0); s = s * 255 if s.max() < 2 else s; o = im.copy(); z = np.maximum(cv2.GaussianBlur(q, (0, 0), 3) ** .5, q)[..., None]
    o[y0:y0 + L, x0:x0 + L] = c * (1 - z) + cv2.resize(s.astype(np.float32), (L, L), interpolation=cv2.INTER_CUBIC) * z; return o.clip(0, 255)
class Cuello:
    """grados > 0: la cabeza cae hacia la derecha de la imagen. Solo se calcula la ventana de la cabeza; de los hombros para abajo no se mueve nada."""
    def __init__(s, k, ancho=None):
        k = np.array(k)[:, :2] * T / 480; h = k[5:7].mean(0); nariz = k[0]; s.cx = float(k[0, 0] * .35 + h[0] * .65); s.y0 = h[1] - (h[1] - nariz[1]) * .10; s.L = (h[1] - nariz[1]) * .62   # base del cuello y altura de la mandíbula
        s.an = ancho or abs(k[5, 0] - k[6, 0]) * .20; s.Y, s.X = np.mgrid[0:T, 0:T].astype(np.float32); s.u = np.linspace(0, 1, 201); r = int(s.L * 6.5); s.v = (slice(max(0, int(s.y0 - s.L * 7)), min(T, int(s.y0) + 14)), slice(max(0, int(s.cx) - r), min(T, int(s.cx) + r))); s.ya = {}
    def directo(s, x, y, g):
        """A dónde va cada punto. El giro crece a lo largo del cuello; a los hombros no llega."""
        curva = lambda u: np.radians(g) * u * u * (3 - 2 * u); v = np.clip((s.y0 - y) / s.L, 0, 1); f = curva(v); fi = curva(s.u); d = s.L / 200; i = v * 200; n = np.arange(201)
        Cx = np.interp(i, n, np.cumsum(np.sin(fi)) * d); Cy = np.interp(i, n, np.cumsum(np.cos(fi)) * d); mas = np.maximum(s.y0 - y - s.L, 0); lat = x - s.cx
        w = np.exp(-np.maximum(np.abs(lat) / s.an - 1, 0) ** 2 * 2.2 * (1 - v) ** .8) * (y < s.y0); return x + (s.cx + Cx + mas * np.sin(f) + lat * np.cos(f) - x) * w, y + (s.y0 - Cy - mas * np.cos(f) + lat * np.sin(f) - y) * w
    def mapa(s, g):
        g = round(float(g), 3)
        if abs(g) < .002: return s.X, s.Y
        if g not in s.ya:
            x, y = s.X[s.v], s.Y[s.v]; p, q = x.copy(), y.copy()
            for _ in range(12): a, b = s.directo(p, q, g); p -= (a - x) * .92; q -= (b - y) * .92
            s.ya.clear(); X, Y = s.X.copy(), s.Y.copy(); X[s.v] = cv2.GaussianBlur((p - x).astype(np.float32), (0, 0), 1.2) + x; Y[s.v] = cv2.GaussianBlur((q - y).astype(np.float32), (0, 0), 1.2) + y; s.ya[g] = X, Y
        return s.ya[g]
    def rigido(s, g):
        """Giro de una pieza: lo que hace la cabeza por encima de la mandíbula, dado la vuelta (de destino a origen)."""
        x, y = s.directo(np.float32([s.cx, s.cx + 100]), np.float32([s.y0 - s.L * 1.2] * 2), g); r = np.radians(g); X, Y = s.X - x[0], s.Y - y[0]; return (s.cx + X * np.cos(r) + Y * np.sin(r)).astype(np.float32), (s.y0 - s.L * 1.2 - X * np.sin(r) + Y * np.cos(r)).astype(np.float32)
    def melena(s, a):
        """Pelo que baja por los lados del cuello sin tocar los hombros (afro): gira de una pieza con la cabeza. El pelo largo que cae sobre el pecho no entra: ese se dobla con el cuello."""
        m = np.zeros((T, T), np.float32); y1, y2 = int(s.y0 - s.L), int(s.y0 + s.L * 1.3); d = a > .35
        for x in range(T):
            if abs(x - s.cx) < s.an * 1.15 or not d[y1 - 3, x]: continue
            c = np.where(~d[y1:y2, x])[0]
            if len(c): m[y1 - 3:y1 + c[0] + 3, x] = 1
        return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5)))
class Toma:
    def __init__(s, nombre, z):
        s.im, s.k, s.a, s.fo = z['im'].astype(np.float32), z['k'], z['a'].astype(np.float32), z['fo'].astype(np.float32); s.c = Cuello(s.k); m = s.c.melena(s.a); s.pelo = m.sum() > 400; lado = np.abs(s.c.X - s.c.cx); s.x, s.y, s.dx, s.dy = pecho(s.k); s.vida = vive(nombre + '_', s.fo, sum(map(ord, nombre.replace('_', ''))), s.a)
        if s.pelo:   # con pelo afro, toda la cabeza es una pieza rígida y solo se dobla la columna del cuello, que va delante del pelo
            m = np.maximum(m, (s.c.Y < s.c.y0 - s.c.L).astype(np.float32)); s.ap = s.a * cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7))), (0, 0), 1.2); s.a = s.a * (1 - cv2.GaussianBlur(m, (0, 0), 1)); s.ante = cv2.GaussianBlur(((lado < s.c.an * 1.12) & (s.c.Y < s.c.y0 + s.c.L) & (s.c.Y > s.c.y0 - s.c.L * .97)).astype(np.float32), (0, 0), 1.5)
    def imagen(s, g, b, t):
        """g: inclinación; b: aire en el pecho (0-1); t: momento del bucle del sitio (0-1)."""
        X, Y = s.c.mapa(g); r = lambda z: cv2.remap(z, (s.x - s.dx * b).astype(np.float32), (s.y - s.dy * b).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); X, Y = r(X), r(Y)
        q = lambda z: cv2.remap(z, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); z = np.clip(q(s.a), 0, 1)[..., None]; o = q(s.im) * z + s.vida(t) * (1 - z)
        if s.pelo:
            P, Q = (r(v) for v in s.c.rigido(g)); h = lambda v: cv2.remap(v, P, Q, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); w = (np.clip(h(s.ap), 0, 1) * (1 - np.clip(q(s.ante) * z[..., 0], 0, 1)))[..., None]; o = h(s.im) * w + o * (1 - w)
        return o
    def tramo(s, w, g0, g1, seg):
        """Una vuelta entera del sitio y una respiración entera: empieza y acaba igual que las posturas quietas, así que se pueden encadenar."""
        n = int(seg * FPS)
        for i in range(n): u = i / n; w.pon(s.imagen(g0 + (g1 - g0) * suave(np.clip((u - .04) / .9, 0, 1)), .5 - .5 * np.cos(2 * np.pi * u), u))
POSTURAS = {'sentado': 0, 'sentado-cuello-izq': -GRADOS, 'sentado-cuello-der': GRADOS}
def prepara(E, D):
    from puntos import detector, puntos; d = detector(os.environ['POSE']); os.makedirs(D, exist_ok=True)
    for f in sorted(glob.glob(E + '/*.webp')):
        n = os.path.basename(f)[:-5]
        if os.path.exists(f'{D}/{n}.npz'): continue
        im = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); im = im if im.shape[0] == T else cv2.resize(im, (T, T), interpolation=cv2.INTER_AREA); k = np.array(puntos(d, im)); a = persona(im.astype(np.float32), k)
        np.savez_compressed(f'{D}/{n}.npz', im=im, k=k, a=a.astype(np.float16), fo=limpio(im.astype(np.float32), a).astype(np.uint8)); print(n, flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'prepara': prepara(sys.argv[2], sys.argv[3])
    else:
        fil = sys.argv[4] if len(sys.argv) > 4 else ''
        for f in sorted(glob.glob(sys.argv[2] + '/*.npz')):
            n = os.path.basename(f)[:-4]; d = f'{sys.argv[3]}/{n.replace("_", "/")}'
            if fil not in n: continue
            t = None
            for a, g in POSTURAS.items():
                for b, h in POSTURAS.items():
                    s = f'{d}/quieta-{a}.mp4' if a == b else f'{d}/paso-{a}__{b}.mp4'
                    if os.path.exists(s): continue
                    t = t or Toma(n, np.load(f)); r = time.time(); w = Video(s); t.tramo(w, g, h, QUIETO if a == b else MUEVE); w.fin(); print(n, a, b, round(time.time() - r), 's', flush=True)
