import cv2,subprocess,numpy as np
O=cv2.resize(cv2.imread('orig.png'),(1248,704)).astype(np.float32); H,W=O.shape[:2]; X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def zona(ps,b):
    m=np.zeros((H,W),np.uint8); [cv2.fillPoly(m,[np.int32(p)],255) for p in ps]; return cv2.GaussianBlur(m,(0,0),b).astype(np.float32)/255
# cuánto se mueve cada planta (píxeles): las cabezas más que los pies; césped, seto, troncos y mesa, nada
A=5.5*zona([[(0,170),(150,190),(235,250),(240,390),(150,410),(0,390)]],22)+3*zona([[(0,390),(150,400),(150,500),(0,540)]],18)\
 +5.*zona([[(620,190),(900,150),(1010,120),(1225,110),(1225,280),(1000,268),(800,262),(640,262)]],18)+6*zona([[(900,0),(1248,0),(1248,95),(1130,95),(960,130),(890,40)]],16)\
 +4.5*zona([[(530,0),(660,0),(650,90),(560,90)]],14)+4*zona([[(0,590),(100,580),(110,704),(0,704)]],14)+1.5*zona([[(210,610),(365,600),(365,704),(210,704)]],12)
T=np.full((H,W),255,np.uint8)
for q in ([(246,480),(436,400),(640,322),(806,284),(1248,332),(1248,704),(374,704),(374,578),(250,534)],[(1228,240),(1248,240),(1248,340),(1228,340)]): cv2.fillPoly(T,[np.int32(q)],0)
T=cv2.erode(T,np.ones((5,5))); D=np.clip(cv2.distanceTransform(T,cv2.DIST_L2,5)/16,0,1); A=A*D
r=np.random.default_rng(4); N=180; S=[]
def ruido(s): n=cv2.GaussianBlur(r.standard_normal((H,W)).astype(np.float32),(0,0),s); return n/n.std()
F1,F2,F3=ruido(38),ruido(20),ruido(60)
o=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','25','-i','-','-c:v','libx264','-crf','13','-pix_fmt','yuv420p','/dev/shm/pr/c-libreta.mp4'],stdin=subprocess.PIPE); P=[]
for t in range(N):
    w=2*np.pi*t/N; raf=.75+.25*np.sin(w-X/420)                       # la racha recorre el jardín de izquierda a derecha
    dx=A*raf*(.75*np.sin(2*w-X/170+F1*1.1)+.35*np.sin(3*w+F2*1.6)); dy=A*.35*raf*np.sin(2*w+1.2+F3*1.2-X/210)
    f=cv2.remap(O,X-dx,Y-dy,cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)
    luz=1+.035*np.sin(w+F3)[...,None]*(D[...,None]); f=(f*luz).clip(0,255).astype(np.uint8); P.append(f[::2,::2]); o.stdin.write(f.tobytes())
o.stdin.close();o.wait(); P=np.float32(P); sd=P.std(0).mean(2)
cv2.imwrite('rev.jpg',np.vstack([np.hstack([P[0],P[40]]),np.hstack([P[90],cv2.applyColorMap((sd*10).clip(0,255).astype(np.uint8),cv2.COLORMAP_INFERNO)])]))
