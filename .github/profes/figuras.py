# Pinta a los profesores de las clases en cine de animación 3D: cada postura sigue un esqueleto exacto y se comprueba al terminar.
# Todas las posturas de una clase «miran» la misma imagen de referencia: misma cara, misma ropa y mismo sitio, sin recortar ni pegar nada.
# Uso: python figuras.py meditacion,mindfulness,yoga <trozo> <trozos> [filtro] [solo-referencias]   → sal/<sitio>_<profesor>_<postura>.webp y .json (articulaciones)
import ctypes, gc, json, os, sys, time, cv2, numpy as np, torch, torch.nn.functional as F
from PIL import Image
import brazos
from lista import LUGARES, POSE, grupos
D = os.path.dirname(os.path.abspath(__file__)); T0 = time.time(); B = 'stabilityai/stable-diffusion-xl-base-1.0'; BF = torch.bfloat16
torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); _c = open('/proc/cpuinfo').read(); RAPIDO = ('amx_bf16' in _c or 'avx512_bf16' in _c) and not os.environ.get('LENTO')
HOMBRES = ('kofi', 'hugo', 'wei')
CARA = dict(lia='beautiful 30yo woman, brown hair in a bun', awa='beautiful 30yo black woman, curly afro', kofi='handsome 35yo black man, buzz cut, trimmed beard, broad shoulders',
  hugo='handsome 35yo blond man, short hair, stubble, broad shoulders', wei='handsome 35yo asian man, short black hair, broad shoulders', freya='beautiful 30yo redhead woman, ponytail')
# Ropa propia de cada uno y distinta en cada sección; dentro de una clase no cambia.
ROPA = dict(
  meditacion=dict(lia='sage green crew neck sweater and pants', awa='marigold yellow crew neck sweater and pants', kofi='indigo blue crew neck sweater and pants', hugo='terracotta crew neck sweater and pants', wei='burgundy crew neck sweater and pants', freya='teal crew neck sweater and pants'),
  mindfulness=dict(lia='dusty rose crew neck sweater and pants', awa='emerald green crew neck sweater and pants', kofi='mustard yellow crew neck sweater and pants', hugo='sky blue crew neck sweater and pants', wei='forest green crew neck sweater and pants', freya='lavender crew neck sweater and pants'),
  yoga=dict(lia='coral crew neck t-shirt and leggings', awa='turquoise crew neck t-shirt and leggings', kofi='olive green crew neck t-shirt and joggers', hugo='navy blue crew neck t-shirt and joggers', wei='white crew neck t-shirt and joggers', freya='plum crew neck t-shirt and leggings'))
K = {k[7:]: np.array(v, float) for k, v in json.load(open(f'{D}/esq.json')).items()}
SEMILLA = json.load(open(f'{D}/semillas.json')) if os.path.exists(f'{D}/semillas.json') else {}      # la elegida a ojo para cada sitio
def esq(n):
    """Esqueleto de una postura; con «~», el mismo hacia el otro lado."""
    if n in K or n[-1] != '~': return K[n]
    k = K[n[:-1]].copy(); k[:, 0] = 480 - k[:, 0]; return k[[0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]]
VISTE = json.load(open(f'{D}/vestidos.json')) if os.path.exists(f'{D}/vestidos.json') else {}         # la ropa que salió en la imagen elegida, dicha con palabras: así se repite también de pie y tumbado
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
CENITAL = {'tumbado': (((66, 200), (84, 258)), 'arms on the floor beside the body, palms up'), 'tumbado-vientre': (((68, 200), (14, 238)), 'both hands on belly'),
  'torsion-tumbado': (((67, 146), (126, 150)), 'supine spinal twist, both knees bent and dropped to one side, arms stretched out in a T')}
