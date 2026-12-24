"""Quita relojes y pulseras: pone solo la muñeca repintada (klein, recorte del cuerpo) y pasa cada color al que tiene alrededor en la original (regresión local guiada)."""
import json,os,sys,cv2,numpy as np
sys.path.insert(0,'/tmp/claude-0/s/621187992687/scratchpad'); from pega import V,une
S='/tmp/claude-0/s/621187992687/scratchpad'; e=1.1475
Z={'m1_awa_base':[(152,175,95,238,27),(295,175,352,238,27)],'m1_awa_pecho-3':[(177,118,177,118,19),(295,178,295,178,21)],'m1_awa_rezo-1':[(207,111,207,111,17),(252,111,252,111,17)],
 'm2_hugo_base':[(95,224,95,224,18),(365,228,365,228,19)],'m2_hugo_pecho-3':[(290,175,290,175,21)],'m2_hugo_vientre-3':[(154,199,154,199,18),(296,198,296,198,21)],'m2_hugo_rezo-1':[(197,109,197,109,17),(256,111,256,111,19)],
 'm2_wei_base':[(93,224,93,224,19),(358,222,358,222,19)],'m2_wei_pecho-3':[(170,175,170,175,19),(293,171,293,171,21)],'m2_wei_rezo-1':[(190,162,190,162,21),(263,160,263,160,21)]}
H=[]
def tinte(O,P,w,s=24,eps=60.):
    # regresión local de color (guiada por la repintada): cada tono de la repintada pasa al que tiene alrededor en la original, sin contar el accesorio
    G=lambda x:cv2.GaussianBlur(x,(0,0),s); n=G(w)+1e-3; mP=np.dstack([G(P[...,c]*w)/n for c in range(3)]); mO=np.dstack([G(O[...,c]*w)/n for c in range(3)]); h,l=w.shape
    S=np.zeros((h,l,3,3),np.float32); K=np.zeros((h,l,3,3),np.float32)
    for i in range(3):
        for k in range(3): S[...,i,k]=G(P[...,i]*P[...,k]*w)/n-mP[...,i]*mP[...,k]; K[...,i,k]=G(P[...,i]*O[...,k]*w)/n-mP[...,i]*mO[...,k]
    A=np.linalg.solve(S+eps*np.eye(3,dtype=np.float32),K+eps*np.eye(3,dtype=np.float32)); return np.einsum('hwi,hwik->hwk',P-mP,A)+mO
for n,z in Z.items():
    s=dict(m1_awa_base='1').get(n,'1'); f=[x for x in V[n] if x[0]==s][0]; j=f[2]; B=cv2.imread(j['ref'][0]); x0,y0,x1,y1=j['recorte']; O=B[y0:y1,x0:x1].astype(np.float32); P=cv2.resize(cv2.imread(f[1]),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA).astype(np.float32)
    A=np.zeros(O.shape[:2],np.float32); T=A.copy()
    for a in z:
        p=[round(v*e) for v in a]; m=np.zeros_like(A); cv2.line(m,(p[0],p[1]),(p[2],p[3]),1.,2*p[4]); 
        if p[0]==p[2]: m[:]=0; cv2.circle(m,(p[0],p[1]),p[4],1.,-1)
        T=np.maximum(T,m)
    w=1-np.clip(cv2.dilate(T,np.ones((5,5))),0,1); Q=np.clip(tinte(O,P,w),0,255); a=cv2.GaussianBlur(T,(0,0),3.2)[...,None]; R=O*(1-a)+Q*a
    B[y0:y1,x0:x1]=np.clip(R,0,255).astype(np.uint8); cv2.imwrite(f'/home/user/klein/pulso_ok/{n}.png',B)
    for a in z:
        cx,cy=round((a[0]+a[2])/2*e),round((a[1]+a[3])/2*e); c=lambda I:cv2.resize(I[max(0,cy-70):cy+70,max(0,cx-70):cx+70].astype(np.uint8),(300,300),interpolation=cv2.INTER_CUBIC); H.append(np.hstack([c(O),c(np.clip(R,0,255))]))
while len(H)%3: H.append(np.zeros_like(H[0]))
cv2.imwrite(S+'/pega.jpg',np.vstack([np.hstack(H[i:i+3]) for i in range(0,len(H),3)]),[1,90]); print(len(H))
