# Pinta a los profesores de las clases en cine de animación 3D: cada postura sigue un esqueleto exacto y se comprueba al terminar.
# Uso: python figuras.py meditacion,yoga,fondos <trozo> <trozos> [filtro]   → sal/*.webp (postura, escena tumbada o sitio) y sal/*.json (articulaciones)
import ctypes, gc, io, json, os, subprocess, sys, time, cv2, numpy as np, torch, torch.nn.functional as F
from PIL import Image
from lista import HECHAS, LUGARES, POSE, items
D = os.path.dirname(os.path.abspath(__file__)); T0 = time.time(); B = 'stabilityai/stable-diffusion-xl-base-1.0'; BF = torch.bfloat16
torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); _c = open('/proc/cpuinfo').read(); RAPIDO = ('amx_bf16' in _c or 'avx512_bf16' in _c) and not os.environ.get('LENTO')
HOMBRES = ('kofi', 'hugo', 'wei')
CARA = dict(lia='beautiful 30 year old woman, brown hair in a bun', awa='beautiful 30 year old black woman, curly afro', kofi='handsome 35 year old black man, buzz cut, trimmed beard, broad shoulders',
  hugo='handsome 35 year old blond man, short hair, light stubble, broad shoulders', wei='handsome 35 year old asian man, short black hair, broad shoulders', freya='beautiful 30 year old redhead woman, ponytail')
# Ropa propia de cada uno y distinta en cada sección; dentro de una clase no cambia.
ROPA = dict(
  meditacion=dict(lia='matching sage green long sleeve crew neck sweater and pants', awa='matching marigold yellow long sleeve crew neck sweater and pants', kofi='matching indigo blue long sleeve crew neck sweater and pants', hugo='matching terracotta long sleeve crew neck sweater and pants', wei='matching burgundy long sleeve crew neck sweater and pants', freya='matching teal long sleeve crew neck sweater and pants'),
  mindfulness=dict(lia='matching dusty rose long sleeve crew neck sweater and pants', awa='matching emerald green long sleeve crew neck sweater and pants', kofi='matching mustard yellow long sleeve crew neck sweater and pants', hugo='matching sky blue long sleeve crew neck sweater and pants', wei='matching forest green long sleeve crew neck sweater and pants', freya='matching lavender long sleeve crew neck sweater and pants'),
  yoga=dict(lia='matching coral crew neck t-shirt and leggings', awa='matching turquoise crew neck t-shirt and leggings', kofi='matching olive green crew neck t-shirt and joggers', hugo='matching navy blue crew neck t-shirt and joggers', wei='matching white crew neck t-shirt and joggers', freya='matching plum crew neck t-shirt and leggings'))
K = {k[7:]: np.array(v, float) for k, v in json.load(open(f'{D}/esq.json')).items()}
# ---------- esqueletos
def adulto(k, q):
    """Proporciones de adulto: el muñeco del que salen tiene los hombros estrechos y la cabeza grande."""
    k = k.copy(); v = k[5, :2] - k[6, :2]; h = q in HOMBRES; f = dict(kofi=.5, hugo=.5, wei=.42).get(q, .18)
    if np.linalg.norm(v) > 14:
        for a, s in ((5, .5), (6, -.5)): k[a, :2] += v * s * f; k[a + 2, :2] += v * s * f * .75
        for a, s in ((11, .5), (12, -.5)): k[a, :2] += (k[11, :2] - k[12, :2]) * s * (f * .35)
    ok = k[:5, 2] > 0; b = (k[5, :2] + k[6, :2]) / 2
    if ok.any(): k[:5, :2] = b + (k[:5, :2] - b) * (.93 if h else .96); n = k[:5, :2][ok].mean(0); k[:5, :2] = n + (k[:5, :2] - n) * (.80 if h else .86)
    return k
