# Repinta en acuarela un clip dibujado: separa la figura de su fondo plano y la vuelve a pintar sobre un estudio en acuarela.
import subprocess,sys,os,numpy as np,cv2
S=os.path.dirname(os.path.abspath(__file__))+'/';T=int(os.environ.get('LADO',720))
def lee(f):
    a=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    return np.frombuffer(a,np.uint8).reshape(-1,480,480,3).astype(np.float32)
def ruido(q,sem):
    r=np.random.default_rng(sem).normal(0,1,(T,T)).astype(np.float32);r=cv2.GaussianBlur(r,(0,0),q);return r/r.std()
PL={}
for st in('gym','calma'):
    p=np.load(S+f'plato-{st}.npy').astype(np.float32)
    if st=='calma':   # la elipse de sombra se borra del fondo: cambia de un clip a otro
        t=np.linspace(0,1,20)[:,None,None];p[385:405,114:360]=p[383:385,114:360].mean(0)[None]*(1-t)+p[405:407,114:360].mean(0)[None]*t
    PL[st]=p
N1,N2,N3,NX,NY,NB=ruido(26,1),ruido(7,2),ruido(1.1,3),ruido(9,4),ruido(9,5),ruido(3,6)
YY,XX=np.mgrid[0:T,0:T].astype(np.float32)
def suave(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)
DET={k:np.clip(cv2.GaussianBlur(cv2.dilate(np.hypot(cv2.Sobel(v,cv2.CV_32F,1,0),cv2.Sobel(v,cv2.CV_32F,0,1)).max(2)/4,np.ones((3,3))),(0,0),1),0,26) for k,v in PL.items()}
q=np.abs(PL['calma']-cv2.GaussianBlur(PL['calma'][:,238:242].mean(1,keepdims=True)*np.ones((1,480,1),np.float32),(0,0),1)).max(2);HOJAS=cv2.dilate(((q>22)&(YY[:480,:480]>270)).astype(np.uint8),np.ones((9,9)))>0
def mascara(f,st):
    p=PL[st];q=1.0;d=np.abs(cv2.GaussianBlur(f,(0,0),q)-cv2.GaussianBlur(p,(0,0),q)).max(2)
    # en las líneas del dibujo de fondo (hojas, círculos) la compresión deja restos: allí se exige más diferencia
    d=d-DET[st]*(.5 if st=='gym' else .3)
    ref=np.array((66,54,110) if st=='gym' else (224,208,225),np.float32)
    s=(np.abs(f-ref).max(2)<14);s[:382]=0;s[408:]=0
    lo,hi=(10,26) if st=='gym' else (4.5,11)
    m=suave(lo,hi,d);m[s&(cv2.erode((d>60).astype(np.uint8),np.ones((3,3)))==0)]=0
    if st=='gym':m[384:404]*=(np.abs(f[384:404]-np.array((66,54,110),np.float32)).max(2)>30)
    if st=='calma':   # borde suavizado de la sombra: colores entre la sombra y el fondo
        z=slice(378,410);v=ref-p[z];q2=np.clip(((f[z]-p[z])*v).sum(2)/((v*v).sum(2)+1e-3),0,1.15);r=np.abs(f[z]-p[z]-q2[...,None]*v).max(2);m[z]*=suave(5,11,r)
    b=(m>.4).astype(np.uint8);n,l,e,_=cv2.connectedComponentsWithStats(b,connectivity=8)
    fuera=np.isin(l,[i for i in range(1,n) if e[i,4]<60 or (e[i,3]<14 and e[i,1]>378)]);m[cv2.dilate(fuera.astype(np.uint8),np.ones((3,3)))*(1-cv2.dilate(np.isin(l,[i for i in range(1,n) if e[i,4]>=200]).astype(np.uint8),np.ones((3,3))))>0]=0
    # agujeritos dentro de la figura
    b=(m<.6).astype(np.uint8);n,l,e,_=cv2.connectedComponentsWithStats(b,connectivity=4)
    m[np.isin(l,[i for i in range(1,n) if e[i,4]<90])]=1
    # donde el cuerpo tapa las hojas del fondo viejo los colores se confunden: se cierra el hueco a lo largo del cuerpo
    h=np.zeros((480,480),bool)
    if st=='calma':
        b=(m>.5).astype(np.uint8);z=np.maximum(cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((1,23),np.uint8)),cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)))
        h=(z>0)&(m<.9)&HOJAS;m[h]=1
    return m.astype(np.float32),s,h
SUE={'gym':.828*T,'calma':.832*T}
def color(c):
    """Lleva los colores planos a pigmentos de acuarela: negros a ciruela, rojos vivos a coral, todo algo más suave."""
    lum=c.mean(2,keepdims=True)
    c=c+(np.array((86,72,98),np.float32)*(.75+.5*lum/60)-c)*suave(75,30,lum)*.85
    rojo=suave(70,130,c[...,:1]-np.maximum(c[...,1:2],c[...,2:]))
    c=c+(np.array((226,134,122),np.float32)*(.55+.45*lum/110)-c)*rojo*.75
    piel=suave(18,40,c[...,:1]-c[...,2:])*suave(150,200,lum)
    return c+(c*np.array((1.02,.93,.88),np.float32)-c)*piel
