"""Un fotograma intermedio que sale transparente (la mano pasa por delante de la manga) se rehace llevando el fotograma bueno vecino, brazo y mano juntos, hasta donde tocaría: se deforma uno solo y nunca se mezclan dos, así no hay dedos dobles.
Uso: lleva.py <entrada.mp4> <salida.mp4> <x>,<y>,<ancho>,<alto> <malo>=<bueno>:<otro>:<parte> …   (parte: cuánto del camino de «bueno» a «otro», 0-1)."""
import sys, subprocess, cv2, numpy as np
from calca import lee
def flujo(a, b):
    g = lambda i: cv2.cvtColor(i, cv2.COLOR_BGR2GRAY); f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f.setFinestScale(0); f.setVariationalRefinementIterations(10)
    return f.calc(g(a), g(b), None)
def lleva(b, o, t):
    """b llevado una parte t del camino hacia o."""
    h, w = b.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); f = flujo(b, o); f = cv2.medianBlur(f, 5); q = np.zeros_like(f)
    for _ in range(6): q = cv2.remap(f, X - t * q[..., 0], Y - t * q[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)      # el camino visto desde el sitio de llegada
    return cv2.remap(b, X - t * q[..., 0], Y - t * q[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
if __name__ == '__main__':
    F = lee(sys.argv[1]); H, W = F[0].shape[:2]; x, y, w, h = map(int, sys.argv[3].split(',')); G = [f.copy() for f in F]
    m = np.zeros((h, w), np.float32); m[10:-10, 10:-10] = 1; m = cv2.GaussianBlur(m, (0, 0), 4)[..., None]; c = lambda i: F[i][y:y + h, x:x + w]
    for a in sys.argv[4:]:
        i, r = a.split('='); b, o, t = r.split(':'); i = int(i); G[i][y:y + h, x:x + w] = np.clip(c(i) * (1 - m) + lleva(c(int(b)), c(int(o)), float(t)) * m, 0, 255).astype(np.uint8)
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '6', '-preset', 'slow', '-pix_fmt', 'yuv444p', sys.argv[2]], stdin=subprocess.PIPE)
    for f in G: p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
