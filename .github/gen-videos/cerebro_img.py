# Acuarelas del cerebro y de cómo se estudia (persona + máquina), con Stable Diffusion 1.5 (DreamShaper 8, CreativeML OpenRAIL-M)
# + LCM-LoRA, en CPU y sin coste. Paleta de Querencia (lavanda, melocotón, menta, azul cielo), toque futurista y detalle científico.
# CLIP (openai/clip-vit-base-patch32, MIT) elige el mejor de INTENTOS frente a errores típicos.
# Uso: python3 cerebro_img.py [--solo id ...] | --trozo i n   → out/cerebro-img/<id>.webp (720×360).
import os, sys, time, zlib, torch
from diffusers import StableDiffusionPipeline, LCMScheduler
torch.set_num_threads(os.cpu_count() or 4)
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('SALIDA', os.path.join(D, 'out', 'cerebro-img')); os.makedirs(OUT, exist_ok=True)

PACIENTE = 'a calm adult patient'
TECNICA = 'a friendly radiographer in lavender scrubs'
FIGURAS = {
  # Cómo se estudia el cerebro: la persona y la máquina.
  'prueba-rm': (f'{PACIENTE} lying on the table sliding into a large white futuristic MRI scanner tunnel, {TECNICA} smiling beside the control panel, bright clean hospital room', 'a person entering an MRI scanner'),
  'prueba-rmf': (f'{PACIENTE} inside an MRI scanner looking at a small mirror screen with images, a monitor in the control room shows a brain with glowing colored active areas, {TECNICA}', 'a functional MRI brain scan session'),
  'prueba-dti': ('a monitor showing a colorful brain tractography, bundles of fibers like rainbow highways in a translucent brain, a futuristic MRI scanner in the background', 'brain tractography fibers'),
  'prueba-tac': ('a middle aged man lying on his back on a narrow motorized table, his head inside a large white donut shaped CT scanner ring, side view of the whole machine, a radiographer behind a control window', 'a CT scanner with a patient'),
  'prueba-pet': (f'a nurse giving {PACIENTE} a small injection in the arm, next to a white PET scanner ring, a screen shows a brain glowing warm colors', 'a PET scan with a patient'),
  'prueba-spect': ('an older woman lying on her back on a scanner table, two big flat square gray detector panels close to her head on a rotating gantry, side view of the whole machine, a technician', 'a SPECT gamma camera with a patient'),
  'prueba-eeg': (f'{PACIENTE} sitting relaxed wearing a soft cap with many small colored electrodes and thin wires, a screen shows wavy brain wave lines, {TECNICA}', 'a person wearing an EEG electrode cap'),
  'prueba-psg': (f'{PACIENTE} sleeping peacefully in a cozy sleep lab bed at night with small sensors on the head and chest, a monitor with sleep wave lines, moonlight', 'a sleep study in a sleep lab'),
  'prueba-meg': (f'{PACIENTE} sitting in a chair with the head inside a large white helmet shaped machine, magnetically shielded room, futuristic', 'a MEG scanner helmet with a seated person'),
  'prueba-nirs': ('a happy baby sitting on a parent lap wearing a soft cap with small glowing near infrared lights, a researcher with a tablet, gentle lab', 'a baby wearing an fNIRS cap'),
  # Figuras del libro del cerebro.
  'fig-neurona': ('a single detailed neuron cell, round cell body with nucleus, branching dendrites and a long axon with myelin sheaths, glowing electric impulse, scientific illustration', 'a neuron cell'),
  'fig-sinapsis': ('textbook biology diagram of a chemical synapse: a rounded axon terminal on top filled with small round vesicles, a narrow gap, a dendrite below with receptors, tiny dots crossing the gap, cross section', 'a synapse between neurons'),
  'fig-adn': ('a DNA double helix twisting next to a strand of RNA and folded proteins, glowing molecules, scientific illustration', 'a DNA double helix'),
  'fig-desarrollo': ('textbook embryology plate: a row of five human fetal brains growing from small and smooth to large and folded, side views, left to right, on white', 'stages of brain development'),
  'fig-planos': ('anatomy textbook plate: three slices of a human brain side by side, a top view slice, a side view slice and a front view slice, showing folds and inner structures, on white', 'brain anatomical slices'),
  'fig-resonancia': ('a cutaway of a futuristic MRI scanner showing the ring magnet and coils around a patient head, scientific illustration', 'an MRI scanner cutaway'),
  'fig-maquina-tac': ('technical cutaway drawing of a CT scanner: a big ring opened to show the x ray tube on one side and a curved row of detectors on the other, fan shaped beam crossing a patient head lying in the center', 'a CT scanner cutaway'),
  'fig-maquina-pet': ('a cutaway of a PET scanner ring of detectors around a patient head with small glowing particles, scientific illustration', 'a PET scanner cutaway'),
  'fig-maquina-eeg': ('a young man seen from the side wearing a stretchy fabric cap covered with many small round electrodes and thin colored wires, a monitor beside him with several wavy line traces', 'an EEG cap with brain waves'),
  'fig-maquina-meg': ('technical cutaway drawing of a MEG scanner: a large white cylinder hanging over a seated woman head, its inside lined with many small sensors in a helmet shape, a cooling tank above', 'a MEG helmet cutaway'),
}
# El estilo va delante: CLIP corta el texto a 77 piezas.
ESTILO = 'loose watercolor painting on textured paper, fine ink lines, lavender peach and mint washes, clean futuristic medical, accurate. {p}'
NEG = 'anime, manga, purple hair, headphones, astronaut, plant, flower, photo, photorealistic, 3d render, text, letters, words, watermark, logo, signature, blurry, deformed, extra limbs, bad hands, ugly face, gore, blood, scary, dark, frame, border'
MALOS = ['text and letters', 'a blurry mess', 'a deformed person', 'a frightening scene', 'an empty room']