def cenital(q, n):
    """Tumbado visto desde arriba: en el lienzo es una figura «de pie», que el pintor sabe hacer sin deformar."""
    if n[-1] == '~': k = cenital(q, n[:-1]); k[:, 0] = 480 - k[:, 0]; return k[[0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]]
    h = q in HOMBRES; e, c = (44, 19) if h else (36, 21); (cx, cy), (mx, my) = CENITAL[n][0]; k = np.array([(x, y, 1.) for x, y in [(240, 96), (248, 89), (232, 89), (256, 94), (224, 94), (240 + e, 142), (240 - e, 142), (240 + cx, cy), (240 - cx, cy), (240 + mx, my), (240 - mx, my), (240 + c, 262), (240 - c, 262), (262, 345), (218, 345), (272, 418), (208, 418)]])
    if n == 'torsion-tumbado': k[:, :2][[7, 8, 9, 10]] = [(240 + e + cx, cy), (240 - e - cx, cy), (240 + e + mx, my), (240 - e - mx, my)]; k[11:, :2] = [(250, 256), (232, 266), (338, 290), (326, 304), (312, 380), (298, 392)]; k[:5, 0] -= (9, 5, 7, 0, 3)     # mira al lado contrario
    return k
def medio(a, b, t):
    """Postura a medio camino: hombros y caderas en línea recta; brazos y piernas giran, así no encogen."""
    k = a * (1 - t) + b * t; k[:, 2] = np.minimum(a[:, 2], b[:, 2])
    for c in ((5, 7, 9), (6, 8, 10), (11, 13, 15), (12, 14, 16)):
        for p, h in zip(c, c[1:]):
            u, v = a[h, :2] - a[p, :2], b[h, :2] - b[p, :2]; l = np.hypot(*u) * (1 - t) + np.hypot(*v) * t; x, y = np.arctan2(u[1], u[0]), np.arctan2(v[1], v[0]); d = (y - x + np.pi) % (2 * np.pi) - np.pi
            k[h, :2] = k[p, :2] + l * np.array([np.cos(x + d * t), np.sin(x + d * t)])
    return k
def mide(im, k, frente=False):
    """Error medio (en píxeles de 480) entre la postura pintada y la pedida. frente: si sale de espaldas (derecha e izquierda cambiadas), no vale."""
    import pose
    z = cv2.resize(im, (480, 480), interpolation=cv2.INTER_AREA); ok = k[:, 2] > 0; x0, y0 = k[ok, :2].min(0) - 25; x1, y1 = k[ok, :2].max(0) + 25; c = ((x0 + x1) / 2, (y0 + y1) / 2); mejor = (1e9, None)
    for a in (0, 90, -90, 180):
        M = cv2.getRotationMatrix2D(c, a, 1); M[:, 2] += 240 - np.array(c); g = cv2.warpAffine(z, M, (480, 480), borderMode=cv2.BORDER_REPLICATE); w, h = (x1 - x0, y1 - y0) if a in (0, 180) else (y1 - y0, x1 - x0)
        r = pose.pose(g, (240 - w / 2, 240 - h / 2, 240 + w / 2, 240 + h / 2)); I = cv2.invertAffineTransform(M); r[:, :2] = r[:, :2] @ I[:, :2].T + I[:, 2]; J = np.arange(5, 17)
        for jj in (J, np.array([6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15])):
            e = np.minimum(np.linalg.norm(r[jj, :2] - k[J, :2], axis=1), 60).mean() + (40 if frente and jj[0] == 6 else 0)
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
    """Cada postura «mira» la imagen de referencia del profesor (la primera, sentado): misma cara, mismo pelo y misma ropa en toda la clase.
    Con zonas (gimnasio), la persona solo mira a la persona y el fondo solo al fondo: así la referencia no tira de los brazos ni aparece dos veces."""
    def __init__(self, unet, fuerza=1.):
        self.modo, self.m, self.dos, self.paso, self.fuerza, self.zq, self.zm, self.zd, self.v, self.solo = None, {}, {}, 0, fuerza, None, None, None, {}, False; self.desde = 1    # desde: a partir de qué paso mira (los primeros deciden la postura); solo: la persona mira a la persona y el fondo, a nadie
        for n, a in unet.named_modules():
            if n.endswith('attn1'): a.set_processor(Atento(self, n))
        unet.register_forward_pre_hook(lambda *_: setattr(self, 'paso', self.paso + 1))
    def pon(self, modo): self.modo, self.paso, self.v = modo, 0, {}
    def velo(self, n, dos, dt):
        """Qué puede mirar cada trocito: en su propia imagen, todo; en las referencias, solo lo de su misma clase (persona o fondo)."""
        if (n, dos) not in self.v:
            l = int(round(n ** .5)); f = lambda z: torch.from_numpy(cv2.resize(z.astype(np.float32), (l, l), interpolation=cv2.INTER_AREA).ravel() > .5); q = f(self.zq); K = [f(self.zm)] + ([f(self.zd)] if dos else [])
            v = torch.zeros(n, n * (1 + len(K)), dtype=dt)
            for i, r in enumerate(K): v[:, n * (i + 1):n * (i + 2)].masked_fill_((q[:, None] != r[None]) | (~q[:, None] if self.solo else False), -1e4)
            self.v[n, dos] = v[None, None]
        return self.v[n, dos]
