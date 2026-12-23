"""bases3.py: de la base aprobada de cada profesor (ref/ok/m1_<profesor>.webp) saca sus otros sitios: misma persona, mismas piernas y zapatillas; cambian el lugar y los colores.
Lo que ya está en ref/ok no se repite. Escribe listas/bases3.json."""
import json, os, sys
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A + '/../profes'); from lugares import LUGARES
# (parte de arriba, pantalón, zapatillas, esterilla) por sección: ninguno repite color
ROPA = {
 'lia':   {'n1': ('cream knitted sweater', 'sand beige', 'light brown', 'moss green'), 'n2': ('sky blue cotton shirt', 'white', 'sky blue', 'yellow'), 'y1': ('lilac long-sleeved top', 'plum purple', 'lilac', 'cream'), 'y2': ('coral long-sleeved top', 'white', 'coral', 'turquoise'), 'y3': ('mint green long-sleeved top', 'dark teal', 'mint green', 'terracotta')},
 'awa':   {'n2': ('white cotton shirt', 'terracotta', 'white', 'blue'), 'y1': ('turquoise long-sleeved top', 'navy blue', 'turquoise', 'cream'), 'y2': ('coral red long-sleeved top', 'maroon', 'coral red', 'dark green'), 'y3': ('lavender long-sleeved top', 'dark violet', 'lavender', 'gray')},
 'kofi':  {'n1': ('mustard knitted sweater', 'dark brown', 'mustard', 'dark green'), 'n2': ('white linen shirt', 'sand beige', 'light blue', 'light blue'), 'y1': ('burgundy long-sleeved top', 'black', 'burgundy', 'light gray'), 'y2': ('white long-sleeved top', 'light gray', 'white', 'orange'), 'y3': ('turquoise long-sleeved top', 'dark blue', 'turquoise', 'brick red')},
 'hugo':  {'n1': ('light blue cotton shirt', 'navy blue', 'light blue', 'cream'), 'n2': ('dark green knitted sweater', 'brown', 'dark green', 'light gray'), 'y1': ('sky blue long-sleeved top', 'dark gray', 'sky blue', 'yellow'), 'y2': ('white long-sleeved top', 'teal', 'white', 'orange'), 'y3': ('plum purple long-sleeved top', 'charcoal gray', 'plum purple', 'cream')},
 'wei':   {'n1': ('sage green cotton shirt', 'dark olive', 'sage green', 'cream'), 'n2': ('white cotton shirt', 'dark blue', 'white', 'light gray'), 'y1': ('dark blue long-sleeved top', 'light gray', 'dark blue', 'white'), 'y2': ('sand beige long-sleeved top', 'brown', 'sand beige', 'dark red'), 'y3': ('orange long-sleeved top', 'charcoal gray', 'orange', 'blue')},
 'freya': {'n1': ('dusty pink cotton shirt', 'denim blue', 'dusty pink', 'white'), 'n2': ('cream linen shirt', 'lavender', 'cream', 'dark green'), 'y1': ('peach long-sleeved top', 'dusty rose', 'peach', 'light blue'), 'y2': ('navy blue long-sleeved top', 'white', 'navy blue', 'coral'), 'y3': ('mustard yellow long-sleeved top', 'dark brown', 'mustard yellow', 'dark blue')}}
MUJER = {'lia', 'awa', 'freya'}; J = []; MODELO = {'lia': 'm2_lia'}   # la mejor base de cada uno; si no se dice, m1_<profesor>
for s in (1, 2):
    for q in ROPA:
        for l, (arriba, pan, zap, est) in ROPA[q].items():
            g = f'{l}_{q}'
            if os.path.exists(f'{A}/ref/ok/{g}.webp'): continue
            e, m, su = ('She', 'woman', 'her') if q in MUJER else ('He', 'man', 'his')
            J.append(dict(n=f'{g}_base-r{s}', ref=[f".github/klein/ref/ok/{MODELO.get(q, 'm1_' + q)}.webp"], w=1024, h=1024, lado=1024, sem=s, texto=f"The same {m} as in the picture, with the same face, the same hair and the same skin, sitting upright in exactly the same pose, same size and same camera: the same crossed legs, both hands resting on the knees, eyes closed, two complete closed canvas slip-on shoes, one on the left and one on the right. The place changes completely: {LUGARES[q][l][0]}. The clothes change: {arriba}, long {pan} trousers and {zap} shoes. {e} sits on a {est} yoga mat laid flat on the floor. Beautiful natural light that matches the place, no other people. 3D animated feature film still, highly detailed."))
json.dump(J, open(f'{A}/listas/bases3.json', 'w'), indent=0); print(len(J), 'imágenes de', len({j['n'].rsplit('_', 1)[0] for j in J}), 'sitios')
