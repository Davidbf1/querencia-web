"""Listas de posturas (yoga) y ejercicios (gym) para posturas.py: la postura, de su guía plana ya limpia (sin trenza y con la barra recta: guia.py y barra.py); la persona, la ropa y el sitio, de su base."""
import os, re
from posturas import QUIEN, FIN, ROPA_Y, SALA, MATE, ropa_g
import gym
ELIGE = {'wei-gym': 2}                                                                 # '<profe>-<yoga|gym|casa>': semilla elegida al mirar las bases; si no, la 1
YOGA = {
 'arbol-arriba': 'tree pose, standing on one straight leg, the other knee open to the side with its foot pressed against the inner side of the standing leg, only one foot on the mat, both arms raised overhead', 'arbol': 'tree pose, standing on one straight leg, the other knee open to the side with its foot pressed against the inner side of the standing leg, only one foot on the mat, palms together at the chest',
 'bebe-feliz': 'happy baby pose, lying on the back, knees bent wide, hands holding the feet', 'brazos-arriba': 'standing upright, both arms raised straight overhead', 'cobra': 'cobra pose, lying face down, chest lifted, hands on the mat',
 'cuadrupedia': 'on hands and knees, flat back', 'cuello-der': 'standing upright, facing the camera, head tilted sideways, the ear almost touching the shoulder on the right side of the picture, face still looking at the camera, arms at the sides', 'cuello-izq': 'standing upright, facing the camera, head tilted sideways, the ear almost touching the shoulder on the left side of the picture, face still looking at the camera, arms at the sides',
 'diosa': 'goddess pose, legs wide apart, knees bent, thighs low, open hands with all five fingers together', 'esfinge': 'sphinx pose, lying face down, chest lifted, forearms on the mat', 'flexion-adelante': 'standing forward fold, legs straight, torso hanging down over the legs, hands near the feet',
 'gato': 'cat pose, on hands and knees, back rounded up, head down', 'guerrero1': 'warrior one, front knee bent, back leg straight, both arms raised overhead', 'guerrero2': 'warrior two, front knee bent, back leg straight, arms stretched out horizontally to both sides',
 'guerrero3': 'warrior three, balancing on one straight leg, torso and the other leg stretched out horizontally', 'lateral': 'standing side bend, one arm arching over the head', 'mariposa': 'butterfly pose, sitting, soles of the feet together, knees open, hands on the feet',
 'media-flexion': 'standing half forward fold, flat horizontal back, legs straight', 'montana': 'mountain pose, standing upright, arms relaxed at the sides', 'nino': "child's pose, kneeling and folded forward over the thighs, forehead on the mat, arms stretched forward",
 'perro': 'downward facing dog, hands and feet on the mat, hips high, body like an upside down V', 'plancha-alta': 'high plank, straight arms, body in one straight line', 'plancha': 'plank, body in one straight line', 'pliegue-ancho': 'wide legged standing forward fold, legs wide apart, hands on the mat',
 'puente': 'bridge pose, lying on the back, knees bent, feet flat on the mat, hips lifted', 'rodillas-pecho': 'lying on the back, hugging both knees to the chest', 'sentado-arriba': 'sitting cross-legged, both arms raised overhead',
 'sentado-cuello-der': 'sitting cross-legged, facing the camera, head tilted sideways, the ear almost touching the shoulder on the right side of the picture, face still looking at the camera', 'sentado-cuello-izq': 'sitting cross-legged, facing the camera, head tilted sideways, the ear almost touching the shoulder on the left side of the picture, face still looking at the camera', 'sentado-pecho': 'sitting cross-legged, both hands flat on the chest',
 'sentado-pliegue': 'seated forward fold, legs stretched out together, torso folded over the legs, hands to the feet', 'sentado-rezo': 'sitting cross-legged, palms together at the chest', 'sentado-rodillas': 'sitting cross-legged, hands resting on the knees',
 'sentado-vientre': 'sitting cross-legged, both hands resting on the belly', 'sentado': 'sitting cross-legged, hands resting on the lap', 'silla': 'chair pose, knees bent, hips back, arms raised', 'torsion-sentada': 'seated spinal twist, one knee up, torso turned',
 'torsion-tumbado': 'lying on the back, both knees dropped to one side, arms open', 'triangulo': 'triangle pose, legs wide and straight, torso tilted sideways, one hand to the ankle, the other arm pointing up', 'tumbado-vientre': 'lying flat on the back, legs straight, both hands on the belly',
 'tumbado': 'lying flat on the back, legs straight, arms relaxed at the sides', 'vaca': 'cow pose, on hands and knees, belly low, chest and head lifted', 'zancada-arriba': 'low lunge, back knee on the mat, both arms raised overhead', 'zancada-baja': 'low lunge, back knee on the mat, hands on both sides of the front foot'}
