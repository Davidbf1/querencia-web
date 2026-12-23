"""poses.py: de cada base aprobada (ref/ok/<grupo>.webp) saca la lista de posturas, un solo gesto por imagen. Escribe listas/poses.json.
Las manos nunca se tapan entre sí (superpuestas se funden): una en el pecho y otra en el vientre.
Uso: python3 poses.py [grupo …]   (sin grupos, todos los de ref/ok)"""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__))
S = "Same picture, same person, same face, same clothes, same place, same camera and same light. The crossed legs, the trousers and the two shoes stay exactly the same. {} The person has exactly two arms and two hands, with five natural fingers on each hand. 3D animated feature film still, highly detailed."
C = "Only the head changes: it leans sideways, the ear toward the shoulder on the {} of the picture, eyes closed, face still to the camera. Both arms and both hands stay exactly where they are, resting on the knees."
L = "Both arms have left the knees: the knees are empty, with nothing resting on them. "   # sin esto a veces deja las manos viejas en las rodillas y salen cuatro brazos
P = {
 'rezo': "Only the arms change: both hands are joined palm to palm in front of the chest, fingers together pointing up, elbows relaxed at the sides.",
 'pecho': L + "Only the arms change: one hand rests flat on the upper chest and the other hand rests flat on the belly, far apart, one above and one below, so each hand is seen whole and separate against the clothes, elbows relaxed at the sides.",
 'vientre': L + "Only the arms change: both hands rest flat on the belly, side by side, elbows relaxed at the sides.",
 'arriba': L + "Only the arms change: both arms are stretched straight up above the head, palms facing each other, fingers together, shoulders relaxed.",
 'cuello-izq': C.format('left'), 'cuello-der': C.format('right')}
NUEVAS = ('pecho', 'vientre', 'arriba')   # cambió la orden: semillas 3 y 4
G = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(f'{A}/ref/ok'))
J = [dict(n=f'{g}_{k}-{s + 2 * (k in NUEVAS)}', texto=S.format(v), ref=[f'.github/klein/ref/ok/{g}.webp'], w=1024, h=1024, lado=1024, sem=s) for s in (1, 2) for k, v in P.items() for g in G]
json.dump(J, open(f'{A}/listas/poses.json', 'w'), indent=0); print(len(J), 'imágenes de', len(G), 'grupos')
