# Uso: python hace.py <trozo> <trozos> [filtro]. Deja los clips en sal/<conjunto>/<profesor>/<clip>.mp4
import sys,os,json,time
os.environ.setdefault('LADO','640');os.environ.setdefault('CRF','28')
from multiprocessing import Pool
import cv2,pinta,reparto
E=json.load(open(reparto.A+'/escenas.json'))['escenas'];_f={}
def fon(e):
    if e not in _f:_f[e]=pinta.fondo(f'{reparto.A}/escenas/{e}.jpg',E[e][0],E[e][1] if len(E[e])>1 else None,claro=.40 if e.startswith('gim') else .30)
    return _f[e]
def h(j):
    st,ent,sal,e=j;sal='sal/'+sal
    if os.path.exists(sal):return
    os.makedirs(os.path.dirname(sal),exist_ok=True);cv2.setNumThreads(1);pinta.clip(ent,sal+'.t.mp4',st,fon(e));os.replace(sal+'.t.mp4',sal)
if __name__=='__main__':
    k,n=int(sys.argv[1]),int(sys.argv[2]);J=reparto.trabajo()
    if len(sys.argv)>3 and sys.argv[3]:J=[j for j in J if sys.argv[3] in j[2]]
    J=J[k::n];t=time.time();print(len(J),flush=True)
    with Pool(os.cpu_count()) as p:
        for i,_ in enumerate(p.imap_unordered(h,J)):
            if i%50==0:print(i,round(time.time()-t),flush=True)
