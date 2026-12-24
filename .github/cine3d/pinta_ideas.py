"""Las ideas de las láminas (ideas/*.txt): [(vídeo, escena, idea, nombre)]. La huella del nombre cambia con la idea: así el móvil no enseña una imagen vieja guardada."""
import glob, hashlib, os
D = os.path.dirname(os.path.abspath(__file__))
def ideas(d=f'{D}/ideas'):
    out = []
    for f in sorted(glob.glob(f'{d}/*.txt')):
        v = None
        for l in open(f, encoding='utf-8'):
            l = l.strip()
            if l.startswith('## '): v, n = l[3:], 0
            elif l and l[0] != '#': out.append((v, n, l, l if l[0] == '@' else f'{v}-{n:02d}-{hashlib.sha1(l.encode()).hexdigest()[:4]}')); n += 1
    return out
