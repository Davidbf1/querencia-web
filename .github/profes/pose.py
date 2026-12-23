# Articulaciones de una figura (DWPose) y dibujo del esqueleto que sigue el pintor.
import os, cv2, numpy as np, onnxruntime as ort
from huggingface_hub import hf_hub_download
_so = ort.SessionOptions(); _so.intra_op_num_threads = int(os.environ.get('HILOS', os.cpu_count())); _so.enable_cpu_mem_arena = False
S = ort.InferenceSession(hf_hub_download('yzd-v/DWPose', 'dw-ll_ucoco_384.onnx'), _so, providers=['CPUExecutionProvider'])
def pose(im,caja):
    x0,y0,x1,y1=caja;cx,cy=(x0+x1)/2,(y0+y1)/2;w,h=(x1-x0)*1.25,(y1-y0)*1.25
    if w/h>.75:h=w/.75
    else:w=h*.75
    M=np.array([[288/w,0,144-cx*288/w],[0,384/h,192-cy*384/h]]);z=cv2.warpAffine(im,M,(288,384),borderValue=(240,240,240)).astype(np.float32)
    z=((z-(123.675,116.28,103.53))/(58.395,57.12,57.375)).transpose(2,0,1)[None].astype(np.float32)
    a,b=S.run(None,{S.get_inputs()[0].name:z});k=np.stack([a[0].argmax(1)/2,b[0].argmax(1)/2],1);s=np.minimum(a[0].max(1),b[0].max(1))
    return np.stack([k[:,0]*w/288+cx-w/2,k[:,1]*h/384+cy-h/2,s],1)[:17]
ORD=[0,None,6,8,10,5,7,9,12,14,16,11,13,15,2,1,4,3]
LIM=[(1,2),(1,5),(2,3),(3,4),(5,6),(6,7),(1,8),(8,9),(9,10),(1,11),(11,12),(12,13),(1,0),(0,14),(14,16),(0,15),(15,17)]
COL=[(255,0,0),(255,85,0),(255,170,0),(255,255,0),(170,255,0),(85,255,0),(0,255,0),(0,255,85),(0,255,170),(0,255,255),(0,170,255),(0,85,255),(0,0,255),(85,0,255),(170,0,255),(255,0,255),(255,0,170),(255,0,85)]
def op(k):
    r=[]
    for o in ORD:r.append(np.r_[(k[5,:2]+k[6,:2])/2,min(k[5,2],k[6,2])] if o is None else k[o])
    return np.array(r)
def dibuja(P,T,esc,um=.25,base=None):
    c=np.zeros((T,T,3),np.uint8) if base is None else base.copy()
    for (a,b),col in zip(LIM,COL):
        if P[a,2]<um or P[b,2]<um:continue
        A,B=P[a,:2]*esc,P[b,:2]*esc;m=(A+B)/2;L=np.linalg.norm(A-B);an=np.degrees(np.arctan2(A[1]-B[1],A[0]-B[0]))
        cv2.fillConvexPoly(c,cv2.ellipse2Poly((int(m[0]),int(m[1])),(int(L/2),6),int(an),0,360,1),[int(v*.6) for v in col])
    for i in range(18):
        if P[i,2]>=um:cv2.circle(c,(int(P[i,0]*esc),int(P[i,1]*esc)),6,COL[i],-1)
    return c
