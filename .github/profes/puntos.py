# Dónde tiene cada articulación una figura ya pintada (MediaPipe Pose, licencia Apache 2.0). Escribe al lado de cada <x>.webp un <x>.json con {k: 17 puntos en base 480}.
# Uso: python puntos.py <pose_landmarker.task> <imagen o carpeta> …
import json, os, sys, numpy as np, mediapipe as mp
from mediapipe.tasks import python as t
from mediapipe.tasks.python import vision as v
ORDEN = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]   # nariz, ojos, orejas, hombros, codos, muñecas, caderas, rodillas, tobillos
def detector(f): return v.PoseLandmarker.create_from_options(v.PoseLandmarkerOptions(base_options=t.BaseOptions(model_asset_path=f), min_pose_detection_confidence=.3))
def puntos(d, im):
    r = d.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)))
    return [[round(p.x * 480, 2), round(p.y * 480, 2), round(p.visibility, 3)] for p in (r.pose_landmarks[0][i] for i in ORDEN)] if r.pose_landmarks else None
if __name__ == '__main__':
    from PIL import Image
    d = detector(sys.argv[1]); F = [f'{a}/{x}' for a in sys.argv[2:] if os.path.isdir(a) for x in sorted(os.listdir(a)) if x.endswith('.webp')] + [a for a in sys.argv[2:] if a.endswith('.webp')]
    for f in F:
        k = puntos(d, np.array(Image.open(f).convert('RGB')))
        if k: json.dump({'k': k}, open(f[:-5] + '.json', 'w'))
        else: print('sin persona', f)
