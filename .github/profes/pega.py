import json,os,cv2,numpy as np
S='/tmp/claude-0/s/621187992687/scratchpad'; J=json.load(open('/home/user/klein/pulso.json')); V={}
for j in J:
    n,s=j['n'].rsplit('-pulso-',1); f=f"/home/user/klein/pulso/{j['n']}.webp"
    if os.path.exists(f): V.setdefault(n,[]).append((s,f,j))
def une(j,f,entero=False):
    B=cv2.imread(j['ref'][0]); x0,y0,x1,y1=j['recorte']; O=B[y0:y1,x0:x1].astype(np.float32); P=cv2.resize(cv2.imread(f),(x1-x0,y1-y0),interpolation=cv2.INTER_AREA).astype(np.float32)
    # pequeño desplazamiento entre las dos
    d,_=cv2.phaseCorrelate(cv2.cvtColor(P,cv2.COLOR_BGR2GRAY),cv2.cvtColor(O,cv2.COLOR_BGR2GRAY)); 
    if abs(d[0])<4 and abs(d[1])<4: P=cv2.warpAffine(P,np.float32([[1,0,d[0]],[0,1,d[1]]]),(P.shape[1],P.shape[0]),borderMode=cv2.BORDER_REPLICATE)
    m=np.ones(O.shape[:2],np.float32)
    for k in range(4):                                   # color de la original, sin contar lo que ha cambiado
        G=lambda a,s:cv2.GaussianBlur(a,(0,0),s); w=G(m,14)+1e-3; g=(G(np.log(O+8)*m[...,None],14)-G(np.log(P+8)*m[...,None],14))/w[...,None]; Q=np.clip(np.exp(np.log(P+8)+g)-8,0,255)
        D=cv2.GaussianBlur(np.abs(Q-O).max(2),(0,0),1.6); m=(D<16).astype(np.float32)
    M=(D>26).astype(np.uint8); M=cv2.morphologyEx(M,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8)); n,l,st,c=cv2.connectedComponentsWithStats(M); K=np.zeros_like(M); q=[]
    for i in range(1,n):
        if st[i,4]>=90: q.append((st[i].tolist(),[round(v) for v in c[i]]))
    return B,O,Q,l,st,q,(x0,y0,x1,y1)
if __name__=='__main__':
    for n,L in V.items():
        for s,f,j in L: _,O,Q,l,st,q,_2=une(j,f); print(n,s,[(a,c) for a,c in q])
