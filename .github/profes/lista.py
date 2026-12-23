# Qué hay que pintar, por grupos: un profesor en uno de sus sitios. Primero la imagen de referencia (sentado) y después todo lo demás «mirándola»:
# así la cara, la ropa y el escenario son los mismos en toda la clase. Sin librerías: lo usa también el reparto.
# python lista.py meditacion,mindfulness,yoga   → cuántas imágenes faltan según hechas.txt
import json, os, sys
from lugares import LUGARES
POSE = {'sentado': 'sitting cross-legged, eyes closed, hands resting in lap', 'sentado-rodillas': 'sitting cross-legged, eyes closed, hands on knees',
  'sentado-rezo': 'sitting cross-legged, eyes closed, palms pressed together in prayer at chest', 'sentado-pecho': 'sitting cross-legged, eyes closed, both hands resting over the heart',
  'sentado-vientre': 'sitting cross-legged, eyes closed, both hands resting on belly', 'montana': 'standing upright, mountain pose, arms at sides, eyes closed',
  'sentado-arriba': 'sitting cross-legged, eyes closed, arms raised overhead', 'sentado-cuello-izq': 'sitting cross-legged, eyes closed, head tilted sideways, hands in lap', 'sentado-cuello-der': 'sitting cross-legged, eyes closed, head tilted sideways, hands in lap',
  'cuello-izq': 'standing upright, eyes closed, head tilted sideways, arms at sides', 'cuello-der': 'standing upright, eyes closed, head tilted sideways, arms at sides',
  'arbol': 'standing in tree yoga pose, one foot on inner thigh, palms together', 'arbol-arriba': 'standing in tree yoga pose, one foot on inner thigh, arms raised overhead',
  'bebe-feliz': 'lying on back, side view, happy baby yoga pose, holding feet', 'brazos-arriba': 'standing, arms raised overhead, urdhva hastasana', 'cobra': 'cobra yoga pose, side view, chest lifted, legs flat on mat', 'cuadrupedia': 'on hands and knees, tabletop pose, side view',
  'diosa': 'goddess yoga pose, wide squat, arms bent up like cactus, front view', 'esfinge': 'sphinx yoga pose, lying on belly on forearms, side view', 'flexion-adelante': 'standing forward fold, uttanasana, side view, hands to floor, head down',
  'gato': 'cat yoga pose, on hands and knees, rounded back, head down, side view', 'guerrero1': 'warrior one yoga pose, side view, front knee bent, back leg straight, arms raised overhead', 'guerrero2': 'warrior two yoga pose, arms extended sideways', 'guerrero3': 'warrior three yoga pose, balancing on one leg, side view, body horizontal, arms forward',
  'lateral': 'standing side bend, one arm overhead', 'mariposa': 'sitting butterfly pose, soles of feet together, hands holding feet, front view', 'media-flexion': 'standing half forward bend, flat back horizontal, side view, fingertips touching the floor', 'nino': 'child pose, kneeling folded forward, forehead on mat, arms forward, side view',
  'perro': 'downward facing dog yoga pose, side view', 'plancha': 'forearm plank, side view', 'plancha-alta': 'high plank pose, straight arms, side view', 'pliegue-ancho': 'wide legged standing forward fold, front view, head down, hands on floor',
  'puente': 'bridge yoga pose, lying on back, hips lifted, feet on floor, side view', 'rodillas-pecho': 'lying on back, hugging knees to chest, side view', 'sentado-pliegue': 'seated forward bend, legs straight, side view, hands on legs',
  'silla': 'chair yoga pose, knees bent, arms raised, side view', 'torsion-sentada': 'sitting cross-legged, gentle spinal twist, one hand on opposite knee, other hand on the floor behind, front view', 'torsion-tumbado': 'lying on back, supine spinal twist, both knees to one side, top view', 'triangulo': 'triangle yoga pose, one hand to ankle, other arm up',
  'vaca': 'cow yoga pose, on hands and knees, arched back, looking up, side view', 'zancada-arriba': 'crescent lunge yoga pose, arms raised overhead, side view', 'zancada-baja': 'low lunge yoga pose, back knee on mat, hands on front knee, side view'}
MANOS = ['sentado-rezo', 'sentado-rodillas', 'sentado-vientre', 'sentado-pecho', 'sentado-arriba', 'sentado-cuello-izq', 'sentado-cuello-der']
ESPEJO = ['guerrero1~', 'guerrero2~', 'guerrero3~', 'torsion-sentada~', 'triangulo~', 'arbol~', 'arbol-arriba~', 'zancada-baja~', 'zancada-arriba~', 'lateral~']
CLAVES = dict(meditacion=[*MANOS, 'montana'], mindfulness=[*MANOS, 'montana'], yoga=[n for n in POSE if n not in ('sentado', 'torsion-tumbado')] + ESPEJO)
# Cambios de postura con pasos intermedios pintados (los más frecuentes); los demás se funden sobre el mismo escenario.
_SENT = [('sentado', n) for n in ('sentado-cuello-izq', 'sentado-cuello-der', 'sentado-rezo', 'sentado-vientre', 'sentado-pecho', 'sentado-arriba', 'montana')] + [('sentado-rezo', 'sentado-vientre'), ('sentado-cuello-izq', 'sentado-cuello-der'), ('tumbado', 'tumbado-vientre'), ('tumbado', 'sentado'), ('tumbado', 'montana'), ('montana', 'sentado-rezo')]   # los cambios que de verdad salen en las 126 meditaciones
PASOS = dict(meditacion=_SENT, mindfulness=_SENT,
  yoga=[('vaca', 'gato'), ('montana', 'brazos-arriba'), ('flexion-adelante', 'media-flexion'), ('plancha-alta', 'cobra'), ('cobra', 'perro'), ('gato', 'nino'), ('sentado', 'sentado-rezo'), ('sentado', 'sentado-arriba')])
LETRA = dict(meditacion='m', mindfulness='n', yoga='y'); HECHAS = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set()
APROBADOS = None if os.environ.get('TODOS') else set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'semillas.json'))))   # solo los sitios cuya primera imagen ya se eligió a ojo
def grupos(que):
    """[(sección, profesor, sitio, [(nombre, tipo, postura, postura2, tanto)])] con lo que falta de cada grupo."""
    out = []
    for sec in que.split(','):
        for q in LUGARES:
            for l in LUGARES[q]:
                if l[0] != LETRA[sec] or (APROBADOS is not None and f'{l}_{q}' not in APROBADOS): continue
                b = f'{l}_{q}_'; x = [(b + 'sentado', 'ref', 'sentado', '', 0)] + [(b + n, 'fig', n, '', 0) for n in CLAVES[sec]] + [(b + f'{a}__{c}_{t}', 'paso', a, c, t) for a, c in PASOS[sec] for t in (25, 50, 75)] + [(b + n, 'tum', n, '', 0) for n in ('tumbado', 'tumbado-vientre', *(['torsion-tumbado', 'torsion-tumbado~'] if sec == 'yoga' else []))]
                x = [y for y in x if y[0] not in HECHAS]
                if x: out.append((sec, q, l, x))
    return out
if __name__ == '__main__': print(sum(len(g[3]) for g in grupos(sys.argv[1])))
