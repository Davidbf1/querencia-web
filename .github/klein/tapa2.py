"""tapa2.py <entrada> <salida> <x0,y0,escala del zoom> "polígono en el zoom" "puntos de sombra en el zoom": como quita.py, pero con las coordenadas de la ampliación."""
import sys, cv2; sys.path.insert(0,'/home/user/klein'); from quita import tapa
x0,y0,e=map(float,sys.argv[3].split(',')); z=lambda s:[[int(round(float(p.split(',')[0])/e+x0)),int(round(float(p.split(',')[1])/e+y0))] for p in s.split()]
cv2.imwrite(sys.argv[2],tapa(cv2.imread(sys.argv[1]),z(sys.argv[4]),z(sys.argv[5])),[cv2.IMWRITE_WEBP_QUALITY,97])
