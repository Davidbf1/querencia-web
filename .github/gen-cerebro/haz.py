# Genera cerebro3d/cerebro.bin.gz, cerebro.json y volumen.bin.gz. Datos: fsaverage5 (nilearn), atlas DKT y Talairach (atlasreader), MNI ICBM 2009c y BodyParts3D.
# Uso: carpeta de trabajo con dat/ (paquetes nilearn y atlasreader descomprimidos) y python haz.py → sal/
# Geometría del explorador: corteza real (fsaverage5: pial, blanca e inflada) con lóbulos, áreas de Brodmann y surcos, y las piezas de
# dentro (BodyParts3D) encajadas en el mismo espacio (MNI152). Salen cerebro2.bin + cerebro2.json, y volumen.bin (resonancia para los cortes).
import json,numpy as np,nibabel as nb,trimesh,csv
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,label,binary_dilation,zoom
from skimage.measure import marching_cubes
A='dat/atlasreader/data/';F='dat/nilearn/datasets/data/fsaverage5/';S=1/175
gii=lambda f:[d.data for d in nb.load(F+f+'.gii.gz').darrays]
M305=np.array([[.9975,-.0073,.0176,-.0429],[.0146,1.0009,-.0024,1.5496],[-.0130,-.0093,.9971,1.1840]])
mni=lambda v:v@M305[:,:3].T+M305[:,3]
C0=np.array([0,-18,8.])                                            # centro del cerebro en MNI
esc=lambda v:np.stack([-(v[:,0]-C0[0]),v[:,2]-C0[2],v[:,1]-C0[1]],1)*S   # a ejes del visor: +X izquierda, +Y arriba, +Z cara
def atlas(n):
    i=nb.load(A+f'atlases/atlas_{n}.nii.gz');L={int(r['index']):r['name'] for r in csv.DictReader(open(A+f'atlases/labels_{n}.csv'))};return np.asarray(i.dataobj).astype(int),i.affine,L
def puntos(vol,af,ids):q=np.argwhere(np.isin(vol,ids));return q@af[:3,:3].T+af[:3,3]
dk,adk,Ldk=atlas('desikan_killiany');ba,aba,Lba=atlas('talairach_ba')
LOB={'frontal':['caudalmiddlefrontal','lateralorbitofrontal','medialorbitofrontal','paracentral','parsopercularis','parsorbitalis','parstriangularis','precentral','rostralmiddlefrontal','superiorfrontal','frontalpole'],
 'parietal':['inferiorparietal','postcentral','precuneus','superiorparietal','supramarginal'],'temporal':['bankssts','entorhinal','fusiform','inferiortemporal','middletemporal','parahippocampal','superiortemporal','temporalpole','transversetemporal'],
 'occipital':['cuneus','lateraloccipital','lingual','pericalcarine'],'limbico':['caudalanteriorcingulate','isthmuscingulate','posteriorcingulate','rostralanteriorcingulate'],'insula':['insula']}
LOBS=list(LOB)
def cerca(P,Q,q,k=5,tope=12):
    d,i=cKDTree(P).query(Q,k=k);w=1/(d+.5)**2;out=np.zeros(len(Q),int)
    for a in range(len(Q)):
        out[a]=np.bincount(q[i[a]],weights=w[a]).argmax() if d[a,0]<tope else 0
    return out
def alisa(l,cs,n=2):
    """Bordes limpios: cada vértice toma la etiqueta más votada entre sus vecinos."""
    E=np.vstack([cs[:,[0,1]],cs[:,[1,2]],cs[:,[2,0]]]);E=np.vstack([E,E[:,::-1]]);K=l.max()+1
    for _ in range(n):V=np.zeros((len(l),K));V[np.arange(len(l)),l]=1.6;np.add.at(V,(E[:,0],l[E[:,1]]),1);l=V.argmax(1)
    return l
