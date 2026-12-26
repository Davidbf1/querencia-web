"""Nombra los colores que se ven arriba, en medio y abajo de una lámina, para que el pintor no los cambie."""
import colorsys,numpy as np
from PIL import Image
def nombre(r,g,b):
    h,l,s=colorsys.rgb_to_hls(r/255,g/255,b/255);h*=360;c=max(r,g,b)-min(r,g,b)
    if l>.93 and c<22:return 'white'
    if l<.09:return 'near black'
    if c<16:return ('light ' if l>.7 else 'dark ' if l<.35 else '')+'grey'
    t='pale ' if l>.8 else 'light ' if l>.68 else 'deep dark ' if l<.24 else 'deep ' if l<.4 else ''
    if h<18 or h>=345:k='pink' if l>.72 else 'red'
    elif h<42:k='peach' if l>.7 else ('brown' if l<.42 or c<80 else 'orange')
    elif h<68:k='cream yellow' if l>.75 else ('olive' if l<.45 else 'golden yellow')
    elif h<165:k='green'
    elif h<214:k="teal blue"
    elif h<235:k='blue'
    elif h<290:k='violet purple'
    else:k='pink' if l>.6 else 'magenta'
    return t+k
def zona(a):
    im=Image.fromarray(a).quantize(5,method=Image.MEDIANCUT);p=im.getpalette();o=[]
    for n,i in sorted(im.getcolors(),reverse=True):
        k=nombre(*p[i*3:i*3+3])
        if n>a.shape[0]*a.shape[1]*.1 and k not in o:o.append(k)
    return ', '.join(o[:3])
def frase(f):
    a=np.asarray(Image.open(f).convert('RGB').resize((120,210)));l=a.mean()
    luz='a dark night-like picture, keep it dark' if l<85 else 'a dim moody picture, keep it dim' if l<125 else 'a bright picture' if l>190 else 'a medium-bright picture'
    return f'Colours of image 1 to keep: top third {zona(a[:70])}; middle third {zona(a[70:140])}; bottom third {zona(a[140:])}. It is {luz}.'
TEXTO='Restyle image 1 as a still from a high-end 3D animated feature film. Keep every single thing exactly where it is: same subject, same background, same sky, same sun or moon, same walls, same time of day, same framing. Only the technique changes: real solid three-dimensional forms, physically based materials, true depth, crisp clean edges, cinematic light. The background is fully painted with the same colours as image 1, never replaced by a grey, white or studio backdrop. {c} No watercolor texture, no paper, no brush strokes, no drips, no signature, no borders. Nothing new is added, no lettering.'
