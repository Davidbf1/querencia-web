"""El acabado: un resplandor suave alrededor de las luces, viñeta y un grano casi invisible. python brillo.py <carpeta> <salida> [ancho alto]"""
import sys,glob,os,numpy as np,cv2
D,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); r=np.random.default_rng(1)
for f in sorted(glob.glob(D+'/*.png')):
    x=cv2.imread(f).astype(np.float32)/255
    if len(sys.argv)>3: x=cv2.resize(x,(int(sys.argv[3]),int(sys.argv[4])),interpolation=cv2.INTER_LANCZOS4).clip(0,1)
    h,w=x.shape[:2]; l=np.clip((x.max(2,keepdims=True)-.72)/.28,0,1)*x; g=sum(cv2.GaussianBlur(l,(0,0),w*s)*k for s,k in((.008,.35),(.03,.4),(.09,.45)))
    x=1-(1-x)*(1-np.clip(g,0,1)); y,X=np.mgrid[0:h,0:w]; v=1-.2*np.clip(((X/w-.5)**2*1.2+(y/h-.5)**2)*2,0,1)[...,None]
    cv2.imwrite(f'{O}/{os.path.basename(f)}',((x*v)*255+r.normal(0,.9,(h,w,1))).clip(0,255).astype(np.uint8))
