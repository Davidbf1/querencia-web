"""El movimiento real entre dos posturas, fotograma a fotograma (Wan2.1-Fun 1.3B, Apache 2.0): se le da la primera y la última imagen y calcula lo de en medio,
solo en el recuadro de la persona.   python mueve.py <trabajos.json> <nombre[,nombre…]> <salida>
Trabajo: {n, ini, fin, orden, recorte: "x0,y0,lado", tam, cuadros, pasos, guia, semilla, shift}. Con «de» (un vídeo suave hecho con alisa.py, en fotos/) y «fuerza» (0-1) no empieza de cero:
repasa ese movimiento y devuelve la nitidez a las manos sin cambiar el ritmo. Sale <n>.mp4 (casi sin pérdida, para montar) y <n>.jpg (tira para revisar)."""
import json, os, subprocess, sys, time, numpy as np, torch
from accelerate import init_empty_weights
from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline, WanTransformer3DModel
from transformers import CLIPImageProcessor, CLIPVisionConfig, CLIPVisionModel
from PIL import Image
from remoto import Remoto
AQUI = os.path.dirname(os.path.abspath(__file__)); D = 'engineerA314/Wan2.1-Fun-V1.1-1.3B-InP-Diffusers'
lista, cuales, sal = sys.argv[1], sys.argv[2].split(','), sys.argv[3]; os.makedirs(sal, exist_ok=True)
T = [t for t in json.load(open(lista)) if t['n'] in cuales and not os.path.exists(f"{sal}/{t['n']}.mp4")]
if not T: sys.exit()
torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); t0 = time.time(); di = lambda *q: print(round(time.time() - t0), 's', *q, flush=True)
def carga(cls, sub, f, tipo, cfg=None):
    with init_empty_weights(include_buffers=False): m = cls.from_config(cls.load_config(D, subfolder=sub)) if cfg is None else cls(cfg)
    R = Remoto(D, f'{sub}/{f}'); q = set(m.state_dict()); p = {(c if c in q else c.removeprefix('vision_model.')): v.to(tipo) for c, v in R.varios(list(R.h)).items()}
    r = m.load_state_dict(p, strict=False, assign=True); assert not r.missing_keys, r.missing_keys[:3]; di(sub, 'listo'); return m.eval()
foto = lambda f: Image.open(os.path.join(AQUI, 'fotos', f)).convert('RGB')
pr = CLIPImageProcessor.from_pretrained(D, subfolder='image_processor'); ojos = carga(CLIPVisionModel, 'image_encoder', 'model.safetensors', torch.float32, CLIPVisionConfig.from_pretrained(D, subfolder='image_encoder'))
for t in T:
    x, y, L = map(int, t['recorte'].split(',')); t['im'] = [foto(t[c]).crop((x, y, x + L, y + L)).resize((t['tam'],) * 2, 3) for c in ('ini', 'fin')]
    with torch.no_grad(): t['ve'] = ojos(**pr(images=t['im'][:1], return_tensors='pt'), output_hidden_states=True).hidden_states[-2]
del ojos
vae = carga(AutoencoderKLWan, 'vae', 'diffusion_pytorch_model.safetensors', torch.float32); red = carga(WanTransformer3DModel, 'transformer', 'diffusion_pytorch_model.safetensors', torch.bfloat16)
F = torch.load(os.path.join(AQUI, 'frases.pt')); e = lambda c: torch.nn.functional.pad(F[c], (0, 0, 0, 512 - len(F[c])))[None]
class Repaso(UniPCMultistepScheduler):
    """Empieza en el punto de ruido que se le diga, no en el ruido total."""
    desde = 0
    def set_timesteps(s, *a, **k): super().set_timesteps(*a, **k); s.timesteps, s.sigmas = s.timesteps[s.desde:], s.sigmas[s.desde:]
def partida(t, sch):
    """El vídeo suave, pasado al espacio del modelo y con el ruido justo para que repinte el detalle y respete el gesto."""
    if 'de' not in t: return None
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(AQUI, 'fotos', t['de']), '-vf', f"scale={t['tam']}:{t['tam']}", '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    v = torch.from_numpy(np.frombuffer(b, np.uint8).reshape(-1, t['tam'], t['tam'], 3).copy())[:t['cuadros']]; assert len(v) == t['cuadros'], len(v); v = (v.permute(3, 0, 1, 2)[None].float() / 127.5 - 1)
    with torch.no_grad(): z = vae.encode(v).latent_dist.mode()
    m, d = (torch.tensor(q).view(1, -1, 1, 1, 1) for q in (vae.config.latents_mean, vae.config.latents_std)); z = (z - m) / d
    sch.set_timesteps(t['pasos']); sch.desde = int((sch.sigmas[:-1] - t['fuerza']).abs().argmin()); g = float(sch.sigmas[sch.desde]); di(t['n'], 'repasa desde', round(g, 3), 'pasos', t['pasos'] - sch.desde)
    return z * (1 - g) + g * torch.randn(z.shape, generator=torch.Generator().manual_seed(t['semilla']))
for t in T:
    sch = Repaso.from_pretrained(D, subfolder='scheduler', flow_shift=t.get('shift', 3)); z0 = partida(t, sch)
    pipe = WanImageToVideoPipeline(tokenizer=None, text_encoder=None, vae=vae, scheduler=sch, image_processor=pr, image_encoder=None, transformer=red); pipe.encode_image = lambda *q, v=t['ve']: v
    o = pipe(image=t['im'][0], last_image=t['im'][1], prompt_embeds=e(t['orden']), negative_prompt_embeds=e('no'), height=t['tam'], width=t['tam'], num_frames=t['cuadros'], num_inference_steps=t['pasos'], latents=z0, guidance_scale=float(t['guia']),
             generator=torch.Generator().manual_seed(t['semilla']), output_type='np', callback_on_step_end=lambda p, i, s, q: (di(t['n'], 'paso', i + 1), q)[1]).frames[0]
    o = (o * 255).round().astype(np.uint8); f = f"{sal}/{t['n']}"
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f"{o.shape[2]}x{o.shape[1]}", '-r', '16', '-i', '-', '-c:v', 'libx264', '-crf', '8', '-preset', 'slow', '-pix_fmt', 'yuv444p', f'{f}.tmp.mp4'], input=o.tobytes(), check=True)
    q = np.linspace(0, len(o) - 1, 12).round().astype(int); w = 480; H = Image.new('RGB', (w * 4, w * 3))
    for i, j in enumerate(q): H.paste(Image.fromarray(o[j]).resize((w, w), 1), (i % 4 * w, i // 4 * w))
    H.save(f'{f}.jpg', quality=88); os.replace(f'{f}.tmp.mp4', f'{f}.mp4'); di(t['n'], 'hecho', o.shape)
