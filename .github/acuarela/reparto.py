# Qué escenario toca a cada clip. Devuelve (estilo, archivo de entrada, archivo de salida, escena) para todo el trabajo.
import json,os,re,zlib
A=os.path.dirname(os.path.abspath(__file__));V=os.path.join(A,'../../videos')
PROF=['lia','awa','kofi','hugo','wei','freya']
def grupo(n):
    """Sitio de un ejercicio según el material que pide: máquinas con máquinas, barras con barras, y lo de casa, en casa."""
    for g,p in (('casa',r'botella|garrafa|mochila|silla|toalla|mesa|puerta|escalon-'),
        ('parque',r'dominada|colgado|paralelas|remo-invertido$|^fondos$|muscle|caminando|salto$'),
        ('suelo',r'^elev-piernas$'),('funcional',r'banda'),
        ('maquinas',r'polea|maquina|jalon|prensa|pec-deck|smith|hack|ext-cuad|curl-fem|curl-femoral|cruce|remo-sentado|woodchopper|face-pull$|romano|hiperextension|scott'),
        ('barra',r'barra|pendlay|press-banca|press-de-banca|press-inclinado$|press-declinado|press-frances$|press-cerrado$|jm-press|peso-muerto$|peso-muerto-convencional|peso-muerto-rumano$|push-press$|remo-en-t|remo-menton|encogimientos$|predicador$|pullover$|disco'),
        ('mancuernas',r'mancuerna|arnold|curl|elev-|elevaciones|aperturas|pajaros|press-hombro|goblet|patada-triceps|ext-cabeza|zottman|remo$|triceps|y-raise|sumo'),
        ('funcional',r'banda|suspension|balon|rueda|cajon|step-up|russian|lastre|pallof|rot-externa|rotacion|escaladores|burpee|palmada|zancada|tijera')):
        if re.search(p,n):return g
    return 'suelo'
def trabajo():
    esc=json.load(open(A+'/escenas.json'));o=[]
    med=json.load(open(A+'/clips-meditacion.json'))
    for i,p in enumerate(PROF):
        d=V if p=='lia' else f'{V}/{p}'
        for f in sorted(os.listdir(d)):
            if not f.endswith('.mp4') or f=='explica-habla.mp4':continue
            n=f[:-4]
            if n.startswith('gym-'):
                v=esc['gim'][grupo(n[4:])];o.append(('gym',f'{d}/{f}',f'base/{p}/{f}',v[(zlib.crc32(n.encode())+i)%len(v)]))
            else:
                for k,s in enumerate(esc['yoga'][p]):o.append(('calma',f'{d}/{f}',f'{["base","y2","y3"][k]}/{p}/{f}',s))
                if n in med:
                    for c in 'mn':
                        for k in range(6):o.append(('calma',f'{d}/{f}',f'{c}{k+1}/{p}/{f}',esc[c][(k+i)%6]))
    return o
