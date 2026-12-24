"""Qué gestos hay ya de cada personaje → avatar/indice.json (lo lee la app). Uso: python indice_avatar.py <carpeta avatar>"""
import json, os, sys
D = sys.argv[1]; O = ['base', 'saluda', 'alegre', 'emocion', 'calma', 'anima', 'piensa', 'camina', 'descansa']
I = {p: [g for g in O if os.path.exists(f'{D}/{p}/{g}.webp')] for p in sorted(os.listdir(D)) if os.path.isdir(f'{D}/{p}')}
json.dump(I, open(f'{D}/indice.json', 'w'), separators=(',', ':')); print(len(I), 'personajes,', sum(map(len, I.values())), 'gestos')
