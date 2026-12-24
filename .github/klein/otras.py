"""otras.py: tumbado y de pie, para las meditaciones de cama y las que se hacen en pie. Sale de la misma base aprobada: misma persona, ropa, sitio y luz.
Escribe listas/otras.json. Uso: python3 otras.py [grupo …]"""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__))
I = "Same person, same face, same hair, same clothes, same low cloth shoes, same place, same rug, same light and same camera height. "
F = " The person has exactly two arms, two hands with five natural fingers each, two legs and two shoes. 3D animated feature film still, everything in sharp focus, highly detailed."
P = {
 'tumbado': "Now the person is lying down on the back on the rug, seen from the side: the head on the left of the picture resting on a small flat cushion, the face up with closed eyes, the body straight and horizontal, the two legs stretched out side by side toward the right of the picture, the shoes pointing up. The near arm rests on the rug along the body with the open hand palm up. The whole body fits in the picture, from the hair to the shoes, with some floor visible in front.",
 'montana': "Now the person is standing upright in the middle of the same place, facing the camera, the two feet flat on the rug and hip-width apart, the legs straight, both arms hanging relaxed at the sides with open hands beside the thighs, shoulders low, eyes closed, calm face. The whole body fits in the picture, from the hair to the shoes, with some floor visible in front."}
G = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(f'{A}/ref/ok') if f.startswith('m1'))
J = [dict(n=f'{g}_{k}-{s}', texto=I + v + F, ref=[f'.github/klein/ref/ok/{g}.webp'], w=1024, h=1024, lado=1024, sem=s) for s in (1, 2, 3) for k, v in P.items() for g in G]
json.dump(J, open(f'{A}/listas/otras.json', 'w'), indent=0); print(len(J), 'imágenes de', len(G), 'grupos')
