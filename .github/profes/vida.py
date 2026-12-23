# Da vida a un escenario pintado sin mover lo que no se mueve: llamas que tiemblan cada una a su aire, luces que respiran y
# motas de luz que flotan; las plantas se mecen y el agua se mueve, sin tocar a la persona (tapa). Todo encaja al repetirse: t va de 0 a 1 en el bucle entero.
import cv2,numpy as np
T=1024
def olas(r,n,lo,hi):
    k=r.integers(lo,hi,n);f=r.random(n)*2*np.pi;w=1/np.sqrt(np.arange(1,n+1));return lambda t:float((w*np.sin(2*np.pi*k*t+f)).sum()/w.sum())
class Vida:
    def __init__(s,esc,seg,semilla=1,motas=22,tapa=None,llamas=True):
        r=np.random.default_rng(semilla);s.esc=esc;s.l=[];R,G,B=esc[...,0],esc[...,1],esc[...,2]
        # la llama es lo más claro (casi blanco amarillo) y más alta que ancha; la cera, aunque brille, no se toca
        m=((R>246)&(G>212)&(R-B>18)&(R>=G)&(G>=B)).astype(np.uint8);n,_,st,ce=cv2.connectedComponentsWithStats(m,connectivity=4)
        hv=cv2.cvtColor(esc.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2HSV);hojas=cv2.blur((((hv[...,0]>24)&(hv[...,0]<88)&(hv[...,1]>70)).astype(np.float32)),(61,61))   # entre hojas no hay llamas: es sol en las ramas
        for i in range(1,n if llamas else 1):   # sin velas ni fuego en el sitio, lo claro es sol
            x,y,w,h,ar=st[i]
            if hojas[int(ce[i][1]),int(ce[i][0])]>.3:continue
            if not(12<ar<500) or w>18 or w>h*1.25 or h>w*6:continue
            s.l.append((x,y,w,h,(ce[i][0],ce[i][1]),olas(r,6,int(seg*.5),int(seg*4)+2),olas(r,4,int(seg*.3),int(seg*1.5)+2)))
        s.l=sorted(s.l,key=lambda q:-q[2]*q[3])[:24];s.yy,s.xx=np.mgrid[0:T,0:T].astype(np.float32)
        # hojas y agua: solo las zonas verdes con detalle y las azules lisas y bajas; en t=0 todo está en su sitio
        libre=1-cv2.GaussianBlur(cv2.dilate(tapa,np.ones((25,25))),(0,0),9) if tapa is not None else np.ones((T,T),np.float32);g=cv2.cvtColor(esc.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2HSV).astype(np.float32)
        verde=((g[...,0]>30)&(g[...,0]<88)&(g[...,1]>55)&(g[...,2]>25)).astype(np.float32);det=cv2.GaussianBlur(np.abs(cv2.Laplacian(g[...,2],cv2.CV_32F)),(0,0),8);s.hoja=cv2.GaussianBlur(verde*np.clip(det/9,0,1),(0,0),7)*libre
        azul=((g[...,0]>84)&(g[...,0]<125)&(g[...,1]>45)&(np.arange(T)[:,None]>T*.33)).astype(np.float32);s.agua=cv2.GaussianBlur(azul,(0,0),9)*libre
        q=lambda e:cv2.resize(cv2.GaussianBlur(r.random((32,32)).astype(np.float32),(0,0),e),(T,T),interpolation=cv2.INTER_CUBIC);f=q(2.2);f=(f-f.min())/(f.max()-f.min());s.fase=f*2*np.pi*1.6;s.onda=s.yy*2*np.pi/46+f*9
        c=esc.reshape(-1,3);luz=c[c.sum(1)>np.percentile(c.sum(1),97)].mean(0);s.col=luz/luz.max()*255
        s.m=[(r.random()*T,r.random()*T*.9+40,r.normal(0,30),-r.uniform(40,130),r.uniform(1.1,3.2),r.random(),int(r.integers(1,3)),r.uniform(.18,.5)) for _ in range(motas)]
    def __call__(s,t):
        w=2*np.pi*t;h=s.hoja*(np.sin(w+s.fase)-np.sin(s.fase)+.35*(np.sin(2*w+2.3*s.fase)-np.sin(2.3*s.fase)));a=s.agua*(np.sin(2*w+s.onda)-np.sin(s.onda))
        o=cv2.remap(s.esc,(s.xx-2.3*h-1.5*a).astype(np.float32),(s.yy-.9*h-.7*a).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        for x,y,w,h,ce,br,mv in s.l:
            q=int(max(w,h)*5+34);x0,x1,y0,y1=max(0,int(ce[0])-q),min(T,int(ce[0])+q),max(0,int(ce[1])-q),min(T,int(ce[1])+q);X,Y=s.xx[y0:y1,x0:x1],s.yy[y0:y1,x0:x1]
            pie=y+h;sube=np.clip((pie-Y)/max(h,1),0,1.5)*np.exp(-((X-ce[0])/(w*1.3+4))**2)*np.clip((Y-(y-h*1.2))/max(h,1),0,1)
            dx=mv(t)*max(1.6,w*.45)*sube**1.6;dy=br(t)*max(1.4,h*.26)*sube
            z=cv2.remap(o,(X-dx).astype(np.float32),(Y+dy).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            d2=(X-ce[0])**2+(Y-ce[1])**2;halo=np.exp(-d2/(2*(q*.34)**2))[...,None];o[y0:y1,x0:x1]=z*(1+.15*br(t)*halo)
        for x,y,vx,vy,rad,f,k,al in s.m:
            u=(t*k+f)%1;px,py=x+vx*u+9*np.sin(2*np.pi*(u*2+f)),y+vy*u;a=al*np.sin(np.pi*u)**1.4;q=int(rad*5)+2;x0,x1,y0,y1=int(px)-q,int(px)+q,int(py)-q,int(py)+q
            if x0<0 or y0<0 or x1>=T or y1>=T:continue
            g=np.exp(-((s.xx[y0:y1,x0:x1]-px)**2+(s.yy[y0:y1,x0:x1]-py)**2)/(2*rad**2))[...,None]*a;o[y0:y1,x0:x1]=o[y0:y1,x0:x1]*(1-g)+s.col*g
        return o
