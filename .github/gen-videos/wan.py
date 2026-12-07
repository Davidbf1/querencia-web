# Vídeos de ejercicios con Wan 2.2 I2V (Apache 2.0): anima la lámina en acuarela de cada ejercicio (o el primer fotograma
# de su vídeo actual) según movimientos.json. Deja <clip>.mp4 y su hoja <clip>.png (8 fotogramas) en SALIDA para revisarlos.
# Uso: python3 wan.py [--solo clip ...] [--max N]
import shutil, json, os, re, subprocess, sys, time
from i2v import animar

D = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.environ.get('RAIZ', '.')
OUT = os.environ.get('SALIDA', 'wan'); os.makedirs(OUT, exist_ok=True)
HECHOS = set(os.environ.get('HECHOS', '').split())
YOGA = os.environ.get('CATALOGO') == 'yoga'
MOV = json.load(open(os.path.join(D, 'movimientos-yoga.json' if YOGA else 'movimientos.json')))
N = (lambda c: c) if YOGA else (lambda c: f'gym-{c}')
args = sys.argv[1:]
solo = args[args.index('--solo') + 1:] if '--solo' in args else None
maximo = int(args[args.index('--max') + 1]) if '--max' in args else 999
FIJOS = {'colgado', 'pared', 'plancha', 'plancha-lateral'} | (set(MOV) if YOGA else set())  # posturas mantenidas: clip corto

def inicio(clip, ruta):
    _ini = json.load(open(os.path.join(D, 'inicios.json'))) if os.path.exists(os.path.join(D, 'inicios.json')) else {}
    if clip in _ini:
        shutil.copy(os.path.join(D, _ini[clip]), ruta); return 'referencia'
    vid = os.path.join(RAIZ, 'videos', 'c', f'{N(clip)}.mp4')
    desde_cero = 'lying' in MOV[clip].split(', she ')[0] or clip in os.environ.get('DESDE_CERO', '').split()
    if os.path.exists(vid) and not desde_cero:
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', vid, '-frames:v', '1', ruta], check=True); return 'vídeo'
    # Sin imagen: la propia Wan lleva a la profesora (su retrato de pie) hasta la postura inicial y se usa el último fotograma.
    ref = os.path.join(D, 'referencias', 'principal-limpia.png')
    pos = MOV[clip].split(', she ')[0]
    prep = ruta.replace('.png', '-prep.mp4')
    _m = os.environ.get('MODELO'); os.environ['MODELO'] = '5b'  # la preparación va con el modelo barato
    animar(ref, prep, f'She calmly moves into the starting position and ends {pos}, then stays still in that position.', 4.0, 7)
    if _m is None: os.environ.pop('MODELO', None)
    else: os.environ['MODELO'] = _m
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-sseof', '-0.1', '-i', prep, '-frames:v', '1', '-update', '1', ruta], check=True)
    return 'preparación'

def encuadrar(ruta):
    # Recorta a la figura y la deja grande y centrada en un cuadrado del color del fondo (las poses tumbadas salían diminutas).
    from PIL import Image, ImageChops
    im = Image.open(ruta).convert('RGB'); fondo = im.getpixel((4, 4))
    dif = ImageChops.difference(im, Image.new('RGB', im.size, fondo)).convert('L').point(lambda v: 255 if v > 28 else 0)
    caja = dif.getbbox()
    if not caja: return
    x0, y0, x1, y1 = caja; m = int(0.12 * max(x1 - x0, y1 - y0))
    x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(im.width, x1 + m), min(im.height, y1 + m)
    lado = max(x1 - x0, y1 - y0, 256); lienzo = Image.new('RGB', (lado, lado), fondo)
    lienzo.paste(im.crop((x0, y0, x1, y1)), ((lado - (x1 - x0)) // 2, (lado - (y1 - y0)) // 2)); lienzo.save(ruta)

def hoja(mp4, png):
    n = int(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets',
                            '-of', 'csv=p=0', mp4], capture_output=True, text=True).stdout.strip() or 8)
    paso = max(1, (n + 7) // 8)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-vf', f"select='not(mod(n\\,{paso}))',scale=200:-1,tile=8x1", '-frames:v', '1', png], check=True)

# Los vídeos aprobados (videos/wan-aprobados.txt) nunca se vuelven a generar, ni con --solo, salvo FORZAR=1.
_ap = set(open(os.path.join(RAIZ, 'videos', 'wan-aprobados.txt')).read().split()) if os.path.exists(os.path.join(RAIZ, 'videos', 'wan-aprobados.txt')) else set()
if os.environ.get('FORZAR') != '1':
    for _c in [c for c in MOV if N(c) in _ap]: print('ya aprobado, se salta', N(_c) if False else N(_c), flush=True)
lista = [c for c in sorted(MOV) if (c in solo if solo else N(c) not in HECHOS) and (os.environ.get('FORZAR') == '1' or N(c) not in _ap)][:maximo]
print(len(lista), 'ejercicios', flush=True)
for c in lista:
    img = os.path.join(OUT, f'{N(c)}-inicio.png')
    try: fuente = inicio(c, img)
    except BaseException as e: print('sin inicio', c, repr(e)[:200], flush=True); continue
    if not fuente: print('sin imagen de inicio', c, flush=True); continue
    encuadrar(img)
    crudo = os.path.join(OUT, f'{N(c)}-crudo.mp4'); final = os.path.join(OUT, f'{N(c)}.mp4')
    for intento in range(4):
        try:
            animar(img, crudo, MOV[c], 3.0 if c in FIJOS else 5.0, int(os.environ.get('SEMILLA', '42')) + intento); break
        except SystemExit as e:
            m = re.search(r'(\d+):(\d\d):(\d\d)', str(e))
            espera = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + 30 if m else 120
            print('espera', espera, 's', flush=True)
            if espera > 3600: sys.exit('cuota agotada por hoy')
            time.sleep(espera)
    if not os.path.exists(crudo): continue
    # H.264 para el móvil, a 24 fps con fotogramas intermedios suaves.
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', crudo, '-vf', "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
                    '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', final], check=True)
    os.remove(crudo); hoja(final, os.path.join(OUT, f'{N(c)}.png'))
    # Lámina (imagen fija en acuarela) para la app: el primer fotograma del vídeo, ya con la postura correcta.
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', final, '-frames:v', '1', '-c:v', 'libwebp', '-quality', '82', os.path.join(OUT, f'{N(c)}.webp')], check=True)
    print('hecho', c, fuente, flush=True)
    if YOGA and c.startswith('quieta-'):
        # Lado contrario: el mismo vídeo volteado en horizontal (sin coste de GPU).
        esp = os.path.join(OUT, f'{c}~.mp4')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', final, '-vf', 'hflip', '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', esp], check=True)