def zona(k, lado=128):
    """Por dónde anda la persona (esqueleto ensanchado, en un lienzo pequeño)."""
    z = np.zeros((lado, lado), np.uint8); e = lado / 480; P = [tuple(int(v * e) for v in q[:2]) for q in k]; ok = [q[2] > 0 for q in k]; g = int(46 * e)
    for a, b in ((5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16), (5, 6), (11, 12)):
        if ok[a] and ok[b]: cv2.line(z, P[a], P[b], 1, g)
    cv2.fillConvexPoly(z, cv2.convexHull(np.array([P[i] for i in (5, 6, 12, 11)])), 1); cv2.line(z, P[5], P[11], 1, g + 6); cv2.line(z, P[6], P[12], 1, g + 6)
    c = [P[i] for i in range(5) if ok[i]]; cv2.circle(z, tuple(np.mean(c, 0).astype(int)), int(44 * e), 1, -1); return z
class Atento:
    def __init__(self, mem, n): self.mem, self.n = mem, n
    def __call__(self, attn, h, encoder_hidden_states=None, attention_mask=None, temb=None, *a, **k):
        m = self.mem; c = h; dos = m.modo == 'mira2'
        if m.modo == 'guarda': m.m[m.paso, self.n] = h.clone()
        if m.modo == 'mira+guarda': m.dos[m.paso, self.n] = h.clone()
        if m.modo.startswith('mira') and m.paso >= m.desde and (m.paso, self.n) in m.m: c = torch.cat([h, m.m[m.paso, self.n], *([m.dos[m.paso, self.n]] if dos else [])], 1)
        q, ke, v = attn.to_q(h), attn.to_k(c), attn.to_v(c); b, n = h.shape[0], attn.heads; f = lambda t: t.view(b, -1, n, t.shape[-1] // n).transpose(1, 2); ms = None
        if c is not h and m.zq is not None: ms = m.velo(h.shape[1], dos, q.dtype)
        elif c is not h and m.fuerza != 1: ms = torch.zeros(1, 1, 1, c.shape[1], dtype=q.dtype); ms[..., h.shape[1]:] = float(np.log(m.fuerza))
        r = F.scaled_dot_product_attention(f(q), f(ke), f(v), attn_mask=ms).transpose(1, 2).reshape(b, -1, q.shape[-1]); return attn.to_out[0](r)
def carga(textos):
    from diffusers import AutoencoderKL, ControlNetModel, EulerDiscreteScheduler, StableDiffusionXLControlNetPipeline, StableDiffusionXLPipeline, UNet2DConditionModel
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
    if RAPIDO: vae.to(BF)
    else: ligera(u); ligera(vae); ligera(cn)
    gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0); vae.enable_tiling(); vae.tile_sample_min_size, vae.tile_latent_min_size = 768, 96; p.set_progress_bar_config(disable=True); print('listo', RAPIDO, open('/proc/self/status').read().split('VmRSS:')[1].split('kB')[0].strip(), 'kB', round(time.time() - T0), 's', flush=True); return p, E
