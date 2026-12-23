# Pinta los 241 ejercicios del gimnasio en cine de animación: un profesor, su sitio y cinco momentos del movimiento.
# 1) el profesor de pie en su gimnasio; 2) ese mismo gimnasio vacío; 3) dentro se colocan los aparatos hechos en 3D (material.py);
# 4) la persona se pinta solo dentro de su silueta: el fondo y los aparatos son idénticos en todo el vídeo y nunca aparece un segundo cuerpo.
# Las pesas, los cables y lo que se mueve se añaden al montar el vídeo, pegados a las manos (clips.py).
# Uso: python gimnasio.py <trozo> <trozos> [ejercicios,separados,por,comas]   → sal/gym-<ejercicio>_<momento>.webp y .json, y sal/gym-<ejercicio>_plano.webp
import json, os, sys, time, cv2, numpy as np, torch
from PIL import Image
import gym, material, pose, figuras as F
from material import HUESOS, silueta, hueco
def pide(q, l, que): return f'3d animated feature film still, {F.CARA[q]}, wearing {gym.ROPA[q]}, sneakers, {que}, {gym.LUGARES[q][l == "casa"]}, cinematic light, detailed render'
def vacio(q, l): return f'3d animated feature film still, empty {gym.LUGARES[q][l == "casa"]}, nobody, wide empty clear floor in the foreground, eye level view, cinematic light, detailed render'
def trozos(n):
    """Los ejercicios de un profesor en un sitio van juntos (comparten referencia), en tandas de diez."""
    return [(q, l, v[i:i + n]) for q, l, v in gym.grupos() for i in range(0, len(v), n)]