BARRA = ' The barbell is one single perfectly straight rigid steel bar with one identical round black weight plate at each end, centered on the hands, both hands wrapped firmly around the bar.'
def _t(q, que, ropa, sitio, extra=''):
    return (f'Turn the flat illustration of image 1 into a 3D animated feature film still. Keep exactly the same body pose, the same position of arms and legs, the same side and the same framing as image 1: {que}.{extra} '
            f'The person is the {QUIEN[q]} of image 2, same face, same hair, same body, wearing the same clothes as in image 2: {ropa}, in the same place as image 2: {sitio}. {FIN}')
# ejercicios sin guía plana: la de otro igual, o solo la base y las palabras
OTRA = {'sentadilla-con-mancuerna': 'goblet'}
SUELTA = {'marcha-rapida-o-bici-estatica': 'marching briskly in place, one knee lifted high, arms swinging, side view', 'saltos-de-tijera': 'doing a jumping jack, legs wide apart, both arms raised overhead in a V, front view',
          'press-de-hombros': 'standing upright, pressing one dumbbell in each hand overhead, arms almost straight, front view', 'curl-de-biceps': 'standing upright, one dumbbell in each hand, both elbows bent, dumbbells at shoulder height, front view'}
# de pie y con barra: de frente, con la barra horizontal de lado a lado. De perfil, el pintor dobla la barra al girar el cuerpo (25-dic).
_B = 'one long barbell held perfectly horizontal and level, from the left side of the picture to the right side'
FRENTE = {'curl-con-barra-recta': f'standing upright facing the camera, elbows close to the waist, forearms raised in front of the body, {_B}, at chest height, underhand grip, palms facing up',
 'curl-21': f'standing upright facing the camera, elbows close to the waist, forearms bent at a right angle, {_B}, at belly height, underhand grip, palms facing up',
 'curl-con-agarre-inverso': f'standing upright facing the camera, elbows close to the waist, forearms raised in front of the body, {_B}, at chest height, overhand grip, knuckles facing up',
 'encogimientos-con-barra': f'standing upright facing the camera, both arms hanging straight down, {_B}, in front of the thighs, shoulders shrugged up towards the ears',
 'press-militar-con-barra': f'standing upright facing the camera, both arms straight up, {_B}, high above the head',
 'remo-al-menton-con-barra': f'standing upright facing the camera, {_B}, just under the chin, hands close together with an overhand grip, both elbows raised high and wide to the sides',
 'peso-muerto': f'standing upright facing the camera, both arms hanging straight down, {_B}, in front of the thighs',
 'peso-muerto-convencional': f'facing the camera in the starting position of a deadlift, knees bent, hips low and back, chest up, both arms straight down between the open knees, {_B}, just above the floor in front of the shins',
 'sentadilla-con-barra': f'facing the camera in a deep squat, knees strongly bent, hips low, thighs parallel to the floor, {_B}, resting across the upper back behind the neck, both hands holding the bar at the sides of the shoulders',
 'sentadilla-frontal-con-barra': f'facing the camera in a deep squat, knees strongly bent, hips low, thighs parallel to the floor, {_B}, resting on the front of the shoulders under the chin, elbows lifted high to the front, hands holding the bar next to the shoulders'}
SUELTA |= FRENTE
def _s(q, que, ropa, sitio, extra=''): return f'The {QUIEN[q]} of the image, same face, same hair, same body, same clothes ({ropa}) and same place ({sitio}), now {que}.{extra} Wide shot from head to feet, eye level. {FIN}'
def lista(que):
    J = []; base = lambda k: f'posturas-base/{k}-{ELIGE.get(k, 1)}.webp'
    if que == 'yoga':
        for q in QUIEN:
            for f, t in YOGA.items(): J.append(dict(n=f'{q}__quieta-{f}', ref=[f'guias-postura/quieta-{f}.webp', base(f'{q}-yoga')], w=768, h=768, lado=512, sem=1, cal=92, texto=_t(q, t, f'{ROPA_Y[q]}, barefoot, on a {MATE[q]} yoga mat', SALA[q])))
    else:
        for k, q in gym.reparte().items():
            _, d, l = gym.EJ[k]; d = re.sub(r',? ?(seen )?(side|front|back|three quarter|3/4) view', '', d).strip(' ,')
            barra = bool(re.search(r'barbell|curl bar', d))
            for sem in (1, 2, 3, 4) if barra else (1,): J.append(dict(n=f'{q}__gym-{k}' + (f'_s{sem}' if sem > 1 else ''), ref=([] if k in SUELTA else [f'guias-postura/gym-{OTRA.get(k, k)}.webp']) + [base(f'{q}-{l}')], w=768, h=768, lado=512, sem=sem, cal=92, texto=_s(q, SUELTA[k], f'{ropa_g(q)}, sneakers', gym.LUGARES[q][0 if l == 'gym' else 1], BARRA if barra else '') if k in SUELTA else _t(q, d, f'{ropa_g(q)}, sneakers', gym.LUGARES[q][0 if l == 'gym' else 1], BARRA if barra else '')))
    return J
