"""Une los fotogramas de un paisaje en un bucle sin costura: acabado, fundido de cola con cabeza (agua y nubes) y el doble de fotogramas con RIFE.
python montar.py <carpeta de png> <salida.mp4> <rife.onnx> [ancho alto]"""
import sys,glob,subprocess,numpy as np,cv2,onnxruntime as ort
D,O,RIFE=sys.argv[1:4]; N,C=168,14; F=sorted(glob.glob(D+'/*.png')); assert len(F)>=N+C,('faltan fotogramas',len(F)); X=[cv2.imread(f).astype(np.float32)/255 for f in F]
if len(sys.argv)>5: X=[cv2.resize(x,(int(sys.argv[4]),int(sys.argv[5])),interpolation=cv2.INTER_LANCZOS4).clip(0,1) for x in X]
for k in range(C): a=(k+1)/(C+1); a=a*a*(3-2*a); X[k]=X[k]*a+X[N+k]*(1-a)            # al volver a empezar, lo que venía se disuelve en lo que toca
X=X[:N]; h,w=X[0].shape[:2]; o=ort.SessionOptions(); red=ort.InferenceSession(RIFE,o); H2,W2=-(-h//64)*64,-(-w//64)*64
z=lambda x:cv2.copyMakeBorder(x,0,H2-h,0,W2-w,cv2.BORDER_REPLICATE)[...,::-1].transpose(2,0,1)[None].astype(np.float32); I=[i.name for i in red.get_inputs()]; pl=len(red.get_inputs()[2].shape)==1; t=np.float32([.5]) if pl else np.full((1,1,H2,W2),.5,np.float32)
def medio(a,b): return np.clip(red.run(None,dict(zip(I,(z(a),z(b),t))))[0][0].transpose(1,2,0)[:h,:w,::-1],0,1)
yy,xx=np.mgrid[0:h,0:w]; V=(1-.2*np.clip(((xx/w-.5)**2*1.2+(yy/h-.5)**2)*2,0,1))[...,None].astype(np.float32); r=np.random.default_rng(1); G=[r.normal(0,.9,(h,w,1)) for _ in range(8)]
def acaba(x,i):
    l=np.clip((x.max(2,keepdims=True)-.8)/.2,0,1)*x; g=sum(cv2.GaussianBlur(l,(0,0),w*s)*k for s,k in ((.008,.22),(.03,.26),(.09,.3))); return (((1-(1-x)*(1-np.clip(g,0,1)))*V)*255+G[i%8]).clip(0,255).astype(np.uint8)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','24','-i','-','-c:v','libx264','-preset','slow','-crf','21','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',O],stdin=subprocess.PIPE); j=0
for i in range(N):
    p.stdin.write(acaba(X[i],j).tobytes()); p.stdin.write(acaba(medio(X[i],X[(i+1)%N]),j+1).tobytes()); j+=2
p.stdin.close(); assert p.wait()==0; cv2.imwrite(O[:-4]+'.webp',acaba(X[0],0),[cv2.IMWRITE_WEBP_QUALITY,84]); print(O,j,'fotogramas')
