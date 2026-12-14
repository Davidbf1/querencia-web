# Rehace todo con zapatillas de color por profesor/a, manos y pies más visibles, codos hacia fuera y apoyos en el suelo.
import os, sys, time, shutil
from multiprocessing import Pool
sys.path.insert(0, '/home/user/dibujo')
import medita as M, tema as T, gym2, gym3 as G, lote9 as L9
import g3_pecho, g3_espalda, g3_abdominales, g3_hombros, g3_brazos, g3_pierna, g3_arreglos, g3_codos
V = '/home/user/querencia-web/videos'
def dirs(p): return [V, V + '/c'] if p == '' else [f'{V}/{p}']
def job(a):
    kind, n, p = a; ds = dirs(p); cfg = M.PERS[p]
    dst = f'{ds[0]}/gym-{n}.mp4' if kind in ('g3', 'gym') else f'{ds[0]}/quieta-{n}.mp4' if kind == 'quieta' else f'{ds[0]}/paso-{n[0]}__{n[1]}.mp4'
    if os.path.exists(dst + '.r12'): return 0
    T.aplicar('gym' if kind in ('g3', 'gym') else 'calma'); T.persona(p, 'cerrados' if kind == 'quieta' else 'abiertos')
    if kind == 'g3': G.clip(G.CLIPS[n], cfg, p, dst)
    elif kind == 'gym': gym2.clip_gym(n, cfg, p, dst)
    elif kind == 'quieta': M.clip_quieta(n, cfg, p, dst)
    else: M.clip_paso(n[0], n[1], cfg, p, dst)
    for d in ds[1:]: shutil.copy(dst, d + '/' + os.path.basename(dst))
    open(dst + '.r12', 'w').close(); return 1
if __name__ == '__main__':
    pub = {f[4:-4] for f in os.listdir(V) if f.startswith('gym-') and f.endswith('.mp4')}
    jobs = [('g3', n, p) for p in M.PERS for n in G.CLIPS if n in pub]
    jobs += [('gym', n, p) for p in M.PERS for n in sorted(gym2.PAT) if n in pub and n not in G.CLIPS]
    jobs += [('quieta', n, p) for p in M.PERS for n in L9.Q] + [('paso', pr, p) for p in M.PERS for pr in sorted(L9.PARES)]
    print(len(jobs), flush=True); t = time.time()
    with Pool(4, maxtasksperchild=6) as pool:
        for i, r in enumerate(pool.imap_unordered(job, jobs, chunksize=1)):
            if i % 200 == 0: print(i, round(time.time() - t), flush=True)
    print('hecho', round(time.time() - t), flush=True)