if sys.argv[1:2] == ['--solo']:
    ids = [i for i in FIGURAS if i in set(sys.argv[2:])]
elif sys.argv[1:2] == ['--trozo']:
    i, n = int(sys.argv[2]), int(sys.argv[3]); ids = [x for k, x in enumerate(FIGURAS) if k % n == i]
else:
    ids = list(FIGURAS)
ids = [i for i in ids if not os.path.exists(os.path.join(OUT, i + '.webp'))]
if not ids: sys.exit(0)

pipe = StableDiffusionPipeline.from_pretrained('Lykon/dreamshaper-8', torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights('latent-consistency/lcm-lora-sdv1-5'); pipe.fuse_lora()
from transformers import CLIPModel, CLIPProcessor
clip = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval(); proc = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
INTENTOS = int(os.environ.get('INTENTOS', '6'))

def puntuar(imgs, ver):
    textos = [f'a watercolor illustration of {ver}'] + [f'an image of {m}' for m in MALOS]
    with torch.no_grad():
        e = proc(text=textos, images=imgs, return_tensors='pt', padding=True, truncation=True)
        pr = clip(**e).logits_per_image.softmax(-1)
    return pr[:, 0].tolist()

for id_ in ids:
    p, ver = FIGURAS[id_]
    t0 = time.time()
    g = torch.Generator().manual_seed(zlib.crc32(id_.encode()) % (2**31))
    imgs = pipe(ESTILO.format(p=p), negative_prompt=NEG, num_inference_steps=8, guidance_scale=1.6, width=768, height=384, generator=g, num_images_per_prompt=INTENTOS).images
    notas = puntuar(imgs, ver)
    mejor = max(range(len(imgs)), key=lambda i: notas[i])
    # Se recorta un poco el borde (ahí el modelo a veces pinta una «firma»).
    img = imgs[mejor].crop((16, 8, 768 - 16, 384 - 8)).resize((720, 360))
    img.save(os.path.join(OUT, id_ + '.webp'), 'WEBP', quality=80, method=6)
    print(id_, round(time.time() - t0, 1), 's nota', round(notas[mejor], 2), flush=True)
