# Qué hay que pintar: posturas, pasos intermedios de las manos, tumbados vistos desde arriba y sitios. Sin librerías: lo usa también el reparto.
# python lista.py meditacion,yoga,fondos   → cuántas faltan (de las que ya se pueden pintar) según hechas.txt
import os, sys
from lugares import LUGARES
POSE = {'sentado': 'sitting cross-legged, meditating, eyes closed, hands resting in lap', 'sentado-rodillas': 'sitting cross-legged, meditating, eyes closed, hands on knees',
  'sentado-rezo': 'sitting cross-legged, eyes closed, palms pressed together in prayer at chest', 'sentado-pecho': 'sitting cross-legged, eyes closed, both hands resting over the heart',
  'sentado-vientre': 'sitting cross-legged, eyes closed, both hands resting on belly', 'montana': 'standing upright, mountain pose, arms at sides, eyes closed',
  'sentado-arriba': 'sitting cross-legged, eyes closed, arms raised overhead', 'sentado-cuello-izq': 'sitting cross-legged, eyes closed, head tilted to one side, hands in lap', 'sentado-cuello-der': 'sitting cross-legged, eyes closed, head tilted to one side, hands in lap',
  'cuello-izq': 'standing upright, eyes closed, head tilted to one side, arms at sides', 'cuello-der': 'standing upright, eyes closed, head tilted to one side, arms at sides',
  'arbol': 'standing in tree yoga pose, one foot on inner thigh, palms together', 'arbol-arriba': 'standing in tree yoga pose, one foot on inner thigh, arms raised overhead',
  'bebe-feliz': 'lying on back, side view, happy baby yoga pose, holding feet', 'brazos-arriba': 'standing, arms raised overhead, urdhva hastasana', 'cobra': 'cobra yoga pose, side view, chest lifted, legs flat on mat', 'cuadrupedia': 'on hands and knees, tabletop pose, side view',
  'diosa': 'goddess yoga pose, wide squat, arms bent up like cactus, front view', 'esfinge': 'sphinx yoga pose, lying on belly on forearms, side view', 'flexion-adelante': 'standing forward fold, uttanasana, side view, hands to floor, head down',
  'gato': 'cat yoga pose, on hands and knees, rounded back, head down, side view', 'guerrero1': 'warrior one yoga pose, lunge, arms raised overhead', 'guerrero2': 'warrior two yoga pose, arms extended sideways', 'guerrero3': 'warrior three yoga pose, balancing on one leg, side view, body horizontal, arms forward',
  'lateral': 'standing side bend, one arm overhead', 'mariposa': 'sitting butterfly pose, soles of feet together, hands on ankles, front view', 'media-flexion': 'standing half forward bend, flat back horizontal, side view, hands on shins', 'nino': 'child pose, kneeling folded forward, forehead on mat, arms forward, side view',
  'perro': 'downward facing dog yoga pose, side view', 'plancha': 'forearm plank, side view', 'plancha-alta': 'high plank pose, straight arms, side view', 'pliegue-ancho': 'wide legged standing forward fold, front view, head down, hands on floor',
  'puente': 'bridge yoga pose, lying on back, hips lifted, feet on floor, side view', 'rodillas-pecho': 'lying on back, hugging knees to chest, side view', 'sentado-pliegue': 'seated forward bend, legs straight, side view, hands on legs',
  'silla': 'chair yoga pose, knees bent, arms raised, side view', 'torsion-sentada': 'sitting cross-legged, gentle spinal twist, front view', 'torsion-tumbado': 'lying on back, supine spinal twist, both knees to one side, top view', 'triangulo': 'triangle yoga pose, one hand to ankle, other arm up',
  'vaca': 'cow yoga pose, on hands and knees, arched back, looking up, side view', 'zancada-arriba': 'crescent lunge yoga pose, arms raised overhead, side view', 'zancada-baja': 'low lunge yoga pose, back knee on mat, hands on front knee, side view'}
MANOS = ['sentado-rezo', 'sentado-rodillas', 'sentado-vientre', 'sentado-pecho', 'sentado-arriba', 'sentado-cuello-izq', 'sentado-cuello-der']
CLAVES = dict(meditacion=['sentado', *MANOS, 'montana'], mindfulness=['sentado', *MANOS, 'montana'], yoga=list(POSE))
LETRA = dict(meditacion='m', mindfulness='n', yoga='y'); TUMBADO = ('tumbado', 'tumbado-vientre')
HECHAS = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set()
def items(que):
    """[(nombre, tipo, sección, profesor, postura, dato)] de lo que falta y ya se puede pintar (un paso necesita antes sus dos posturas)."""
    out = []
    for sec in que.split(','):
        for q in LUGARES:
            if sec == 'fondos': out += [(f'fondo_{q}_{l}_{v}', 'fondo', sec, q, l, v) for l in LUGARES[q] for v in 'ab']; continue
            out += [(f'{sec}_{q}_{n}', 'fig', sec, q, n, 0) for n in CLAVES[sec]]
            out += [(f'{sec}_{q}_{n}_{l}', 'tum', sec, q, n, l) for l in LUGARES[q] if l[0] == LETRA[sec] for n in TUMBADO]
            out += [(f'{sec}_{q}_sentado__{n}_{t}', 'paso', sec, q, n, t) for n in MANOS for t in (25, 50, 75) if (sec != 'yoga' or n in ('sentado-rezo', 'sentado-arriba')) and {f'{sec}_{q}_sentado', f'{sec}_{q}_{n}'} <= HECHAS]
    return [x for x in out if x[0] not in HECHAS]
if __name__ == '__main__': print(len(items(sys.argv[1])))
