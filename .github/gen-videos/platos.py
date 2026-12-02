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
if sys.argv[1:2] == ['--trozo']:
    i, n = int(sys.argv[2]), int(sys.argv[3]); lista = [(k, x) for k, x in enumerate(platos) if k % n == i]
else:
    desde = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    hasta = int(sys.argv[2]) if len(sys.argv) > 2 else len(platos)
    lista = list(enumerate(platos))[desde:hasta]
lista = [(k, x) for k, x in lista if not os.path.exists(os.path.join(OUT, x['id'] + '.webp')) and not os.path.exists(os.path.join(HECHOS, x['id'] + '.webp'))]
if not lista: sys.exit(0)
pipe = StableDiffusionPipeline.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights('latent-consistency/lcm-lora-sdv1-5'); pipe.fuse_lora()
ESTILO = ('detailed watercolor food illustration of {p}, realistic proportions, rich texture, delicate ink outlines, soft watercolor washes and splashes, '
          'vibrant natural colors, glossy highlights, appetizing, centered, isolated on clean white watercolor paper background, high detail, cookbook illustration')
NEG = 'signature, artist name, initials, photo, photograph, text, letters, watermark, logo, signature, face, eyes, kawaii, cartoon character, people, hands, blurry, deformed, dark background, frame, border'
for k, x in lista:
    ruta = os.path.join(OUT, x['id'] + '.webp')
    t0 = time.time()
    # Semilla fija por plato (crc32, no hash(): ese cambia en cada ejecución).
    g = torch.Generator().manual_seed(zlib.crc32(x['id'].encode()) % (2**31))
    img = pipe(ESTILO.format(p=x['p']), negative_prompt=NEG, num_inference_steps=6, guidance_scale=1.5, width=512, height=384, generator=g).images[0]
    # Se recorta un poco el borde: ahí es donde el modelo a veces pinta una «firma».
    img = img.crop((18, 14, 512 - 18, 384 - 14))
    img.resize((360, 270)).save(ruta, 'WEBP', quality=72, method=6)
    print(k, x['id'], round(time.time() - t0, 1), 's', flush=True)
