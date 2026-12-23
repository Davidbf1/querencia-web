# Pinta los 241 ejercicios del gimnasio en cine de animación: un profesor, su sitio y cinco momentos del movimiento.
# Cada ejercicio «mira» dos imágenes: al profesor de pie en su gimnasio (cara, ropa y lugar) y su propio primer momento (el mismo material de principio a fin).
# Uso: python gimnasio.py <trozo> <trozos> [ejercicios,separados,por,comas]   → sal/gym-<ejercicio>_<momento>.webp y .json
import json, os, sys, time, numpy as np, torch
from PIL import Image
import gym, pose, figuras as F
def pide(q, l, que): return f'3d animated feature film still, {F.CARA[q]}, wearing {gym.ROPA[q]}, sneakers, {que}, {gym.LUGARES[q][l == "casa"]}, cinematic light, detailed render'
def trozos(n):
    """Los ejercicios de un profesor en un sitio van juntos (comparten referencia), en tandas de diez."""
    return [(q, l, v[i:i + 10]) for q, l, v in gym.grupos() for i in range(0, len(v), 10)]
DE_PIE = np.array([(240, 96, 1), (248, 89, 1), (232, 89, 1), (256, 94, 1), (224, 94, 1), (280, 142, 1), (200, 142, 1), (292, 200, 1), (188, 200, 1), (294, 256, 1), (186, 256, 1), (260, 262, 1), (220, 262, 1), (262, 340, 1), (218, 340, 1), (264, 412, 1), (216, 412, 1)], float)
if __name__ == '__main__':
    os.makedirs('sal', exist_ok=True); solo = set(sys.argv[3].split(',')) if len(sys.argv) > 3 and sys.argv[3] else None
    L = [(q, l, [e for e in v if not solo or e in solo]) for q, l, v in trozos(10)]; L = [x for x in L if x[2]][int(sys.argv[1])::int(sys.argv[2])]; print(len(L), 'tandas,', sum(len(x[2]) for x in L), 'ejercicios', flush=True)
    if not L: sys.exit()
    h = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set(); REF = 'standing upright, arms at sides, looking at the viewer'
    p, E = F.carga([pide(q, l, x) for q, l, v in L for x in [REF, *(gym.texto(e, t) for e in v for t in (0, 100))]]); M = F.Memoria(p.unet)
    def pinta(e, k, sem, guia, modo):
        M.pon(modo); r = np.array(p(**e, image=Image.fromarray(pose.dibuja(pose.op(k), 1024, 1024 / 480, um=.02)), width=1024, height=1024, num_inference_steps=4, guidance_scale=0., controlnet_conditioning_scale=guia, generator=torch.Generator().manual_seed(sem)).images[0]); return r, *F.mide(r, k)
    for q, l, v in L:
        M.m.clear(); M.zq = None; hombre = q in F.HOMBRES; t0 = time.time(); r, e, _ = pinta(E[pide(q, l, REF)], DE_PIE, 5, .85, 'guarda'); print('ref', q, l, round(e, 1), round(time.time() - t0), 's', flush=True)
        if os.environ.get('REFS'): Image.fromarray(r).save(f'sal/ref-{l}_{q}.webp', quality=94)
        for ej in v:
            if not F.tiempo(): print('sin tiempo'); break
            en = E[pide(q, l, gym.texto(ej, 0))]; mejor = (1e9,); lim = 9; t0 = time.time()
            for s, g in ((5, .9), (11, 1.), (23, .9), (42, 1.)):                                     # el primer momento manda: se queda la semilla que mejor clava la postura
                M.dos = {}; k = np.array(gym.esqueleto(ej, 0, hombre)); M.zm, M.zq = F.zona(DE_PIE), F.zona(k); r, e, kk = pinta(en, k, s, g, 'mira+guarda')
                if e < mejor[0]: mejor = (e, s, r, kk, M.dos)
                if e < lim: break
            e, s, r, kk, dos = mejor; M.dos, M.zd = dos, F.zona(k); F.guarda(f'gym-{ej}_0', r, e, k, kk, s, t0)
            for t in (100, 50, 25, 75):
                if f'gym-{ej}_{t}' in h: continue
                t0 = time.time(); mejor = (1e9,); k = np.array(gym.esqueleto(ej, t, hombre)); M.zq = F.zona(k); en = E[pide(q, l, gym.texto(ej, t))]
                for s2, g in ((s, .9), (s, 1.05), (11, 1.)):
                    r, e, kk = pinta(en, k, s2, g, 'mira2')
                    if e < mejor[0]: mejor = (e, s2, r, kk)
                    if e < lim: break
                e, s2, r, kk = mejor; F.guarda(f'gym-{ej}_{t}', r, e, k, kk, s2, t0)