CENITAL = {'tumbado': (((66, 200), (84, 258)), 'arms on the floor beside the body, palms up'), 'tumbado-vientre': (((68, 200), (14, 238)), 'both hands on belly')}
def cenital(q, n):
    """Tumbado visto desde arriba: en el lienzo es una figura «de pie», que el pintor sabe hacer sin deformar."""
    h = q in HOMBRES; e, c = (44, 19) if h else (36, 21); (cx, cy), (mx, my) = CENITAL[n][0]
    return np.array([(x, y, 1.) for x, y in [(240, 96), (248, 89), (232, 89), (256, 94), (224, 94), (240 + e, 142), (240 - e, 142), (240 + cx, cy), (240 - cx, cy), (240 + mx, my), (240 - mx, my), (240 + c, 262), (240 - c, 262), (262, 345), (218, 345), (272, 418), (208, 418)]])
def medio(a, b, t):
    """Postura a medio camino: hombros y caderas en línea recta; brazos y piernas giran, así no encogen."""
    k = a * (1 - t) + b * t; k[:, 2] = np.minimum(a[:, 2], b[:, 2])
    for c in ((5, 7, 9), (6, 8, 10), (11, 13, 15), (12, 14, 16)):
        for p, h in zip(c, c[1:]):
            u, v = a[h, :2] - a[p, :2], b[h, :2] - b[p, :2]; l = np.hypot(*u) * (1 - t) + np.hypot(*v) * t; x, y = np.arctan2(u[1], u[0]), np.arctan2(v[1], v[0]); d = (y - x + np.pi) % (2 * np.pi) - np.pi
            k[h, :2] = k[p, :2] + l * np.array([np.cos(x + d * t), np.sin(x + d * t)])
    return k
def mide(im, k):
    """Error medio (en píxeles de 480) entre la postura pintada y la pedida."""
    import pose
    z = cv2.resize(im, (480, 480), interpolation=cv2.INTER_AREA); ok = k[:, 2] > 0; x0, y0 = k[ok, :2].min(0) - 25; x1, y1 = k[ok, :2].max(0) + 25; c = ((x0 + x1) / 2, (y0 + y1) / 2); mejor = (1e9, None)
    for a in (0, 90, -90, 180):
        M = cv2.getRotationMatrix2D(c, a, 1); M[:, 2] += 240 - np.array(c); g = cv2.warpAffine(z, M, (480, 480), borderMode=cv2.BORDER_REPLICATE); w, h = (x1 - x0, y1 - y0) if a in (0, 180) else (y1 - y0, x1 - x0)
        r = pose.pose(g, (240 - w / 2, 240 - h / 2, 240 + w / 2, 240 + h / 2)); I = cv2.invertAffineTransform(M); r[:, :2] = r[:, :2] @ I[:, :2].T + I[:, 2]; J = np.arange(5, 17)
        for jj in (J, np.array([6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15])):
            e = np.minimum(np.linalg.norm(r[jj, :2] - k[J, :2], axis=1), 60).mean()
            if e < mejor[0]: mejor = (float(e), r.tolist())
    return mejor
# ---------- pintor
def ligera(m):
    """Sin instrucciones bf16 (las máquinas normales): los pesos se guardan en 16 bits y cada capa calcula en 32. Cabe en 16 GB."""
    for x in m.modules():
        if isinstance(x, torch.nn.Linear): x.forward = (lambda s: lambda y, *a: F.linear(y.float(), s.weight.float(), None if s.bias is None else s.bias.float()))(x)
        elif isinstance(x, torch.nn.Conv2d): x.forward = (lambda s: lambda y, *a: F.conv2d(y.float(), s.weight.float(), None if s.bias is None else s.bias.float(), s.stride, s.padding, s.dilation, s.groups))(x)
        elif isinstance(x, (torch.nn.GroupNorm, torch.nn.LayerNorm)): x.float()
class Memoria:
    """Cada postura «mira» la imagen de referencia del profesor (la primera, sentado): misma cara, mismo pelo y misma ropa en toda la clase."""
    def __init__(self, unet, fuerza=1.):
        self.modo, self.m, self.paso, self.fuerza = None, {}, 0, fuerza
        for n, a in unet.named_modules():
            if n.endswith('attn1'): a.set_processor(Atento(self, n))
        unet.register_forward_pre_hook(lambda *_: setattr(self, 'paso', self.paso + 1))
    def pon(self, modo): self.modo, self.paso = modo, 0
