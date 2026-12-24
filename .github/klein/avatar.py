"""Los personajes de la app, en cine de animación y de cuerpo entero, cada uno con sus gestos (listas/avatar.json). Se eligen para el camino de la persona.
python avatar.py    → 42 personajes × (1 base + 8 gestos). Los gestos se pintan a partir de la base (rama avatar), así siempre es la misma persona.
Fondo liso para recortar. Nadie habla: solo gesticulan."""
import json, os
D = os.path.dirname(os.path.abspath(__file__))
# id: (quién es, ropa). Manos y piernas siempre a la vista; zapatilla baja y cerrada, con un poco de tobillo; ropa cómoda y tapada.
P = {
 'luna': ('a young woman with fair skin, long straight brown hair and brown eyes', 'a lilac high-neck jumper, white trousers and lilac sneakers'),
 'sol': ('a young androgynous person with warm light-brown skin, short dark hair and dark eyes', 'a sea-green T-shirt with long sleeves, beige trousers and white sneakers'),
 'alex': ('a young man with very fair skin, copper-red quiff hair and blue eyes', 'a peach hoodie, navy trousers and white sneakers'),
 'mara': ('a young Latin American woman with cinnamon skin, two long black braids and dark eyes', 'a raspberry-pink high-neck jumper, blue jeans and white sneakers'),
 'noa': ('a young woman with olive light-brown skin of a natural rosy tone, dark brown hair in two small buns tied with orange ribbons, and brown eyes', 'a sky-blue jumper, orange trousers and white sneakers'),
 'aitana': ('a young woman with very fair skin with freckles, wavy copper hair and green eyes', 'a forest-green shirt, cream trousers and brown sneakers'),
 'zoe': ('a young woman with fair skin, a violet bob haircut and dark violet eyes', 'a mustard-yellow high-neck jumper, dark purple trousers and yellow sneakers'),
 'nuria': ('a young woman with olive light-brown skin of a natural rosy tone, black hair in a high bun, round glasses and brown eyes', 'a white shirt, raspberry-pink trousers and white sneakers'),
 'awa': ('the woman of the reference picture, a young Black woman with a cloud-shaped afro', 'a mustard-yellow long-sleeved top, terracotta trousers and white sneakers'),
 'irene': ('a young woman with very fair skin, long platinum-blonde hair and light blue eyes', 'a blue jacket over a white T-shirt, light grey trousers and blue sneakers'),
 'lucia': ('a young woman with light-brown skin, brown hair swept to one side, thick-framed glasses and brown eyes', 'a coral jumper, teal trousers and white sneakers'),
 'yara': ('a young Indigenous Latin American woman with brown skin, very long straight black hair and dark eyes', 'a jade-green hoodie, sand trousers and green sneakers'),
 'carmen': ('a woman in her sixties with fair skin with soft wrinkles, a silver-grey bob haircut, square glasses and grey-blue eyes', 'a dusty-rose shirt, navy trousers and burgundy sneakers'),
 'sana': ('a young woman with dark brown skin, long curly dark-brown hair, round glasses and dark eyes', 'a raspberry-pink high-neck jumper, mustard trousers and white sneakers'),
 'leo': ('a man in his thirties with fair skin, a brown quiff, a short brown beard and brown eyes', 'a royal-blue shirt with long sleeves buttoned at the wrists, beige trousers and brown sneakers'),
 'hugo': ('the man of the reference picture, a young man with very fair skin and short blond hair', 'a green long-sleeved T-shirt, navy trousers and white sneakers'),
 'omar': ('a man in his thirties with brown skin, short curly black hair, a black beard and dark eyes', 'an amber hoodie, dark-green trousers and white sneakers'),
 'kofi': ('the man of the reference picture, a Black man with a shaved head and a trimmed beard', 'a coral high-neck jumper, dark-blue trousers and white sneakers'),
 'marc': ('a young man with fair skin, spiky blue hair and blue eyes', 'a raspberry-pink high-neck jumper, black trousers and white sneakers'),
 'iker': ('a young man with olive light-brown skin of a natural rosy tone, short dark-brown hair, round glasses and brown eyes', 'a violet long-sleeved T-shirt, sand trousers and white sneakers'),
 'dani': ('a young man with cinnamon skin, dark-brown curls, square glasses, a thin moustache and dark eyes', 'a mint-green shirt with long sleeves buttoned at the wrists, brown trousers and white sneakers'),
 'pablo': ('a man in his sixties with light-brown skin, a bald head, a grey beard, square glasses and brown eyes', 'a slate-blue jacket over a white T-shirt, grey trousers and navy sneakers'),
 'teo': ('a man in his twenties with light-brown skin, a black quiff, a small goatee and dark eyes', 'an amber jacket over a white T-shirt, blue jeans and white sneakers'),
 'rio': ('a young androgynous person with olive light-brown skin of a natural rosy tone, spiky pink hair, thick-framed glasses and dark eyes', 'a turquoise hoodie, lilac trousers and white sneakers'),
 'mei': ('a young East Asian woman with a straight black bob haircut and dark eyes', 'a coral-red jumper, cream trousers and red sneakers'),
 'sakura': ('a young Japanese woman with long black hair parted on one side and dark eyes', 'a soft-pink shirt, burgundy trousers and white sneakers'),
 'priya': ('a young Indian woman with cinnamon skin, long black hair and dark eyes', 'an amber high-neck jumper, magenta trousers and white sneakers'),
 'layla': ('a young Middle Eastern woman with olive light-brown skin of a natural rosy tone, wavy dark-brown hair and brown eyes', 'a deep-green jumper, gold-brown trousers and white sneakers'),
 'valentina': ('a young Latin American woman with light-brown skin, long brown hair and brown eyes', 'a violet hoodie, white trousers and violet sneakers'),
 'freya': ('the woman of the reference picture, a young woman with very fair skin, long red hair and green eyes', 'a turquoise jacket over a white top, dark-green trousers and white sneakers'),
 'ana': ('a young woman with fair skin, wavy blonde hair and blue eyes', 'a coral jumper, light-blue jeans and white sneakers'),
 'wei': ('the man of the reference picture, a young East Asian man with short black hair, wearing round glasses', 'a sea-green shirt, dark-grey trousers and white sneakers'),
 'hiro': ('a young Japanese man with a black quiff and dark eyes', 'a slate-blue jacket over a white T-shirt, sand trousers and blue sneakers'),
 'rafa': ('a man in his thirties with very fair skin with freckles, short copper-red hair, a red beard and blue eyes', 'a green hoodie, brown trousers and white sneakers'),
 'amir': ('a man in his thirties with olive light-brown skin of a natural rosy tone, black curls, a black beard and moustache and dark eyes', 'a raspberry long-sleeved T-shirt, beige trousers and white sneakers'),
 'jonas': ('a man in his thirties with fair skin, long blond hair, a blond beard and blue eyes', 'a royal-blue long-sleeved T-shirt, grey trousers and brown sneakers'),
 'lia': ('the woman of the reference picture, a young woman with light skin and brown hair in a high bun', 'an olive-green long-sleeved top, cream trousers and green sneakers'),
}
R = {
 'robot-nube': 'a small friendly rounded robot with a glossy white shell, light-blue ear caps, a dark glass face screen and two glowing round turquoise eyes',
 'robot-brisa': 'a small friendly rounded robot with a cream shell, navy-blue ear caps, a dark-blue glass face screen and two glowing tall oval sky-blue eyes',
 'robot-menta': 'a small friendly rounded robot with a pale mint shell, green ear caps, a dark-green glass face screen and two glowing round light-green eyes',
 'robot-coral': 'a small friendly rounded robot with a pale peach shell, coral ear caps, a dark glass face screen and two glowing round amber eyes',
 'robot-gato': 'a small friendly rounded robot with a light-grey shell, two pointed cat ears with blue inside, a dark-blue glass face screen and two glowing tall oval cyan eyes',
}
FONDO = ' Plain seamless pale lavender studio background, soft even light, small soft shadow under the feet, nothing else in the picture. 3D animated feature film character, appealing stylised proportions with a slightly large head and big expressive eyes, highly detailed, everything in sharp focus, no lettering.'
MANOS = ' Exactly two arms, two hands with five natural fingers each, two legs and two shoes. The skin of the forearm continues smoothly into the hand through a natural wrist, like a living person, never like a jointed doll.'
IGUAL = 'Same character, same face, same hair, same clothes, same shoes, same plain background, same camera, the whole body visible from head to shoes. Now '
G = {
 'saluda': 'the character waves hello: one arm raised with the open palm facing the camera at the height of the head, the other arm relaxed at the side, a wide warm smile.',
 'alegre': 'the character celebrates with joy: both arms raised high above the head with closed fists, a big happy open smile, both feet on the ground.',
 'emocion': 'the character is happily moved by something beautiful: both hands resting one over the other on the chest, over the heart, a big warm happy smile, relaxed raised eyebrows and bright shining happy eyes looking at the camera, touched and grateful, not sad and not worried.',
 'calma': 'the character breathes calmly: eyes gently closed, a peaceful face, both palms resting on the belly.',
 'anima': 'the character encourages us: one arm forward showing a thumbs up, the other hand resting on the hip, a confident smile.',
 'piensa': 'the character is thinking: one hand touching the chin, the other arm crossed under it, the eyes looking up to one side, a curious face.',
 'camina': 'the character walks happily towards the right of the picture, seen in three-quarter view, one leg forward and one leg back, the arms swinging naturally.',
 'descansa': 'the character sits cross-legged on the floor facing the camera, back straight, one hand resting on each knee, eyes closed, a relaxed smile.',
}
GR = {
 'saluda': 'the robot waves hello with one arm raised and the hand open, the other arm at its side, the glowing eyes curved upwards like a smile.',
 'alegre': 'the robot celebrates with both arms raised high, the two open hands showing their five short rounded fingers, the glowing eyes shaped like two happy arches.',
 'emocion': 'the robot is moved: both hands together on its chest, the glowing eyes soft and round with a small glowing heart on the chest.',
 'calma': 'the robot rests calmly: the glowing eyes closed as two gentle curved lines, both hands on its belly.',
 'anima': 'the robot gives a thumbs up with one arm forward, the other hand on its hip, the glowing eyes curved upwards like a smile.',
 'piensa': 'the robot is thinking: one hand touching its chin, the head slightly tilted, the glowing eyes looking up to one side.',
 'camina': 'the robot walks happily towards the right of the picture, seen in three-quarter view, one leg forward and one leg back.',
 'descansa': 'the robot sits on the floor facing the camera with the legs forward, the glowing eyes closed as two gentle curved lines.',
}
J = []; W = dict(w=768, h=1024, cal=93)
for k, (i, (q, r)) in enumerate(P.items()):
    x = dict(n=f'{i}_base', texto=f'Full body picture of {q}, wearing {r}, with the ankles visible. Standing upright, facing the camera, the whole body visible from the top of the head to the shoes with some space around, arms relaxed at the sides, a gentle closed-mouth smile and open friendly eyes.' + MANOS + FONDO, sem=100 + k, **W)
    if 'reference picture' in q: x['ref'] = [f'.github/klein/ref/prof-{i}.webp']; x['lado'] = 512
    J.append(x)
