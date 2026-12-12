# Acuarelas detalladas de cada plato (estilo ilustración de comida en acuarela sobre papel blanco), con Stable Diffusion 1.5
# (DreamShaper 8, licencia CreativeML OpenRAIL-M) + LCM-LoRA, en CPU y sin coste. Lee platos.json (src/domain/plato-prompt.ts).
# Uso: python3 platos.py [desde] [hasta]  |  python3 platos.py --trozo i n (para repartir en GitHub Actions)   → out/platos/<id>.webp (360×270). Salta las que ya existen.
import json, os, sys, time, zlib, torch
from diffusers import StableDiffusionPipeline, LCMScheduler
torch.set_num_threads(os.cpu_count() or 4)
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'platos')); os.makedirs(OUT, exist_ok=True)
platos = json.load(open(os.path.join(D, 'platos.json')))
HECHOS = os.environ.get('HECHOS', OUT)
# REHACER=1: se pintan de nuevo aunque ya existan (p. ej., tras mejorar las descripciones).
REHACER = os.environ.get('REHACER') == '1'
if sys.argv[1:2] == ['--solo']:
    ids = set(sys.argv[2:]); lista = [(k, x) for k, x in enumerate(platos) if x['id'] in ids]
    # Lista larga repartida entre varias máquinas: TROZO=i NTROZOS=n se queda con uno de cada n.
    if os.environ.get('NTROZOS'): i, n = int(os.environ['TROZO']), int(os.environ['NTROZOS']); lista = [x for j, x in enumerate(lista) if j % n == i]
elif sys.argv[1:2] == ['--trozo']:
    i, n = int(sys.argv[2]), int(sys.argv[3]); lista = [(k, x) for k, x in enumerate(platos) if k % n == i]
else:
    desde = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    hasta = int(sys.argv[2]) if len(sys.argv) > 2 else len(platos)
    lista = list(enumerate(platos))[desde:hasta]
lista = [(k, x) for k, x in lista if not os.path.exists(os.path.join(OUT, x['id'] + '.webp')) and (REHACER or not os.path.exists(os.path.join(HECHOS, x['id'] + '.webp')))]
if not lista: sys.exit(0)
pipe = StableDiffusionPipeline.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights('latent-consistency/lcm-lora-sdv1-5'); pipe.fuse_lora()
# Comprobación: CLIP (openai/clip-vit-base-patch32, licencia MIT) puntúa cuánto se parece cada intento al plato descrito
# y frente a errores típicos (cuenco vacío, una verdura suelta); se queda el mejor de INTENTOS.
from transformers import CLIPModel, CLIPProcessor
clip = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval(); proc = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
INTENTOS = int(os.environ.get('INTENTOS', '3'))
MALOS = ['an empty bowl', 'an empty plate', 'a single whole tomato', 'a single raw vegetable', 'a lemon', 'a person', 'text']
def puntuar(imgs, ver):
    textos = [f'an illustration of {ver}'] + [f'an illustration of {m}' for m in MALOS]
    with torch.no_grad():
        e = proc(text=textos, images=imgs, return_tensors='pt', padding=True, truncation=True)
        pr = clip(**e).logits_per_image.softmax(-1)
    return pr[:, 0].tolist()
# El estilo va delante: CLIP corta el texto a 77 piezas y lo del final se pierde (salía como foto en vez de acuarela).
ESTILO = 'watercolor painting, cookbook food illustration, ink outlines, soft washes, white paper background. {p}'
NEG = 'photo, photorealistic, 3d render, signature, artist name, initials, photo, photograph, text, letters, watermark, logo, signature, face, eyes, kawaii, cartoon character, people, hands, blurry, deformed, dark background, frame, border'
for k, x in lista:
    ruta = os.path.join(OUT, x['id'] + '.webp')
    t0 = time.time()
    # Semilla fija por plato (crc32, no hash(): ese cambia en cada ejecución).
    g = torch.Generator().manual_seed(zlib.crc32(x['id'].encode()) % (2**31))
    imgs = pipe(ESTILO.format(p=x['p']), negative_prompt=NEG + ', empty bowl, empty plate', num_inference_steps=6, guidance_scale=1.5, width=512, height=384, generator=g, num_images_per_prompt=INTENTOS).images
    notas = puntuar(imgs, x.get('ver') or x['p'])
    mejor = max(range(len(imgs)), key=lambda i: notas[i]); img = imgs[mejor]
    if notas[mejor] < 0.5: print('  ⚠ dudosa', x['id'], round(notas[mejor], 2), flush=True)
    # Se recorta un poco el borde: ahí es donde el modelo a veces pinta una «firma».
    img = img.crop((18, 14, 512 - 18, 384 - 14))
    img.resize((360, 270)).save(ruta, 'WEBP', quality=72, method=6)
    print(k, x['id'], round(time.time() - t0, 1), 's', 'nota', round(notas[mejor], 2), flush=True)