ABRE = {25: 'both arms opening low to the sides', 50: 'both arms stretched out horizontally to the sides', 75: 'both arms raised in a wide V'}
def pide(q, n, sec, sitio, r=''): return f'3d animated feature film still, {CARA[q]}, wearing {r or ROPA[sec][q]}, barefoot, {POSE.get(n.rstrip("~"), n)}, yoga mat, {sitio}, cinematic light, detailed render'
def pide_tumbado(q, n, sec, suelo, r=''): return f'3d animated feature film still, overhead view of a sleeping {CARA[q]}, closed eyelids, asleep, wearing {r or ROPA[sec][q]}, barefoot, lying on a yoga mat, {CENITAL[n.rstrip("~")][1]}, {suelo}'
def ropa(im, k):
    """Color de la camiseta y del pantalón (Lab): el pecho entero y los muslos."""
    L = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2LAB); e = 1024 / 480; k = np.asarray(k, float)[:, :2] * e; out = []
    for z in ([k[5] * .8 + k[6] * .2, k[6] * .8 + k[5] * .2, k[12] * .75 + k[6] * .25, k[11] * .75 + k[5] * .25], None):
        m = np.zeros(L.shape[:2], np.uint8)
        if z is not None: cv2.fillConvexPoly(m, np.int32(z), 1)
        else: [cv2.line(m, tuple(np.int32(k[a] * .75 + k[b] * .25)), tuple(np.int32(k[a] * .35 + k[b] * .65)), 1, 22) for a, b in ((11, 13), (12, 14))]
        out.append(np.median(L[m > 0], 0))
    return np.array(out)
def distinta(a, b): d = (a - b) * (.35, 1, 1); return float(np.linalg.norm(d, axis=1).max())                                                  # cuánto cambia la ropa entre dos imágenes (la luz cuenta poco)
def barriga(im, k):
    """Cuánta piel asoma entre la camiseta y el pantalón (0-1): si el jersey ha salido corto, esa imagen no vale."""
    l = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_RGB2LAB); k = np.asarray(k, float)[:, :2] * 1024 / 480; S, H = k[5:7].mean(0), k[11:13].mean(0); e = H - S; L = np.hypot(*e); e = e / L; C = l[..., 1:] / (l[..., :1] + 10); y, x = np.mgrid[:1024, :1024].astype(np.float32); t = ((x - S[0]) * e[0] + (y - S[1]) * e[1]) / L; q = np.abs((x - S[0]) * e[1] - (y - S[1]) * e[0]) / L
    m = lambda w: np.r_[np.median(l[w][:, 0]), np.median(C[w], 0)]; to = m((t > .2) & (t < .5) & (q < .2)); th = m(cv2.line(cv2.line(np.zeros((1024, 1024), np.uint8), tuple(np.int32(k[11] * .7 + k[13] * .3)), tuple(np.int32(k[11] * .3 + k[13] * .7)), 1, 24), tuple(np.int32(k[12] * .7 + k[14] * .3)), tuple(np.int32(k[12] * .3 + k[14] * .7)), 1, 24) > 0); ca = m(np.hypot(x - k[0][0], y - k[0][1]) < .09 * L)
    d = lambda c: np.linalg.norm(C - c[1:], axis=2) + .004 * np.abs(l[..., 0] - c[0]); z = (t > .6) & (t < 1.08) & (q < .17) & (np.hypot(x - k[9][0], y - k[9][1]) > .42 * L) & (np.hypot(x - k[10][0], y - k[10][1]) > .42 * L)
    return float(((d(ca) + .02 < np.minimum(d(to), d(th))) & z).sum() / max(z.sum(), 1))
def tiempo(): return time.time() - T0 < float(os.environ.get('MINUTOS', 300)) * 60
def texto(sec, q, l, x):
    _, tipo, n, m, t = x; r = '' if tipo == 'ref' else VISTE.get(f'{l}_{q}', '')
    return pide_tumbado(q, n, sec, LUGARES[q][l][1], r) if tipo == 'tum' else pide(q, f'{"sitting cross-legged" if n == "sentado" else "standing upright"}, eyes closed, {ABRE[t]}' if tipo == 'paso' and m.endswith('arriba') else m if t > 50 else n, sec, LUGARES[q][l][0], r)
def guarda(nom, r, e, k, kk, sem, t):
    Image.fromarray(r).save(f'sal/{nom}.webp', quality=94)
    json.dump(dict(err=round(e, 1), sem=sem, k=[[round(float(v), 1) for v in j] for j in kk], p=[[round(float(v), 1) for v in j] for j in k]), open(f'sal/{nom}.json', 'w'), separators=(',', ':')); print(nom, round(e, 1), sem, round(time.time() - t), 's', flush=True)