class Atento:
    def __init__(self, mem, n): self.mem, self.n = mem, n
    def __call__(self, attn, h, encoder_hidden_states=None, attention_mask=None, temb=None, *a, **k):
        m = self.mem; c = h
        if m.modo == 'guarda': m.m[m.paso, self.n] = h.clone()
        elif m.modo == 'mira' and (m.paso, self.n) in m.m: c = torch.cat([h, m.m[m.paso, self.n]], 1)
        q, ke, v = attn.to_q(h), attn.to_k(c), attn.to_v(c); b, n = h.shape[0], attn.heads; f = lambda t: t.view(b, -1, n, t.shape[-1] // n).transpose(1, 2); ms = None
        if c is not h and m.fuerza != 1: ms = torch.zeros(1, 1, 1, c.shape[1], dtype=q.dtype); ms[..., h.shape[1]:] = float(np.log(m.fuerza))
        r = F.scaled_dot_product_attention(f(q), f(ke), f(v), attn_mask=ms).transpose(1, 2).reshape(b, -1, q.shape[-1]); return attn.to_out[0](r)
def carga(textos):
    from diffusers import AutoencoderKL, ControlNetModel, EulerDiscreteScheduler, StableDiffusionXLControlNetImg2ImgPipeline, StableDiffusionXLControlNetPipeline, StableDiffusionXLPipeline, UNet2DConditionModel
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    with torch.device('meta'): u = UNet2DConditionModel.from_config(UNet2DConditionModel.load_config(B, subfolder='unet'))
    s = EulerDiscreteScheduler.from_pretrained(B, subfolder='scheduler', timestep_spacing='trailing'); vae = AutoencoderKL.from_pretrained('madebyollin/sdxl-vae-fp16-fix', torch_dtype=torch.float32)
    t = StableDiffusionXLPipeline.from_pretrained(B, unet=u, vae=vae, scheduler=s, torch_dtype=BF, variant='fp16'); vae.float(); E = {}; DT = BF if RAPIDO else torch.float32
    with torch.no_grad():
        for x in dict.fromkeys(textos):
            a, _, b, _ = t.encode_prompt(x, do_classifier_free_guidance=False, device='cpu'); E[x] = dict(prompt_embeds=a.to(DT), pooled_prompt_embeds=b.to(DT))
    del t; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
    u.load_state_dict({q: v.to(BF) for q, v in load_file(hf_hub_download('ByteDance/SDXL-Lightning', 'sdxl_lightning_4step_unet.safetensors')).items()}, assign=True); u.eval()
    ex = dict(vae=vae, unet=u, scheduler=s, text_encoder=None, text_encoder_2=None, tokenizer=None, tokenizer_2=None)
    cn = ControlNetModel.from_pretrained('xinsir/controlnet-openpose-sdxl-1.0', torch_dtype=BF); cn.eval(); p = StableDiffusionXLControlNetPipeline(controlnet=cn, **ex)
    p.otro = StableDiffusionXLControlNetImg2ImgPipeline(controlnet=cn, **ex); p.fondo = StableDiffusionXLPipeline(**ex); [z.set_progress_bar_config(disable=True) for z in (p.otro, p.fondo)]
    if RAPIDO: vae.to(BF)
    else: ligera(u); ligera(vae); ligera(cn)
    gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0); vae.enable_tiling(); vae.tile_sample_min_size, vae.tile_latent_min_size = 768, 96; p.set_progress_bar_config(disable=True); print('listo', RAPIDO, open('/proc/self/status').read().split('VmRSS:')[1].split('kB')[0].strip(), 'kB', round(time.time() - T0), 's', flush=True); return p, E