DE_PIE = np.array(gym.esqueleto('encogimientos-con-mancuernas', 0, True)); DE_PIE_M = np.array(gym.esqueleto('encogimientos-con-mancuernas', 0, False)); VACIO = json.load(open(f'{gym.D}/vacios.json')) if os.path.exists(f'{gym.D}/vacios.json') else {}
def quieto(k0, k): return [(a, b) for a, b in HUESOS if all(np.hypot(*(k0[j][:2] - k[j][:2])) < 5 for j in (a, b, {5: 5, 6: 6, 7: 5, 8: 6, 11: 11, 12: 12, 13: 11, 14: 12}[a]))]
if __name__ == '__main__':
    os.makedirs('sal', exist_ok=True); solo = set(sys.argv[3].split(',')) if len(sys.argv) > 3 and sys.argv[3] else None
    L = [(q, l, [e for e in v if not solo or e in solo]) for q, l, v in trozos(300 if solo else 10)]; L = [x for x in L if x[2]][int(sys.argv[1])::int(sys.argv[2])]; print(len(L), 'tandas,', sum(len(x[2]) for x in L), 'ejercicios', flush=True)
    if not L: sys.exit()
    h = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set(); REF = 'standing upright, arms at sides, looking at the viewer'
    p, E = F.carga([x for q, l, v in L for x in [vacio(q, l), *(pide(q, l, y) for y in ([] if os.environ.get('VACIOS') else [REF, *(gym.texto(e, t) for e in v for t in (0, 100))]))]]); M = F.Memoria(p.unet); DT = next(p.vae.parameters()).dtype
    def lat(im):
        with torch.no_grad(): return (p.vae.encode(torch.from_numpy(im.astype(np.float32) / 127.5 - 1).permute(2, 0, 1)[None].to(DT)).latent_dist.mode() * p.vae.config.scaling_factor).float()
    def pinta(e, k, sem, guia, modo, base=None, z=None):
        """Con base y silueta z, fuera de la silueta la imagen es la base, exacta."""
        M.pon(modo); g = torch.Generator().manual_seed(sem); ru = torch.randn((1, 4, 128, 128), generator=g); ex = {}; x = ru; sk = np.zeros((1024, 1024, 3), np.uint8) if k is None else pose.dibuja(pose.op(k), 1024, 1024 / 480, um=.02)
        if base is not None:
            z0 = lat(base); m = torch.from_numpy(z.astype(np.float32))[None, None]; p.scheduler.set_timesteps(4); x = ru + z0 / p.scheduler.init_noise_sigma
            def fija(pp, i, t, kw): l = kw['latents']; kw['latents'] = (l.float() * m + (z0 + float(pp.scheduler.sigmas[i + 1]) * ru) * (1 - m)).to(l.dtype); return kw
            ex = dict(callback_on_step_end=fija, callback_on_step_end_tensor_inputs=['latents'])
        r = np.array(p(**e, image=Image.fromarray(sk), latents=x.to(e['prompt_embeds'].dtype), width=1024, height=1024, num_inference_steps=4, guidance_scale=0., controlnet_conditioning_scale=guia, **ex).images[0])
        if base is not None: a = cv2.GaussianBlur(cv2.resize(cv2.erode(z, np.ones((3, 3), np.uint8)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_LINEAR), (0, 0), 7)[..., None]; r = np.clip(r * a + base * (1 - a), 0, 255).astype(np.uint8)
        return (r, *F.mide(r, k)) if k is not None else (r, 0, None)
    if os.environ.get('VACIOS'):                                                                  # solo los sitios vacíos, con varias semillas, para elegir
        for q, l in dict.fromkeys((q, l) for q, l, _ in L):
            for sem in map(int, os.environ['VACIOS'].split(',')): Image.fromarray(pinta(E[vacio(q, l)], None, sem, 0., 'nada')[0]).save(f'sal/vacio-{l}_{q}_{sem}.webp', quality=94); print('vacío', l, q, sem, flush=True)
        sys.exit()
    for q, l, v in L:
        M.m.clear(); M.zq = None; hombre = q in F.HOMBRES; pie = DE_PIE if hombre else DE_PIE_M; t0 = time.time(); plano = pinta(E[vacio(q, l)], None, VACIO.get(f'{l}_{q}', 5), 0., 'nada')[0]                    # el sitio vacío, elegido a ojo
        r, e, _ = pinta(E[pide(q, l, REF)], pie, 5, .9, 'guarda', np.clip(plano * material.sombra(pie, 'encogimientos-con-mancuernas'), 0, 255).astype(np.uint8), hueco(pie, 'encogimientos-con-mancuernas')); print('ref', q, l, round(e, 1), round(time.time() - t0), 's', flush=True); M.zm = F.zona(pie)
        if os.environ.get('REFS'): Image.fromarray(r).save(f'sal/ref-{l}_{q}.webp', quality=94); Image.fromarray(plano).save(f'sal/ref-{l}_{q}_vacio.webp', quality=94)
        for ej in v:
            if not F.tiempo(): print('sin tiempo'); break
            en = E[pide(q, l, gym.texto(ej, 0))]; mejor = (1e9,); lim = 9; t0 = time.time(); k0 = np.array(gym.esqueleto(ej, 0, hombre)); base = np.clip(material.escena(plano, ej, k0), 0, 255).astype(np.uint8); z0 = hueco(k0, ej); Image.fromarray(base).save(f'sal/gym-{ej}_plano.webp', quality=95); con = lambda k: np.clip(base * material.sombra(k, ej), 0, 255).astype(np.uint8); b0 = con(k0)      # cada momento, con la sombra de la persona en el suelo
            for s, g in ((5, .95), (11, 1.05), (23, .95), (42, 1.05)):                               # el primer momento manda: se queda la semilla que mejor clava la postura
                M.dos = {}; M.zq = F.zona(k0); r, e, kk = pinta(en, k0, s, g, 'mira+guarda', b0, z0)
                if e < mejor[0]: mejor = (e, s, r, kk, M.dos)
                if e < lim: break
            e, s, r0, kk, dos = mejor; M.dos, M.zd = dos, F.zona(k0); F.guarda(f'gym-{ej}_0', r0, e, k0, kk, s, t0)
            for t in (100, 50, 25, 75):
                if f'gym-{ej}_{t}' in h or str(t) not in os.environ.get('MOMENTOS', '100 50 25 75').split(): continue
                t0 = time.time(); mejor = (1e9,); k = np.array(gym.esqueleto(ej, t, hombre)); M.zq = F.zona(k); en = E[pide(q, l, gym.texto(ej, t))]; z = hueco(k, ej); b = con(k); Q = quieto(k0, k)
                if Q:                                                                                 # brazos o piernas que no se mueven: los mismos del primer momento
                    m = silueta(k0, -16, Q) * (1 - silueta(k, 0, [x for x in HUESOS if x not in Q] or None)); z = z * (1 - m); a = cv2.GaussianBlur(cv2.resize(silueta(k0, 0, Q).astype(np.float32), (1024, 1024)), (0, 0), 6)[..., None]; b = np.clip(r0 * a + b * (1 - a), 0, 255).astype(np.uint8)
                for s2, g in ((s, .95), (s, 1.1), (11, 1.)):
                    r, e, kk = pinta(en, k, s2, g, 'mira2', b, z)
                    if e < mejor[0]: mejor = (e, s2, r, kk)
                    if e < lim: break
                e, s2, r, kk = mejor; F.guarda(f'gym-{ej}_{t}', r, e, k, kk, s2, t0)