if __name__ == '__main__':
    os.makedirs('sal', exist_ok=True); filtro = sys.argv[4] if len(sys.argv) > 4 else ''; solo = len(sys.argv) > 5
    G = [g for g in grupos(sys.argv[1]) if filtro in f'{g[2]}_{g[1]}'][int(sys.argv[2])::int(sys.argv[3])]; print(len(G), 'grupos,', sum(len(g[3]) for g in G), 'imágenes', flush=True)
    if not G: sys.exit()
    import pose
    REF = lambda l, q: (f'{l}_{q}_sentado', 'ref', 'sentado', '', 0); TUM = lambda l, q: (f'{l}_{q}_tumbado', 'tum', 'tumbado', '', 0)
    p, E = carga([texto(s, q, l, x) for s, q, l, X in G for x in [REF(l, q), TUM(l, q), *([] if solo else X)]]); M = Memoria(p.unet)
    def pinta(e, k, sem, guia, modo, frente=False):
        M.pon(modo); sk = Image.fromarray(pose.dibuja(pose.op(k), 1024, 1024 / 480, um=.02))
        r = np.array(p(**e, image=sk, width=1024, height=1024, num_inference_steps=4, guidance_scale=0., controlnet_conditioning_scale=guia, generator=torch.Generator().manual_seed(sem)).images[0]); return r, *mide(r, k, frente)
    for sec, q, l, X in G:
        faltan = {x[0] for x in X}; sem = SEMILLA.get(f'{l}_{q}', 5); t = time.time(); r0 = REF(l, q); k0 = adulto(esq('sentado'), q)
        if solo:                                                                                                      # solo la primera imagen, con varias semillas para elegir a ojo
            for s in map(int, os.environ.get('SEMILLAS', str(sem)).split(',')): t = time.time(); r, e, kk = pinta(E[texto(sec, q, l, r0)], k0, s, .85, 'guarda'); guarda(f'{r0[0]}-{s}', r, e, k0, kk, s, t)
            continue
        if not X or not tiempo(): continue
        M.m.clear(); M.dos.clear(); M.zq = None; r, e, kk = pinta(E[texto(sec, q, l, r0)], k0, sem, .85, 'guarda'); viste = ropa(r, kk)                    # la elegida a ojo: todas las demás la miran
        if r0[0] in faltan: guarda(r0[0], r, e, k0, kk, sem, t)
        for x in sorted((x for x in X if x[1] != 'ref'), key=lambda x: x[1] == 'tum'):
            if not tiempo(): print('sin tiempo'); break
            t = time.time(); nom, tipo, n, m, tanto = x; mejor = (1e9,); alto = tipo == 'tum'; frente = alto or n.startswith('sentado') or n == 'montana'
            k = cenital(q, n) if alto else brazos.coloca(adulto(esq(n), q) if tipo == 'fig' else medio(adulto(esq(n), q), adulto(esq(m), q), tanto / 100), nom)
            M.solo = alto; M.desde = int(os.environ.get('DESDE', 3)) if alto else 1; M.v = {}; M.zq, M.zm = (zona(k), zona(k0)) if alto else (None, None)                           # desde arriba el sitio es otro: solo se copia a la persona
            for s2, guia in ((sem, .85), (11, .95), (23, 1.), (42, .9), (7, .95)):
                r, e, kk = pinta(E[texto(sec, q, l, x)], k, s2, guia, 'mira', frente); ve = alto or n in ('montana', 'brazos-arriba'); d = distinta(viste, ropa(r, kk)) if ve else 0.; ba = barriga(r, kk) if ve and not (q == 'wei' and sec == 'meditacion') else 0.; nota = e + max(0, d - 15) * .15 + max(0, ba - .05) * 40; print('  ', nom, s2, round(e, 1), 'ropa', round(d, 1), 'barriga', round(ba, 2), flush=True)
                if nota < mejor[0]: mejor = (nota, e, s2, r, kk)
                if e < 9 and d < 30 and ba < .1: break                                                               # el color exacto lo iguala después viste.py
            _, e, s2, r, kk = mejor; guarda(nom, r, e, k, kk, s2, t)
