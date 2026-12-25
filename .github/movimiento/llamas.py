"""Se queda solo con las llamas (o el humo, el vapor…) de un plano animado y deja el resto como en su primer fotograma: fuera manos y objetos que el modelo se inventa.
La luz de alrededor sube y baja con la llama. python llamas.py <entrada.mp4> <salida.mp4> x,y,rx,ry [x,y,rx,ry …]   (en tantos por uno del ancho y del alto)"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageFilter
ent, sal, *Z = sys.argv[1:]
w, h, fps = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', ent], capture_output=True, text=True).stdout.strip().split(',')[:3]; w, h = int(w), int(h)
V = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', ent, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, np.uint8).reshape(-1, h, w, 3)
Y, X = np.mgrid[0:h, 0:w].astype(np.float32); base = V[0].astype(np.float32); M = np.zeros((h, w), np.float32); L = []
for z in Z:
    x, y, rx, ry = map(float, z.split(',')); d = np.hypot((X - x * w) / (rx * w), (Y - y * h) / (ry * h)); m = np.clip((1 - d) / .3, 0, 1); M = np.maximum(M, m)
    b = V[:, int((y - ry) * h):int((y + ry) * h), int((x - rx) * w):int((x + rx) * w)].astype(np.float32).mean((1, 2, 3)); b = np.convolve(np.pad(b, 3, 'edge'), np.ones(7) / 7, 'valid')
    L.append((np.clip((b / b[0] - 1) * .5, -.05, .05), np.exp(-np.hypot(X - x * w, Y - y * h) / (w * .35))))
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', fps, '-i', '-', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', sal], stdin=subprocess.PIPE)
M = M[..., None]
for i, f in enumerate(V):
    luz = 1 + sum(a[i] * r for a, r in L); p.stdin.write(((base * luz[..., None]) * (1 - M) + f * M).clip(0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print(len(V), 'fotogramas')
