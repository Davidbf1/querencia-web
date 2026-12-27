# Láminas de los vídeos en estilo de película de animación 3D: una imagen pensada para cada escena (ideas/*.txt).
# SDXL-Lightning (4 pasos) en CPU. Uso: python pinta.py <trozo> <trozos> [filtro]  → sal/<vídeo>-<nn>-<huella>.webp
import glob, hashlib, os, sys, time
D = os.path.dirname(os.path.abspath(__file__)); 
TAM = {'mini': (1024, 1024), 'portada': (1536, 640), 'cerebroimg': (1344, 768), 'plato': (896, 672)}      # lo demás, en vertical
tam = lambda v: TAM.get(v.split('-')[0], (768, 1344))
ORDEN = [('sonido', 'fondo'), ('mini', 'portada', 'cerebroimg'), ('zona', 'larga-cerebro', 'neuro')]          # lo que antes se puede publicar, primero; los platos, al final
ESTILO = '3d animated feature film still, {}, cinematic soft lighting, rich harmonious colors, highly detailed render'
def ideas(d=f'{D}/ideas'):
    """[(vídeo, escena, idea, nombre)]. La huella cambia con la idea: así el móvil no enseña una imagen vieja guardada."""
    out = []
    for f in sorted(glob.glob(f'{d}/*.txt')):
        v = None
        for l in open(f):
            l = l.strip()
            if l.startswith('## '): v, n = l[3:], 0
            elif l and l[0] != '#': out.append((v, n, l, l if l[0] == '@' else f'{v}-{n:02d}-{hashlib.sha1(l.encode()).hexdigest()[:4]}')); n += 1
    return out
if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2]); fil = sys.argv[3] if len(sys.argv) > 3 else ''; T0 = time.time(); os.makedirs('sal', exist_ok=True)
    hechas = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set()
    L = sorted((x for x in ideas() if x[2][0] != '@' and any(f in x[3] for f in fil.split(','))), key=lambda x: 9 if x[0].startswith('plato-') else next((i for i, z in enumerate(ORDEN) if x[0].startswith(z)), 5))
    L = [x for x in L if x[3] not in hechas]                                       # todas las máquinas parten de la misma lista de hechas: así nunca pintan lo mismo
    if k < 0: print(len(L)); sys.exit()                                             # «pinta.py -1 1»: solo cuenta lo que falta
    L = L[k::n]
    print(len(L), 'láminas', flush=True)
    if not L: sys.exit()
    import torch
    from diffusers import AutoencoderKL, EulerDiscreteScheduler, StableDiffusionXLPipeline, UNet2DConditionModel
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); B = 'stabilityai/stable-diffusion-xl-base-1.0'
    fl = open('/proc/cpuinfo').read(); T = torch.bfloat16 if 'amx_bf16' in fl or 'avx512_bf16' in fl else torch.float32; print(T, flush=True)
    # Primero los textos y se sueltan: así cabe todo en 16 GB. La librería exige UNet y VAE al arrancar: va la UNet vacía («meta») y el VAE, que pesa poco.
    with torch.device('meta'): u = UNet2DConditionModel.from_config(UNet2DConditionModel.load_config(B, subfolder='unet'))
    vae = AutoencoderKL.from_pretrained('madebyollin/sdxl-vae-fp16-fix', torch_dtype=T); s = EulerDiscreteScheduler.from_pretrained(B, subfolder='scheduler', timestep_spacing='trailing')
    p = StableDiffusionXLPipeline.from_pretrained(B, unet=u, vae=vae, scheduler=s, torch_dtype=torch.float32, variant='fp16'); vae.to(T); E = []
    with torch.no_grad():
        for x in L: a, _, b, _ = p.encode_prompt(ESTILO.format(x[2]), do_classifier_free_guidance=False, device='cpu'); E.append((a.to(T), b.to(T)))
    del p; import gc; gc.collect()
    u.load_state_dict({q: v.to(T) for q, v in load_file(hf_hub_download('ByteDance/SDXL-Lightning', 'sdxl_lightning_4step_unet.safetensors')).items()}, assign=True); u.eval()
    p = StableDiffusionXLPipeline(vae=vae, unet=u, scheduler=s, text_encoder=None, text_encoder_2=None, tokenizer=None, tokenizer_2=None); p.vae.enable_tiling(); p.set_progress_bar_config(disable=True); p.unet.to(memory_format=torch.channels_last)
    for x, (a, b) in zip(L, E):
        if time.time() - T0 > float(os.environ.get('MINUTOS', 300)) * 60: print('sin tiempo'); break
        t = time.time(); sem = int(hashlib.sha1(x[3].encode()).hexdigest()[:8], 16) % 10 ** 6                      # cada escena, su semilla: nadie se repite
        p(prompt_embeds=a, pooled_prompt_embeds=b, num_inference_steps=4, guidance_scale=0, width=tam(x[0])[0], height=tam(x[0])[1], generator=torch.Generator().manual_seed(sem)).images[0].save(f'sal/{x[3]}.webp', quality=84, method=6)
        print(x[3], round(time.time() - t), 's', flush=True)
