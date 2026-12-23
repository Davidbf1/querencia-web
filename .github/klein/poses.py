"""poses.py: de cada base aprobada (ref/ok/<grupo>.webp) saca la lista de posturas, un solo gesto por imagen. Escribe listas/poses.json.
Las manos nunca se tapan entre sí (superpuestas se funden): una en el pecho y otra en el vientre.
Uso: python3 poses.py [grupo …]   (sin grupos, todos los de ref/ok)"""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__))
S = "Same picture, same person, same face, same clothes, same place, same camera and same light. The crossed legs, the trousers and the two shoes stay exactly the same. {} The person has exactly two arms and two hands, with five natural fingers on each hand. 3D animated feature film still, highly detailed."
C = "Only the head changes: it leans sideways, the ear toward the shoulder on the {} of the picture, eyes closed, face still to the camera. Both arms and both hands stay exactly where they are, resting on the knees."
L = "Both arms have left the knees: the knees are empty, with nothing resting on them. "   # sin esto a veces deja las manos viejas en las rodillas y salen cuatro brazos
CORDON = ('m1_awa', 'm2_awa', 'm2_hugo', 'm2_wei')   # los que ya llevan un cordón fino en la muñeca; a los demás el pintor les ponía reloj o anillo de la nada
M = '{M}'
P = {
 'rezo': "Only the arms change: both hands are joined palm to palm in front of the chest, fingers together pointing up, elbows relaxed at the sides.",
 'pecho': L + "Only the arms change: one hand rests flat high on the chest, just under the collarbone, and the other hand rests flat low on the belly, at the height of the waist, far apart, one above and one below, with a wide area of the shirt visible between them, so each hand is seen whole and separate against the clothes, elbows relaxed at the sides. " + M,
 'vientre': L + "Only the arms change: each hand rests flat on its own side of the belly, the left one on the left and the right one on the right, and the fingertips of the two hands do not reach each other: a strip of shirt as wide as a palm is visible between them. Elbows relaxed at the sides. " + M,
 'arriba': L + "Only the arms change: both arms are stretched straight up above the head, palms facing each other, fingers together, shoulders relaxed.",
 'cuello-izq': C.format('left'), 'cuello-der': C.format('right')}
VUELTA = {'arriba': 2, 'pecho': 4, 'vientre': 4}   # cambió la orden: se suma a la semilla en el nombre
G = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(f'{A}/ref/ok'))
J = [dict(n=f'{g}_{k}-{s + VUELTA.get(k, 0)}', texto=S.format(v).replace(M, 'Each wrist keeps the same thin plain dark cord as before and the fingers are bare.' if g in CORDON else 'The wrists and the fingers are bare, just skin and the end of the sleeve.'), ref=[f'.github/klein/ref/ok/{g}.webp'], w=1024, h=1024, lado=1024, sem=s) for s in (1, 2) for k, v in P.items() for g in G]
json.dump(J, open(f'{A}/listas/poses.json', 'w'), indent=0); print(len(J), 'imágenes de', len(G), 'grupos')
