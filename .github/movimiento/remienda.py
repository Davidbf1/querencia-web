"""Mete en un clip ya terminado solo los trozos arreglados, sin convertir el color: cada paso a BGR y vuelta oscurece un punto, y se nota en la unión con el clip siguiente.
Uso: remienda.py <clip.mp4> <arreglado.mp4> <salida.mp4> <x0>,<y0>,<x1>,<y1> <fotograma,fotograma…>"""
import subprocess,sys,numpy as np,cv2
L=960;n=L*L*3//2
def lee(f):
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','yuv420p','-'],capture_output=True).stdout;return np.frombuffer(b,np.uint8).reshape(-1,n).copy()
def planos(a):
    k=L*L;return a[:k].reshape(L,L),a[k:k+k//4].reshape(L//2,L//2),a[k+k//4:].reshape(L//2,L//2)
def graba(A,f):
    p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s','960x960','-r','24','-i','-','-c:v','libx264','-crf','19','-preset','slow','-tune','animation','-movflags','+faststart',f],stdin=subprocess.PIPE);p.stdin.write(A.tobytes());p.stdin.close();p.wait()
def cambia(orig,arreglado,malos,caja,sal):
    O,R=lee(orig),lee(arreglado);x0,y0,x1,y1=caja;m=np.zeros((L,L),np.float32);m[y0:y1,x0:x1]=1;m=cv2.GaussianBlur(m,(0,0),4);m2=cv2.resize(m,(L//2,L//2),interpolation=cv2.INTER_AREA)
    for i in malos:
        for o,r,w in zip(planos(O[i]),planos(R[i]),(m,m2,m2)):
            f=w<.01;s=float((o[f].astype(float)-r[f]).mean());o[:]=np.clip(o*(1-w)+(r+s)*w,0,255).round().astype(np.uint8)
    graba(O,sal);return O
if __name__ == '__main__': cambia(sys.argv[1], sys.argv[2], [int(k) for k in sys.argv[5].split(',')], tuple(map(int, sys.argv[4].split(','))), sys.argv[3])
