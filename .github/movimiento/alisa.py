"""Un gesto continuo de principio a fin: mide cuánto avanzan de verdad las manos en cada fotograma y reparte el tiempo con la curva de los gestos
humanos (acelera una vez y frena una vez, sin parones; medido sobre vídeos reales de yoga y ejercicio: un solo pico, hacia la mitad, de 1,6 a 2,1 veces la media).
Uso: RIFE=… python alisa.py <salida.mp4> <fotogramas> <vídeo.mp4|tramo.npy> …     (varios trozos seguidos: el primer fotograma de cada uno repite el último del anterior)"""
import cv2, os, subprocess, sys, numpy as np
def lee(f):
    if f.endswith('.npy'): return [x.astype(np.float32) for x in np.load(f)]
    w = cv2.VideoCapture(f); F = []
    while True:
        ok, x = w.read()
        if not ok: return F
        F.append(cv2.cvtColor(x, cv2.COLOR_BGR2RGB).astype(np.float32))
def avance(F, y=(.18, .9)):
    """Lo que se mueve lo que más se mueve (las manos), en píxeles por fotograma."""
    G = [cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY) for f in F]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); H = G[0].shape[0]; v = []
    for a, b in zip(G, G[1:]):
        f = d.calc(a, b, None); m = np.hypot(f[..., 0], f[..., 1])[int(H * y[0]):int(H * y[1])].ravel(); v.append(np.sort(m)[-int(m.size * .03):].mean())
    return np.array(v)
curva = lambda t: .85 * (10 * t ** 3 - 15 * t ** 4 + 6 * t ** 5) + .15 * (3 * t * t - 2 * t ** 3)
def reparte(v, n, quieto=.12):
    """En qué fotograma (con decimales) estamos en cada instante. Se descuenta solo el temblor de fondo: un tramo lento también es camino (si se salta, la mano da un brinco)."""
    v = np.maximum(v - min(quieto * np.percentile(v, 95), .8 * np.percentile(v, 5)), .004 * v.max()); s = np.r_[0, np.cumsum(v)]; s /= s[-1]; return np.interp(curva(np.linspace(0, 1, n)), s, np.arange(len(s)))
def alisa(F, n, rife, pasadas=3):
    """Cada pasada mide el resultado y corrige el reparto: la suma de muchos pasos pequeños engaña, lo que cuenta es lo que se ve avanzar."""
    u = reparte(avance(F), n); M = {}
    def en(x):
        j = min(int(x), len(F) - 2); r = round((x - j) * 16) / 16
        if r in (0, 1): return F[j + int(r)]
        if (j, r) not in M: M[j, r] = cv2.resize(rife(F[j], F[j + 1], r), F[0].shape[1::-1], interpolation=cv2.INTER_AREA)
        return M[j, r]
    mejor = None
    for k in range(pasadas):
        S = [en(x) for x in u]; v = avance(S); p = v.max() / v.mean()
        if mejor is None or p < mejor[0]: mejor = (p, S)
        v = np.maximum(v - .8 * np.percentile(v, 5), .02 * v.max()); s = np.r_[0, np.cumsum(v)]; u = np.interp(curva(np.linspace(0, 1, n)), s / s[-1], u)
    return mejor[1]
def graba(S, f, fps=16, crf='6'):
    h, w = S[0].shape[:2]; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', crf, '-preset', 'slow', '-pix_fmt', 'yuv444p', f], stdin=subprocess.PIPE)
    for x in S: p.stdin.write(np.clip(x, 0, 255).round().astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
if __name__ == '__main__':
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'profes')); from clips import rife
    F = []
    for f in sys.argv[3:]: x = lee(f); F += x if not F else x[1:]
    q = lambda a, b, t: rife(cv2.resize(a, (512, 512), interpolation=3), cv2.resize(b, (512, 512), interpolation=3), t)
    S = [cv2.resize(x, F[0].shape[1::-1], interpolation=cv2.INTER_AREA) for x in alisa(F, int(sys.argv[2]), q)]; graba(S, sys.argv[1]); v = avance(S); print(sys.argv[1], len(F), '->', len(S), 'pico/media', round(v.max() / v.mean(), 2), 'velocidad', ' '.join(f'{x:.1f}' for x in v))