def pinta(f,st,fondo):
    m,s,h=mascara(f,st);c=color(f)
    w=cv2.erode(m,np.ones((5,5)));w=np.where(w>.9,1,0).astype(np.float32)
    if h.any():
        w[cv2.dilate(h.astype(np.uint8),np.ones((3,3)))>0]=0;g=cv2.GaussianBlur(w,(0,0),7)[...,None];c=np.where(h[...,None],cv2.GaussianBlur(c*w[...,None],(0,0),7)/(g+1e-4),c).astype(np.float32);w[h]=1
    cw=cv2.GaussianBlur(c*w[...,None],(0,0),2.1)/(cv2.GaussianBlur(w,(0,0),2.1)[...,None]+1e-3)
    k=np.clip(cv2.GaussianBlur(w,(0,0),2.1)*4,0,1)[...,None];c=np.where(w[...,None]>.9,c,cw*k+c*(1-k)).astype(np.float32)
    M=cv2.resize(m,(T,T),interpolation=cv2.INTER_CUBIC);C=cv2.resize(c,(T,T),interpolation=cv2.INTER_LANCZOS4)
    mx,my=XX+NX*.45,YY+NY*.45
    M=cv2.remap(M,mx,my,cv2.INTER_LINEAR);C=np.clip(cv2.remap(C,mx,my,cv2.INTER_LINEAR),0,255).astype(np.float32)
    M=suave(.34,.66,cv2.GaussianBlur(M,(0,0),1.3)).astype(np.float32)
    C=cv2.bilateralFilter(C,5,22,3)
    ancho=cv2.GaussianBlur(M,(0,0),9);fino=cv2.GaussianBlur(M,(0,0),2.2)
    papel=np.array((255,251,245),np.float32)
    A=(papel-C)/255
    dens=1+.11*N1+.06*N2+.035*N3
    A=np.maximum(A,.035)*np.clip(dens,.6,1.4)[...,None]*(1.08-.24*suave(.55,1,ancho))[...,None]   # más agua en el centro de cada forma
    contorno=M*(1-fino)                                                                          # línea fina de pigmento seco
    A+=contorno[...,None]*np.array((.34,.42,.26),np.float32)*(.9+.35*N2)[...,None]
    F=np.clip(papel-A*255,0,255)
    pie=M[int(.70*T):int(.86*T)]*np.linspace(.15,1,int(.86*T)-int(.70*T),dtype=np.float32)[:,None]   # lo que está cerca del suelo da sombra
    col=cv2.GaussianBlur(pie.max(0)[None],(0,0),sigmaX=20,sigmaY=.1)[0]
    so=col[None]*np.exp(-((YY-SUE[st])/(T*(.017 if st=='calma' else .021)))**2)*(.62 if st=='calma' else 1.05)*(1+.12*N2)
    halo=np.clip(cv2.GaussianBlur(M,(0,0),16)*1.5,0,1)[...,None]*.34                              # el fondo se aclara un poco alrededor
    B=fondo+(papel-fondo)*halo;B=B*(1-so[...,None]*np.array((.40,.46,.24),np.float32))
    return F*M[...,None]+B*(1-M[...,None])
def suelo_alto(b,linea,meta=.55):
    """Sube la línea del suelo (de «linea» a «meta», en tanto por uno) para que las figuras tumbadas queden sobre él y no en el aire."""
    if linea<=meta:return b
    y=np.arange(T,dtype=np.float32)/T;o=np.where(y<meta,y*linea/meta,linea+(y-meta)*(1-linea)/(1-meta))*T
    return cv2.remap(b,XX,np.repeat(o[:,None],T,1).astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def esterilla(b,col,y0=.625,y1=.885):
    p=(np.array([[.12,y0],[.88,y0],[.975,y1],[.025,y1]])*T)
    for i in(0,1):pass
    m=np.zeros((T,T),np.float32);cv2.fillPoly(m,[p.round().astype(np.int32)],1.);m=cv2.GaussianBlur(m,(0,0),5*T/720);m=suave(.42,.62,cv2.remap(m,XX+NX*.55,YY+NY*.55,cv2.INTER_LINEAR))[...,None]
    s=cv2.GaussianBlur(np.roll(m[...,0],int(.012*T),0),(0,0),9*T/720)[...,None]
    b=b*(1-s*np.array((.24,.27,.15),np.float32))
    lum=b.mean(2,keepdims=True)/255;borde=(m[...,0]*(1-cv2.GaussianBlur(m[...,0],(0,0),3)))[...,None]
    c=255-(255-np.array(col,np.float32))*(1+.13*N1+.07*N2+.04*N3)[...,None]*(1+.5*borde)
    c=c*(.80+.25*np.clip(cv2.GaussianBlur(lum.astype(np.float32),(0,0),12)[...,None],0,1))
    return b*(1-m)+c*m
def clip(ent,sal,st,fondo,n=None):
    X=lee(ent)[:n]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{T}x{T}','-r','24','-i','-','-c:v','libx264','-preset','slow','-crf',os.environ.get('CRF','25'),'-pix_fmt','yuv420p','-movflags','+faststart',sal],stdin=subprocess.PIPE)
    for f in X:p.stdin.write(np.clip(pinta(f,st,fondo),0,255).astype(np.uint8).tobytes())
    p.stdin.close();p.wait()
def fondo(f,linea=0,col=None,claro=.30):
    b=cv2.cvtColor(cv2.imread(f),cv2.COLOR_BGR2RGB);H=len(b);b=b[:int(H*.915),int(H*.0425):int(H*.9575)];linea=linea/.915    # sin la franja de abajo (a veces sale una falsa firma)
    b=cv2.resize(b,(T,T),interpolation=cv2.INTER_AREA).astype(np.float32)
    b=suelo_alto(b,linea)
    b=cv2.GaussianBlur(b,(0,0),1.1*T/720)      # un punto desenfocado: da profundidad y pesa menos
    b=b*(1-claro)+np.array((255,251,246),np.float32)*claro
    return esterilla(b,col).astype(np.float32) if col else b        # más claro, para que mande la figura