for k, (i, q) in enumerate(R.items()):
    J.append(dict(n=f'{i}_base', texto=f'Full body picture of {q}. It has two short arms with simple rounded five-finger hands and two short legs. Standing upright, facing the camera, the whole body visible with some space around, arms relaxed at the sides.' + FONDO, sem=300 + k, **W))
for g in G:
    for k, i in enumerate(P): J.append(dict(n=f'{i}_{g}', texto=IGUAL + G[g] + (' The character keeps the same glasses on.' if 'glasses' in P[i][0] else '') + MANOS + FONDO, ref=[f'avatar/{i}_base.webp'], lado=768, sem=500 + k, **W))
    for k, i in enumerate(R): J.append(dict(n=f'{i}_{g}', texto=IGUAL.replace('shoes', 'feet').replace('same hair, same clothes, ', '') + GR[g] + ' Exactly two arms and two legs.' + FONDO, ref=[f'avatar/{i}_base.webp'], lado=768, sem=700 + k, **W))
# repintadas tras revisarlas de cerca: seis dedos, asas donde estaban las orejas, manos de otro tono
OTRA = {'carmen_saluda': ' The raised hand has exactly five digits in total: one thumb and four long fingers, clearly separated, no more and no fewer.', 'amir_emocion': ' The hands have exactly the same warm brown skin as the face.',
        'robot-menta_alegre': ' The arms open wide to both sides, far from the head, and the two round ears of the robot stay exactly the same as before, solid and closed.',
        'amir_saluda': ' The raised hand has exactly five digits in total: one thumb and four long fingers, clearly separated, no more and no fewer.', 'priya_saluda': ' The raised hand has exactly five digits in total: one thumb and four long fingers, clearly separated, no more and no fewer.',
        'robot-menta_alegre': ' The two round green ear caps stay complete and attached to the sides of the head, clearly in front of the raised arms, both arms raised a little apart from the head.'}
for j in J:
    if j['n'] in OTRA: j['texto'] = j['texto'].replace(' Plain seamless', OTRA[j['n']] + ' Plain seamless', 1); j['sem'] += 4000
json.dump(J, open(f'{D}/listas/avatar.json', 'w'), ensure_ascii=False, indent=0); print(len(J), 'trabajos,', sum('_base' in j['n'] for j in J), 'bases')
