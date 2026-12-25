"""Posturas de yoga y ejercicios con los profesores 3D, para la app (querencia-videos/posturas).
La postura sale del vídeo plano antiguo (rama guias-postura: solo se usa de guía, nunca se publica) y la persona, la ropa y el sitio, de su base (rama posturas-base).
python posturas.py bases    → listas/posturas-base.json   (cada profesor de pie en su sala de yoga, en su gimnasio y en su rincón de casa)
python posturas.py yoga|gym → listas/posturas-<yoga|gym>.json"""
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f'{D}/../profes'); import gym
QUIEN = dict(lia='woman with brown hair tied in a bun', awa='woman with a big curly black afro', wei='man with short black hair', hugo='man with short blond hair', kofi='broad-shouldered man with very short black hair and trimmed beard', freya='woman with long red hair tied in a ponytail')
ROPA_Y = dict(lia='a coral short-sleeve t-shirt and long grey leggings', awa='a turquoise short-sleeve t-shirt and long dark purple leggings', wei='a white short-sleeve t-shirt and long charcoal joggers', hugo='a navy blue short-sleeve t-shirt and long light grey joggers', kofi='an olive green short-sleeve t-shirt and long beige joggers', freya='a lilac short-sleeve t-shirt and long dark green leggings')
SALA = dict(lia='a wooden terrace over a calm lake, plants, soft morning light', awa='a warm studio with terracotta walls and a big arched window, golden light', wei='a quiet Japanese room with paper screens open to a moss garden', hugo='a cozy studio with wooden beams and snowy mountains behind a big window', kofi='a wooden deck facing the sea at sunrise', freya='a glass greenhouse full of ferns, soft daylight')
MATE = dict(lia='lilac', awa='mustard', wei='grey', hugo='blue', kofi='terracotta', freya='green')
FIN = 'Exactly two arms and two legs, natural hands with five fingers, natural skin tone. Full body in frame, one person only, no jewelry, cinematic soft light, highly detailed 3D animated feature film still, no text.'
def ropa_g(q): return gym.ROPA[q].replace(' t-shirt', ' short-sleeve t-shirt')
def bases():
    J = []
    for q in QUIEN:
        for k, ropa, sitio in (('yoga', f'{ROPA_Y[q]}, barefoot, standing on a {MATE[q]} yoga mat', SALA[q]), ('gym', f'{ropa_g(q)}, sneakers, standing on the floor', gym.LUGARES[q][0]), ('casa', f'{ropa_g(q)}, sneakers, standing on an exercise mat', gym.LUGARES[q][1])):
            for s in (1, 2): J.append(dict(n=f'{q}-{k}-{s}', ref=[f'guias-postura/cara-{q}.webp'], w=768, h=768, lado=640, sem=s, cal=94, texto=f'Full body view of the {QUIEN[q]} of the image, same face, same hair, standing upright and facing the camera, arms relaxed at the sides, wearing {ropa}, in {sitio}. Wide shot from head to feet, eye level. {FIN}'))
    return J
if __name__ == '__main__':
    que = sys.argv[1]; J = dict(bases=bases)[que]() if que == 'bases' else __import__('posturas_lista').lista(que)
    f = f'{D}/listas/posturas-{"base" if que == "bases" else que}.json'; json.dump(J, open(f, 'w'), ensure_ascii=False, indent=0); print(len(J), f)
