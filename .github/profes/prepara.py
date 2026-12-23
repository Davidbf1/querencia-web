# Saca del cuerpo humano abierto de MakeHuman (CC0) la mano derecha con su antebrazo y el pie derecho con su pierna, con huesos y pesos.
import json,numpy as np
D='/home/user/manos3d/mh/r/makehuman/data/'; V=[];F=[];g=''
for l in open(D+'3dobjs/base.obj'):
    if l[:2]=='v ': V.append([float(t) for t in l.split()[1:4]])
    elif l[:2]=='g ': g=l.split()[1]
    elif l[:2]=='f ' and g=='body': F.append([int(t.split('/')[0])-1 for t in l.split()[1:]])
V=np.array(V); S=json.load(open(D+'rigs/default.mhskel')); W=json.load(open(D+'rigs/default_weights.mhw'))['weights']; J={k:V[v].mean(0) for k,v in S['joints'].items()}
def saca(n,raiz,pre):
    B=[raiz]; 
    for b in S['bones']:                                                       # raíz y todo lo que cuelga de ella
        p=b
        while p and p!=raiz: p=S['bones'][p]['parent']
        if p and b not in B: B.append(b)
    s=set(B); w=np.zeros((len(V),len(B)),np.float32)
    for j,b in enumerate(B):
        for i,x in W.get(b,[]): w[i,j]=x
    ok=w.sum(1)>.5; f=[q for q in F if all(ok[i] for i in q)]; u=sorted({i for q in f for i in q}); m={a:i for i,a in enumerate(u)}
    f=np.array([[m[i] for i in (q if len(q)==4 else [*q,q[2]])] for q in f]); w=w[u]; w/=w.sum(1,keepdims=True)
    pad=[B.index(S['bones'][b]['parent']) if S['bones'][b]['parent'] in B else -1 for b in B]
    # orden: padres antes que hijos
    o=[];
    while len(o)<len(B): o+=[i for i in range(len(B)) if i not in o and (pad[i]<0 or pad[i] in o)]
    h=np.array([J[S['bones'][B[i]]['head']] for i in o]); t=np.array([J[S['bones'][B[i]]['tail']] for i in o]); inv={a:i for i,a in enumerate(o)}
    np.savez_compressed(n,v=V[u].astype(np.float32),f=f.astype(np.int32),w=w[:,o],h=h,t=t,p=np.array([inv[pad[i]] if pad[i]>=0 else -1 for i in o]),b=np.array([B[i] for i in o])); print(n,len(u),len(f),[B[i] for i in o],V[u].min(0),V[u].max(0))
saca('mano.npz','lowerarm01.R','mano'); saca('pie.npz','lowerleg01.R','pie')
