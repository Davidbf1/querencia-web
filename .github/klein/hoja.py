"""python hoja.py <salida> <cols> <ancho> <x0,y0,x1,y1 en 1024 | -> <imágenes>: hoja con la imagen y, si se pide, su recorte de cerca."""
import sys, os
from PIL import Image, ImageDraw
sal, cols, an, rec = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; F = [f for f in sys.argv[5:] if os.path.exists(f)]; T = []
for f in F:
    im = Image.open(f).convert('RGB')
    if rec != '-': e = im.width / 1024; im = im.crop(tuple(int(float(v) * e) for v in rec.split(',')))
    T.append((im.resize((an, round(im.height * an / im.width)), 3), os.path.basename(f)[:-5]))
h = max(t[0].height for t in T) + 18; o = Image.new('RGB', (cols * an, h * -(-len(T) // cols))); d = ImageDraw.Draw(o)
for i, (im, n) in enumerate(T): x, y = an * (i % cols), h * (i // cols); o.paste(im, (x, y)); d.text((x + 4, y + h - 15), n, fill='white')
o.save(sal, quality=92); print(len(T), o.size)
