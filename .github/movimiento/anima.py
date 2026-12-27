"""Convierte una lámina en un plano de vídeo de verdad: se mueve lo que hay dentro, no la cámara (Wan2.2 TI2V 5B Turbo, cuatro pasos, Apache 2.0).
python anima.py <lista.json> <nombre[,nombre…]> <frases.pt> <salida>
Trabajo: {n, im: "rama/archivo.webp", orden (en inglés, qué se mueve), w, h, cuadros (4k+1, a 24 por segundo; o una lista, [121, 121]: cada trozo sigue desde el último fotograma del anterior), semilla, modo: "salto" (como se entrenó) o "unipc", vae: 1 para revelar también con el revelador grande, fin: lámina en la que debe acabar, lejos: de qué debe alejarse (manos que nadie ha pedido, objetos nuevos), fuerza: [2] cuánto en cada uno de los primeros pasos}.
La primera imagen del plano es la lámina tal cual. Sale <n>.mp4 (casi sin pérdida) y <n>.jpg (tira para revisar)."""
import io, json, os, subprocess, sys, time, urllib.request, numpy as np, torch
from accelerate import init_empty_weights
from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanTransformer3DModel
from PIL import Image
from remoto import Remoto
from taehv import TAEHV
def abre(u, **k):
    """Los servidores dan a veces un 503 pasajero: se espera y se vuelve a pedir."""
    for i in range(6):
        try: return urllib.request.urlopen(u, **k)
        except Exception as e:
            if i == 5 or getattr(e, 'code', 0) == 404: raise
            time.sleep(8 * 2 ** i)
AQUI = os.path.dirname(os.path.abspath(__file__)); D = 'yetter-ai/Wan2.2-TI2V-5B-Turbo-Diffusers'
lista, cuales, frases, sal = sys.argv[1], sys.argv[2].split(','), sys.argv[3], sys.argv[4]; os.makedirs(sal, exist_ok=True)
T = [t for t in json.load(open(lista)) if t['n'] in cuales and not os.path.exists(f"{sal}/{t['n']}.mp4")]
if not T: sys.exit()
torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); torch.set_grad_enabled(False); t0 = time.time()
di = lambda *q: print(round(time.time() - t0), 's', *q, f"{int(open('/proc/self/status').read().split('VmRSS:')[1].split('kB')[0]) / 1e6:.1f} GB", flush=True)
def carga(cls, sub, tipo):
    with init_empty_weights(include_buffers=False): m = cls.from_config(cls.load_config(D, subfolder=sub))
    try: ind = sorted(set(json.load(abre(f'https://huggingface.co/{D}/resolve/main/{sub}/diffusion_pytorch_model.safetensors.index.json', timeout=60))['weight_map'].values()))
    except Exception: ind = ['diffusion_pytorch_model.safetensors']
    p = {}
    for f in ind: R = Remoto(D, f'{sub}/{f}'); p |= {c: v.to(tipo) for c, v in R.varios(list(R.h)).items()}
    r = m.load_state_dict(p, strict=False, assign=True); assert not r.missing_keys, r.missing_keys[:3]; di(sub, 'listo'); return m.eval()