def sube(v,f):m=trimesh.remesh.subdivide_loop(v,f,1);return m
def parte(a,b,c,s,lo,br,F):
    """Corta los triángulos que tocan dos lóbulos y alisa la línea de corte: así cada lóbulo se separa con un borde limpio."""
    n=len(a);M={};nv=[];seg=[];out=[];fl=[]
    def med(i,j):
        k=(min(i,j),max(i,j))
        if k not in M:M[k]=n+len(nv);nv.append(k)
        return M[k]
    for t in F:
        l=lo[t]
        if l[0]==l[1]==l[2]:out.append(t);fl.append(l[0]);continue
        if len(set(l))==2:
            k=[i for i in range(3) if (l==l[i]).sum()==1][0];x,y,z=t[k],t[(k+1)%3],t[(k+2)%3];p,q=med(x,y),med(x,z);out+=[(x,p,q),(p,y,z),(p,z,q)];fl+=[lo[x],lo[y],lo[y]];seg.append((p,q))
        else:
            x,y,z=t;p,q,r=med(x,y),med(y,z),med(z,x);o=n+len(nv);nv.append((x,y,z));out+=[(x,p,o),(x,o,r),(y,q,o),(y,o,p),(z,r,o),(z,o,q)];fl+=[lo[x]]*2+[lo[y]]*2+[lo[z]]*2;seg+=[(p,o),(q,o),(r,o)]
    m=lambda v:np.vstack([v,[np.mean([v[i] for i in k],0) for k in nv]]);a,b,c=m(a),m(b),m(c);s=np.r_[s,[np.mean([s[i] for i in k]) for k in nv]];lo=np.r_[lo,[lo[k[0]] for k in nv]];br=np.r_[br,[br[k[0]] for k in nv]]
    E=np.array(seg);E=np.vstack([E,E[:,::-1]]);g=np.bincount(E[:,0],minlength=len(a))
    for _ in range(14):
        for v in(a,b,c):
            q=np.zeros_like(v);np.add.at(q,E[:,0],v[E[:,1]]);k=g>=2;v[k]=v[k]*.5+q[k]/g[k,None]*.5
    return a,b,c,s,lo,br,np.array([list(map(int,t)) for t in out]),np.array(fl)
out={'piezas':[]};bufs=[];pos=0
def mete(a):
    global pos
    b=a.tobytes();b+=b'\0'*(-len(b)%4);o=pos;bufs.append(b);pos+=len(b);return [o,int(a.size),a.dtype.name]
def cuanto(v):                                                     # posiciones en 16 bits
    c=(v.max(0)+v.min(0))/2;r=float(np.abs(v-c).max());return mete(np.round((v-c)/r*32767).astype(np.int16)),[*map(float,c)],r
