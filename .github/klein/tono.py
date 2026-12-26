"""Devuelve a la lámina en 3D el color de la original, zona a zona, sin tocar el detalle. python tono.py <original> <3d> <salida> [fuerza]"""
import sys,cv2,numpy as np
def tono(o,n,k=.8):
    o=cv2.resize(o,(n.shape[1],n.shape[0]),interpolation=cv2.INTER_AREA)
    A,B=[cv2.cvtColor(x.astype(np.float32)/255,cv2.COLOR_BGR2LAB) for x in (o,n)]
    s=n.shape[1]/14
    d=cv2.GaussianBlur(A,(0,0),s)-cv2.GaussianBlur(B,(0,0),s)
    B+=d*np.array([k*1.1,k,k],np.float32);B[...,0]=np.clip(B[...,0],0,100)
    return np.clip(cv2.cvtColor(B,cv2.COLOR_LAB2BGR)*255,0,255).astype(np.uint8)
if __name__=='__main__':
    cv2.imwrite(sys.argv[3],tono(cv2.imread(sys.argv[1]),cv2.imread(sys.argv[2]),float(sys.argv[4]) if len(sys.argv)>4 else .8),[cv2.IMWRITE_WEBP_QUALITY,88])
