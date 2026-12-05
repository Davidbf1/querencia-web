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
  'prueba-tac': (f'{PACIENTE} lying on a table passing through a slim white CT scanner ring, {TECNICA} behind a glass window, emergency hospital', 'a CT scanner with a patient'),
  'prueba-pet': (f'a nurse giving {PACIENTE} a small injection in the arm, next to a white PET scanner ring, a screen shows a brain glowing warm colors', 'a PET scan with a patient'),
  'prueba-spect': (f'{PACIENTE} lying under a gamma camera with two large square detector heads rotating around the head, {TECNICA}', 'a SPECT gamma camera with a patient'),
  'prueba-eeg': (f'{PACIENTE} sitting relaxed wearing a soft cap with many small colored electrodes and thin wires, a screen shows wavy brain wave lines, {TECNICA}', 'a person wearing an EEG electrode cap'),
  'prueba-psg': (f'{PACIENTE} sleeping peacefully in a cozy sleep lab bed at night with small sensors on the head and chest, a monitor with sleep wave lines, moonlight', 'a sleep study in a sleep lab'),
  'prueba-meg': (f'{PACIENTE} sitting in a chair with the head inside a large white helmet shaped machine, magnetically shielded room, futuristic', 'a MEG scanner helmet with a seated person'),
  'prueba-nirs': ('a happy baby sitting on a parent lap wearing a soft cap with small glowing near infrared lights, a researcher with a tablet, gentle lab', 'a baby wearing an fNIRS cap'),
  # Figuras del libro del cerebro.
  'fig-neurona': ('a single detailed neuron cell, round cell body with nucleus, branching dendrites and a long axon with myelin sheaths, glowing electric impulse, scientific illustration', 'a neuron cell'),
  'fig-sinapsis': ('a close up of a synapse between two neurons, small vesicles releasing glowing neurotransmitter molecules across the gap to receptors, scientific illustration', 'a synapse between neurons'),
  'fig-adn': ('a DNA double helix twisting next to a strand of RNA and folded proteins, glowing molecules, scientific illustration', 'a DNA double helix'),
  'fig-desarrollo': ('the development of the human brain shown as a sequence from a tiny embryo neural tube to a fetal brain to a newborn brain, scientific illustration', 'stages of brain development'),
  'fig-planos': ('a human brain shown three times cut into axial, sagittal and coronal slices, scientific anatomical illustration', 'brain anatomical slices'),
  'fig-resonancia': ('a cutaway of a futuristic MRI scanner showing the ring magnet and coils around a patient head, scientific illustration', 'an MRI scanner cutaway'),
  'fig-maquina-tac': ('a cutaway of a CT scanner ring showing the x ray tube and detectors rotating around a patient head, scientific illustration', 'a CT scanner cutaway'),
  'fig-maquina-pet': ('a cutaway of a PET scanner ring of detectors around a patient head with small glowing particles, scientific illustration', 'a PET scanner cutaway'),
  'fig-maquina-eeg': ('a human head wearing an EEG cap with electrodes and colorful brain wave lines flowing out, scientific illustration', 'an EEG cap with brain waves'),
  'fig-maquina-meg': ('a cutaway of a MEG helmet with many small magnetic sensors around a person head and soft magnetic field lines, scientific illustration', 'a MEG helmet cutaway'),
}
# El estilo va delante: CLIP corta el texto a 77 piezas.
ESTILO = 'delicate watercolor illustration, fine ink lines, soft lavender peach mint and sky blue washes, futuristic clean medical, precise detail, white paper. {p}'
NEG = 'photo, photorealistic, 3d render, text, letters, words, watermark, logo, signature, blurry, deformed, extra limbs, bad hands, ugly face, gore, blood, scary, dark, frame, border'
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
INTENTOS = int(os.environ.get('INTENTOS', '4'))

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