for lado,h in(('izq','left'),('der','right')):
    pial,cs=gii(f'pial_{h}');bl=gii(f'white_{h}')[0];inf=gii(f'infl_{h}')[0];sul=gii(f'sulc_{h}')[0].astype(float);cs=cs.astype(int)
    P,B=mni(pial),mni(bl);mid=(P+B)/2;base=1000 if lado=='izq' else 2000;s=-1 if lado=='izq' else 1
    ids=[(base+int(k)%1000,LOBS.index(l)) for k,n in Ldk.items() if k//1000==1 for l in LOBS if n[7:] in LOB[l]]
    pts=[puntos(dk,adk,[a]) for a,_ in ids];l=np.concatenate([np.full(len(p),b+1) for p,(_,b) in zip(pts,ids)]);lob=alisa(cerca(np.vstack(pts),mid,l),cs,3)
    Q=[(k,int(n.split('_')[-1])) for k,n in Lba.items() if n.startswith('Brodmann')];pts=[p[p[:,0]*s>-1] for p in(puntos(ba,aba,[a]) for a,_ in Q)];l=np.concatenate([np.full(len(p),b) for p,(_,b) in zip(pts,Q)]);bro=alisa(cerca(np.vstack(pts),mid,l,9,14),cs,14)
    # la pared medial (donde se une al centro) no es corteza: en fsaverage el grosor ahí es 0
    med=np.linalg.norm(P-B,axis=1)<.15;lob[med]=0;bro[med]=0
    print(lado,len(P),'lóbulos',np.bincount(lob),'Brodmann',sorted(set(bro)))
    v1,f1=sube(P,cs);b1,_=sube(B,cs);i1,_=sube(inf,cs)
    n=len(P);vi=np.arange(n);_,near=cKDTree(P).query(v1,k=3)
    # los vértices nuevos toman la etiqueta más cercana sobre la malla original; el surco se interpola
    d,_=cKDTree(P).query(v1,k=3);w=1/(d+1e-3);w/=w.sum(1,keepdims=True);s1=(sul[near]*w).sum(1);lo,br=lob[near[:,0]],bro[near[:,0]];lo,br=alisa(lo,f1,6),alisa(br,f1,10)
    i1=mni(i1);i1=i1-i1.mean(0)+v1.mean(0)+[s*18,0,0]
    a=esc(v1);b=esc(b1);c=esc(i1);a,b,c,s1,lo,br,f1,fl=parte(a,b,c,s1,lo,br,f1);sg=np.clip((s1+14)/28*255,0,255).astype(np.uint8);x=dict(lado=lado,n=len(a),pos=cuanto(a),blanca=cuanto(b),inflada=cuanto(c),surco=mete(sg),lobulo=mete(lo.astype(np.uint8)),brodmann=mete(br.astype(np.uint8)),caras=mete(f1.astype(np.uint32).ravel()),lobcara=mete(fl.astype(np.uint8)))
    out['corteza_'+lado]=x
out['lobulos']=LOBS
# — Piezas de dentro: afín de BodyParts3D a MNI con los centros de las estructuras que están en los dos sitios
g=trimesh.load('../querencia-web/.github/gen-cerebro/cerebro.glb');info={p['id']:p for p in json.load(open('../querencia-web/.github/gen-cerebro/piezas.json'))['piezas']};ms={}
for nodo in g.graph.nodes_geometry:
    T,geo=g.graph[nodo];m=g.geometry[geo].copy();m.apply_transform(T);k=nodo if nodo in info else geo
    if k in info:m.merge_vertices();ms[k]=m
PAR={'hipocampo_i':[17],'hipocampo_d':[53],'amigdala_i':[18],'amigdala_d':[54],'talamo_i':[10],'talamo_d':[49],'caudado_i':[11],'caudado_d':[50],'putamen_i':[12],'putamen_d':[51],'palido_i':[13],'palido_d':[52],'ventriculo_3':[14],'ventriculo_4':[15],'cerebelo':[7,8,46,47],'cuerpo_calloso':[251,252,253,254,255]}
def cen(m):p=trimesh.sample.sample_surface_even(m,1500,seed=1)[0];return (p.max(0)+p.min(0))/2*.5+p.mean(0)*.5
X,Y,N=[],[],[]
for k,i in PAR.items():
    if k in ms:q=esc(puntos(dk,adk,i));X.append(cen(ms[k]));Y.append((q.max(0)+q.min(0))/2*.5+q.mean(0)*.5);N.append(k)
X,Y=np.array(X),np.array(Y);H=np.c_[X,np.ones(len(X))];R=np.linalg.lstsq(np.r_[H,np.c_[np.eye(3)*.15,np.zeros(3)]],np.r_[Y,np.eye(3)*.15*1.03],rcond=None)[0]
print('encaje: error medio',round(float(np.linalg.norm(H@R-Y,axis=1).mean()/S),1),'mm');print(np.round(R,3));print({k:round(float(e/S),1) for k,e in zip(N,np.linalg.norm(H@R-Y,axis=1))})
DEL_ATLAS={'hipocampo':('Hipocampo','limbico',[17],[53],1.15),'amigdala':('Amígdala','limbico',[18],[54],1.2),'talamo':('Tálamo','nucleos',[10],[49],1.4),'caudado':('Núcleo caudado','nucleos',[11],[50],1.05),
 'putamen':('Putamen','nucleos',[12],[51],1.25),'palido':('Globo pálido','nucleos',[13],[52],1.1),'accumbens':('Núcleo accumbens','nucleos',[26],[58],1.1),'ventriculo_lat':('Ventrículo lateral','ventriculos',[4,5],[43,44],.95),
 'ventriculo_3':('Tercer ventrículo','ventriculos',[14],None,.7),'ventriculo_4':('Cuarto ventrículo','ventriculos',[15],None,.7),'cuerpo_calloso':('Cuerpo calloso','blanca',[251,252,253,254,255],None,1.)}
def pieza(id,nombre,capa,lado,m,sub=0,liso=0):
    v,f=np.asarray(m.vertices),np.asarray(m.faces)
    for _ in range(sub):v,f=trimesh.remesh.subdivide_loop(v,f,1)
    m=trimesh.Trimesh(v,f,process=False)
    if liso:trimesh.smoothing.filter_taubin(m,iterations=liso)
    v=np.asarray(m.vertices);q,c,r=cuanto(v);out['piezas'].append(dict(id=id,nombre=nombre,capa=capa,lado=lado,n=len(v),pos=[q,c,r],caras=mete(np.asarray(m.faces).astype(np.uint32 if len(v)>65535 else np.uint16).ravel()),centro=[*map(float,(v.max(0)+v.min(0))/2)]));print(id,len(v),end=' · ')
for k,m in ms.items():
    p=info[k]
    if p['capa'] in('corteza',) or k.startswith('blanca') or k=='cerebelo' or k.removesuffix('_i').removesuffix('_d') in DEL_ATLAS:continue
    m.vertices=np.c_[m.vertices,np.ones(len(m.vertices))]@R;pieza(k,p['nombre'],p['capa'],p['lado'],m,1 if len(m.faces)<9000 else 0,6)
def de_volumen(vol,af,ids,suave,nivel=.5,paso=1):
    x=gaussian_filter(np.pad(np.isin(vol,ids),4).astype(np.float32),suave);v,f,_,_=marching_cubes(x,nivel-.12*(suave>.8),step_size=paso);return trimesh.Trimesh(esc((v-4)@af[:3,:3].T+af[:3,3]),f if np.linalg.det(af[:3,:3])<0 else f[:,::-1])
for k,(n,capa,a,b,sg) in DEL_ATLAS.items():
    for l,ids in(('i',a),('d',b)):
        if ids:pieza(k+('_'+l if b else ''),n,capa,{'i':'izq','d':'der'}[l] if b else 'centro',de_volumen(dk,adk,ids,sg),0,16)
# — Cerebelo: se saca de la resonancia media, que sí conserva sus láminas
t=nb.load(A+'templates/mni_icbm152_t1_tal_nlin_asym_09c_brain.nii.gz');T=np.asarray(t.dataobj).astype(np.float32);at=t.affine
q=puntos(dk,adk,[7,8,46,47]);m=np.zeros(T.shape,bool);ii=np.round((q-at[:3,3])@np.linalg.inv(at[:3,:3]).T).astype(int);m[tuple(ii.T)]=1;m=binary_dilation(m,iterations=3);qs=puntos(dk,adk,[16]);b=np.zeros(T.shape,bool);ii=np.round((qs-at[:3,3])@np.linalg.inv(at[:3,:3]).T).astype(int);b[tuple(ii.T)]=1
cb=np.where(m&~binary_dilation(b,iterations=1),T,0);z=zoom(gaussian_filter(cb,.55),1.4,order=1);v,f,_,_=marching_cubes(z,46);m=trimesh.Trimesh(esc((v/1.4)@at[:3,:3].T+at[:3,3]),f[:,::-1] if np.linalg.det(at[:3,:3])>0 else f);m=max(m.split(only_watertight=False),key=lambda x:len(x.faces))
import fast_simplification as fs
v,f=fs.simplify(np.asarray(m.vertices,np.float32),np.asarray(m.faces),1-90000/len(m.faces)) if len(m.faces)>90000 else (m.vertices,m.faces);m=trimesh.Trimesh(v,f);trimesh.repair.fix_normals(m);pieza('cerebelo','Cerebelo','cerebelo','centro',m,0,3)
out['escala']=S;out['centro']=[*map(float,C0)]
# — Resonancia para los cortes: 8 bits, 1,25 mm
x0,x1=np.argwhere(T>5).min(0)-2,np.argwhere(T>5).max(0)+3;V=T[x0[0]:x1[0],x0[1]:x1[1],x0[2]:x1[2]];V=zoom(gaussian_filter(V,.4),.8,order=1);V=np.clip(V/98*255,0,255).astype(np.uint8);o=x0@at[:3,:3].T+at[:3,3]
# etiquetas de cada punto del corte: al tocarlo se sabe qué es
NOM={3:'Sustancia blanca'};G={}
def et(n,ids):G[n]=ids
for i,l in enumerate(LOBS):et(['Lóbulo frontal','Lóbulo parietal','Lóbulo temporal','Lóbulo occipital','Lóbulo límbico (cíngulo)','Ínsula'][i],[b+k%1000 for k,n in Ldk.items() if k//1000==1 and n[7:] in LOB[l] for b in(1000,2000)])
et('Sustancia blanca',[2,41]);et('Cerebelo',[7,8,46,47]);et('Tronco del encéfalo',[16]);et('Diencéfalo ventral',[28,60])
for k,(n,_,a,b,_) in DEL_ATLAS.items():et(n,a+(b or []))
noms=['']+list(G);X=np.stack(np.meshgrid(*[np.arange(n) for n in V.shape],indexing='ij'),-1).reshape(-1,3)*1.25+o;ii=np.round((X-adk[:3,3])@np.linalg.inv(adk[:3,:3]).T).astype(int);ok=((ii>=0)&(ii<dk.shape)).all(1);e=np.zeros(len(X),int);e[ok]=dk[tuple(ii[ok].T)]
lut=np.zeros(3000,np.uint8)
for i,n in enumerate(noms[1:],1):lut[G[n]]=i
E=lut[e].reshape(V.shape);print('\netiquetas',np.bincount(E.ravel()));import gzip
out['volumen']=dict(dim=[*map(int,V.shape)],origen=[*map(float,o)],paso=1.25,nombres=noms);w=lambda f,b:(open(f,'wb').write(gzip.compress(b,9)),print(f,len(b)//1024,'→',__import__('os').path.getsize(f)//1024,'KB'))
w('sal/volumen.bin.gz',V.tobytes(order='F')+E.tobytes(order='F'));w('sal/cerebro.bin.gz',b''.join(bufs));json.dump(out,open('sal/cerebro.json','w'),ensure_ascii=False,separators=(',',':'))