def pide(q, n, sec): return f'3d animated feature film still, {CARA[q]}, fully clothed, wearing {ROPA[sec][q]}, barefoot, {POSE[n]}, on a yoga mat, serene face, cinematic soft light, highly detailed render, plants, window'
def pide_tumbado(q, n, sec, suelo): return f'3d animated feature film still, overhead view of a sleeping {CARA[q]}, closed eyelids, asleep, wearing {ROPA[sec][q]}, barefoot, lying on a yoga mat, {CENITAL[n][1]}, {suelo}'
def tiempo(): return time.time() - T0 < float(os.environ.get('MINUTOS', 300)) * 60
BG = '3d animated feature film background, cinematic lighting, highly detailed render, {}, nobody, empty scene, wide empty floor with a round rug in the foreground, clear center'
def texto(x):
    _, tipo, sec, q, n, d = x
    if tipo == 'fondo': return BG.format(LUGARES[q][n][0])
    if tipo == 'tum': return pide_tumbado(q, n, sec, LUGARES[q][d][1])
    return pide(q, n if tipo == 'fig' or d > 50 else 'sentado', sec)
def ya(nombre):
    """Una postura ya pintada."""
    f = f'sal/{nombre}.webp'; return Image.open(f if os.path.exists(f) else io.BytesIO(subprocess.run(['git', 'show', f'FETCH_HEAD:{nombre}.webp'], capture_output=True, check=True).stdout)).convert('RGB')
if __name__ == '__main__':
    os.makedirs('sal', exist_ok=True); filtro = sys.argv[4] if len(sys.argv) > 4 else ''; L = [x for x in items(sys.argv[1]) if filtro in x[0]][int(sys.argv[2])::int(sys.argv[3])]; print(len(L), 'imágenes', flush=True)
    if not L: sys.exit()
    import pose
    p, E = carga([texto(x) for x in L])
    def pinta(x, k, sem, base=None, guia=.85):
        sk = Image.fromarray(pose.dibuja(pose.op(k), 1024, 1024 / 480, um=.02)); c = dict(**E[texto(x)], num_inference_steps=4, guidance_scale=0., controlnet_conditioning_scale=guia, generator=torch.Generator().manual_seed(sem))
        r = np.array((p.otro(image=base, control_image=sk, strength=.75, **c) if base else p(image=sk, width=1024, height=1024, **c)).images[0]); return r, *mide(r, k)
    for x in L:
        if not tiempo(): print('sin tiempo'); break
        nom, tipo, sec, q, n, d = x; t = time.time(); s = f'sal/{nom}'; mejor = (1e9,)
        if tipo == 'fondo':
            p.fondo(**E[texto(x)], num_inference_steps=4, guidance_scale=0., width=1024, height=1024, generator=torch.Generator().manual_seed(sum(map(ord, q + n)) * 7 + ord(d))).images[0].save(s + '.webp', quality=92); print(nom, round(time.time() - t), 's', flush=True); continue
        if tipo == 'fig': k = adulto(K[n], q); sems, tope, kw = (5, 11, 23, 42), 10, {}
        elif tipo == 'tum': k = cenital(q, n); sems, tope, kw = (5, 11, 23), 9, dict(guia=.8)
        else: k = medio(adulto(K['sentado'], q), adulto(K[n], q), d / 100); sems, tope, kw = (5,), 99, dict(base=ya(f'{sec}_{q}_' + (n if d > 50 else 'sentado')), guia=.9)
        for sem in sems:
            r, e, kk = pinta(x, k, sem, **kw)
            if e < mejor[0]: mejor = (e, sem, r, kk)
            if e < tope: break
        e, sem, r, kk = mejor
        Image.fromarray(r).save(s + '.webp', quality=94)                              # el recorte fino va después (recorte.py): los dos a la vez no caben en memoria
        json.dump(dict(err=round(e, 1), sem=sem, k=[[round(float(v), 1) for v in j] for j in kk], p=[[round(float(v), 1) for v in j] for j in k]), open(s + '.json', 'w'), separators=(',', ':')); print(nom, round(e, 1), sem, round(time.time() - t), 's', flush=True)