def foto(t):
    """La lámina, recortada a la proporción del plano y a su tamaño."""
    f = os.path.join(AQUI, 'fotos', t['im']); b = open(f, 'rb').read() if os.path.exists(f) else abre(f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY', 'Davidbf1/querencia-web')}/{t['im']}", timeout=60).read()
    i = Image.open(io.BytesIO(b)).convert('RGB'); w, h = t['w'], t['h']; r = max(w / i.width, h / i.height); i = i.resize((max(w, round(i.width * r)), max(h, round(i.height * r))), 1); x, y = (i.width - w) // 2, (i.height - h) // 2; return i.crop((x, y, x + w, y + h))
vae = carga(AutoencoderKLWan, 'vae', torch.float32); m, d = (torch.tensor(q).view(1, -1, 1, 1, 1) for q in (vae.config.latents_mean, vae.config.latents_std))
def lee(i): return (vae.encode(torch.from_numpy(np.asarray(i).copy()).permute(2, 0, 1)[None, :, None].float() / 127.5 - 1).latent_dist.mode() - m) / d
for t in T: t['z'] = lee(foto(t)); t['zf'] = lee(foto({**t, 'im': t['fin']})) if t.get('fin') else None   # fin: lámina en la que debe acabar
di('láminas leídas', tuple(T[0]['z'].shape)); grande = any(t.get('vae') for t in T); vae.decoder = vae.decoder if grande else None
red = carga(WanTransformer3DModel, 'transformer', torch.bfloat16); F = torch.load(frases); chico = TAEHV(f'{AQUI}/taew2_2.pth').eval()
def tono(o, ref):
    """El modelo oscurece poco a poco el plano y le cambia el color: cada fotograma vuelve al tono de la lámina, con un tope para no borrar los cambios de luz de verdad."""
    q = o[:, ::6, ::6].reshape(len(o), -1, 3).astype(np.float32); r = ref[::6, ::6].reshape(-1, 3).astype(np.float32); M, S = q.mean(1), q.std(1) + 1e-3
    K = np.hanning(11)[1:-1]; K /= K.sum(); liso = lambda x: np.stack([np.convolve(np.pad(x[:, c], 4, 'edge'), K, 'valid') for c in range(3)], 1)
    e = np.clip(liso((r.std(0) + 1e-3) / S), .85, 1.18); d = np.clip(liso(r.mean(0) - M), -14, 14)
    return np.stack([np.clip((f - m) * k + m + x, 0, 255).round().astype(np.uint8) for f, m, k, x in zip(o.astype(np.float32), M, e, d)])
def graba(o, f):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f"{o.shape[2]}x{o.shape[1]}", '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'slow', '-pix_fmt', 'yuv420p', f'{f}.tmp.mp4'], input=o.tobytes(), check=True)
    q = np.linspace(0, len(o) - 1, 8).round().astype(int); h = 640; w = round(h * o.shape[2] / o.shape[1]); H = Image.new('RGB', (w * (8 if w < h else 4), h * (1 if w < h else 2)))
    for i, j in enumerate(q): H.paste(Image.fromarray(o[j]).resize((w, h), 1), ((i * w) if w < h else i % 4 * w, 0 if w < h else i // 4 * h))
    H.save(f'{f}.jpg', quality=88); os.replace(f'{f}.tmp.mp4', f'{f}.mp4')
def plano(t, z, cuadros, g, zf=None):
    k = (cuadros - 1) // 4 + 1; forma = (1, z.shape[1], k, *z.shape[3:]); ruido = lambda: torch.randn(forma, generator=g)
    M = torch.ones(1, 1, k, *z.shape[3:]); M[:, :, 0] = 0; x = ruido(); z = z.expand(-1, -1, k, -1, -1).clone()
    if zf is not None: M[:, :, -1] = 0; z[:, :, -1:] = zf
    rel = lambda f: torch.nn.functional.pad(f, (0, 0, 0, 512 - len(f)))[None]; e = rel(F[t['n']]); no = rel(F[t['lejos']]) if t.get('lejos') else None; Z = t.get('fuerza', [2]) if no is not None else []
    def paso(x, tt, i=9):
        v = una(x, tt, e); return v + Z[i] * (v - una(x, tt, no)) if i < len(Z) else v
    def una(x, tt, e): return red(((1 - M) * z + M * x).to(torch.bfloat16), timestep=(M[0, 0][:, ::2, ::2] * tt).flatten()[None], encoder_hidden_states=e, return_dict=False)[0].float()
    if t.get('modo') == 'unipc':
        s = UniPCMultistepScheduler.from_config(UniPCMultistepScheduler.load_config(D, subfolder='scheduler'), flow_shift=5.); s.set_timesteps(4)
        for i, tt in enumerate(s.timesteps): x = s.step(paso(x, float(tt)), tt, x, return_dict=False)[0]; di(t['n'], 'paso', i + 1)
    else:                                                    # se limpia del todo y se vuelve a ensuciar un poco menos, como en su entrenamiento
        S = [5 * a / (1 + 4 * a) for a in (1., .75, .5, .25)]
        for i, a in enumerate(S): v = paso(x, a * 1000, i); limpio = x - a * v; x = limpio if i == 3 else (1 - S[i + 1]) * limpio + S[i + 1] * ruido(); di(t['n'], 'paso', i + 1)
    return (1 - M) * z + M * x
for t in T:
    g = torch.Generator().manual_seed(t.get('semilla', 1)); z, O = t['z'], []; ref = np.asarray(foto(t))
    for c in t['cuadros'] if isinstance(t['cuadros'], list) else [t['cuadros']]:
        x = plano(t, z, c, g, t['zf']); o = (chico.decode_video(x.transpose(1, 2), parallel=False, show_progress_bar=False)[0].permute(0, 2, 3, 1) * 255).round().byte().numpy(); o = tono(o, ref); O.append(o[1:] if O else o); di(t['n'], 'trozo', o.shape)
        if t.get('vae'): o = ((vae.decode(x * d + m).sample[0].permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().numpy(); graba(o, f"{sal}/{t['n']}-grande"); di(t['n'], 'revelado grande', o.shape)
        z = lee(O[-1][-1])
    o = np.concatenate(O); graba(o, f"{sal}/{t['n']}"); di(t['n'], 'hecho', o.shape)
