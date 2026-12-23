"""linea.py <entrada> <salida> <x0,y0,escala del zoom> "x,y x,y" […]: borra una raya fina sobre la piel (coordenadas de la ampliación)."""
import sys, cv2, numpy as np
im=cv2.imread(sys.argv[1]); x0,y0,e=map(float,sys.argv[3].split(',')); s=4; H,W=im.shape[:2]
P=[[(float(p.split(',')[0])/e+x0,float(p.split(',')[1])/e+y0) for p in a.split()] for a in sys.argv[4:]]
X=[p for a in P for p in a]; a0=int(max(min(p[0] for p in X)-30,0)); b0=int(max(min(p[1] for p in X)-30,0)); a1=int(min(max(p[0] for p in X)+30,W)); b1=int(min(max(p[1] for p in X)+30,H))
z=cv2.resize(im[b0:b1,a0:a1],None,fx=s,fy=s,interpolation=cv2.INTER_CUBIC); m=np.zeros(z.shape[:2],np.uint8)
for a in P: cv2.polylines(m,[np.array([[int((x-a0)*s),int((y-b0)*s)] for x,y in a],np.int32)],False,255,14)
r=cv2.inpaint(z,m,9,cv2.INPAINT_TELEA); q=cv2.GaussianBlur(m,(0,0),2)[...,None]/255.; r=r*(1-q)+cv2.GaussianBlur(r,(0,0),3)*q
g=lambda v:cv2.resize(v.astype(np.float32),(a1-a0,b1-b0),interpolation=cv2.INTER_AREA); k=g(cv2.GaussianBlur(cv2.dilate(m,np.ones((7,7))),(0,0),2)/255.)[...,None]
im[b0:b1,a0:a1]=np.clip(im[b0:b1,a0:a1]*(1-k)+g(r)*k,0,255); cv2.imwrite(sys.argv[2],im,[cv2.IMWRITE_WEBP_QUALITY,97])
