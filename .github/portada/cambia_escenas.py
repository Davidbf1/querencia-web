import cv2,subprocess,sys,numpy as np
E='/home/user/querencia-web/portada/presentacion.mp4'; SRC=sys.argv[1] if len(sys.argv)>1 else E; SAL='/dev/shm/pres.mp4'
P='/dev/shm/pr/'; X=.7
# clip, entra, sale, fotogramas de encadenado al repetir
Z=[('c-porche',28.696,34.418,30),('c-sillones',45.336,50.65,12),('c-vela',55.959,58.951,12),('c-banco',58.951,61.942,14)]
import json,os
if os.path.exists('/dev/shm/zonas.json'): Z=[tuple(z) for z in json.load(open('/dev/shm/zonas.json'))]
def lee(f):
    c=cv2.VideoCapture(f);o=[]
    while 1:
        k,i=c.read()
        if not k:return o
        o.append(cv2.resize(i,(1280,720),interpolation=cv2.INTER_LANCZOS4))
def bucle(F,n,x):
    F=[f.astype(np.float32) for f in F];o=list(F)
    while len(o)<n:
        b=o[-x:];o=o[:-x]+[b[j]*(1-(j+1)/(x+1))+F[j]*((j+1)/(x+1)) for j in range(x)]+F[x:]
    return o[:n]
S=[]
for c,a,b,x in Z:
    i0=round(a*25);i1=round((b+X)*25);S.append([i0,i1,bucle(lee(P+c+'.mp4'),i1-i0+1,x),c])
q=round(X*25);v=cv2.VideoCapture(SRC);N=int(v.get(7));need=set()
for i0,i1,_,_ in S:need|={i0-1,i1+1}
G={};n=0
while 1:
    k,i=v.read()
    if not k:break
    if n in need:G[n]=i.astype(np.float32)
    n+=1
v=cv2.VideoCapture(SRC)
R=cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)),'redes.png'),-1).astype(np.float32);RA=R[...,3:]/255;REF=None   # iconos de las redes sobre el cierre: entran tras el texto y se apagan con el fundido final
o=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','25','-i','-','-i',SRC,'-map','0:v','-map','1:a','-c:a','copy','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',SAL],stdin=subprocess.PIPE)
for t in range(n):
    r=v.read()[1]; act=[s for s in S if s[0]<=t<=s[1]]
    if act:
        s=act[-1];w=s[2][t-s[0]];e=lambda u:u*u*(3-2*u)
        if t-s[0]<q:
            u=e((t-s[0]+1)/(q+1)); p=act[0][2][t-act[0][0]] if len(act)>1 else G[s[0]-1]; w=p*(1-u)+w*u
        elif s[1]-t<q and not any(z[0]<=s[1]<=z[1] and z is not s and z[0]>s[0] for z in S):
            u=e((s[1]-t+1)/(q+1)); w=G[s[1]+1]*(1-u)+w*u
        r=w.clip(0,255).astype(np.uint8)
    if t>=1655 and not os.environ.get('SIN_REDES'):   # si el vídeo de partida ya lleva los iconos, no se ponen dos veces
        u=min(1,(t-1655)/15); m=float(r[:200].mean()); REF=m if t<=1700 else REF; k=min(1,m/REF) if t>1700 else 1
        r=(r*(1-RA*u)+R[...,:3]*RA*u*k).clip(0,255).astype(np.uint8)
    o.stdin.write(r.tobytes())
o.stdin.close();o.wait();print(n,N)
