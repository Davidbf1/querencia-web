# Imagen de referencia de cada profesor (de pie, de frente): la misma persona, ropa y fondo para todos los clips (IP-Adapter).
import os, sys, torch
sys.path.insert(0, '/home/user/Pruebas/herramientas/imagenes')
import videos as V
from PIL import Image
from diffusers import StableDiffusionControlNetPipeline, ControlNetModel, LCMScheduler
torch.set_num_threads(4)
cn = ControlNetModel.from_pretrained('lllyasviel/control_v11p_sd15_openpose', torch_dtype=torch.float32)
pipe = StableDiffusionControlNetPipeline.from_pretrained('Lykon/dreamshaper-8', controlnet=cn, torch_dtype=torch.float32, safety_checker=None, requires_safety_checker=False)
pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
pipe.load_lora_weights('latent-consistency/lcm-lora-sdv1-5'); pipe.fuse_lora()
S = 512; esq = V.esqueleto(V.FORMAS['montana'], S)
prompt = os.environ.get('P') or V.YOGA_P.format(d='standing tall in mountain pose, arms relaxed at her sides')
pe, ne = V.embeber(pipe, V.ESTILO + ', ' + prompt, V.NEG)
# Opcional: partir de la referencia principal (ropa, fondo, estilo) con IP-Adapter y cambiar solo la persona.
kw = {}
if os.environ.get('IPREF'):
    pipe.load_ip_adapter('h94/IP-Adapter', subfolder='models', weight_name='ip-adapter-plus_sd15.safetensors', image_encoder_folder='models/image_encoder')
    pipe.set_ip_adapter_scale(float(os.environ.get('IPS', 0.5))); kw['ip_adapter_image'] = Image.open(os.environ['IPREF']).convert('RGB')
ims = []
for s in [int(x) for x in sys.argv[1:]] or [1, 2, 3, 4, 5, 6]:
    im = pipe(prompt_embeds=pe, negative_prompt_embeds=ne, image=esq, num_inference_steps=6, guidance_scale=float(os.environ.get('GUIA', 2.0)), width=S, height=S,
              generator=torch.Generator().manual_seed(s), **kw).images[0]
    im.save(f'ref_{s}.png'); ims.append(im); print('ok', s, flush=True)
h = Image.new('RGB', (S * len(ims) // 2, S // 2))
for i, im in enumerate(ims): h.paste(im.resize((S // 2, S // 2)), (S // 2 * i, 0))
h.save('hoja.jpg')
