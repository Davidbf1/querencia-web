# El material del gimnasio dibujado en cada fotograma (líneas blancas sobre negro) para un ControlNet de garabato:
# la barra, las mancuernas, el banco, las paralelas o la barra de dominadas siguen a las manos y no pueden desaparecer.
# Antes el material solo se pedía con palabras y el modelo lo borraba o lo dejaba a medias.
import math

# Qué material tiene cada ejercicio (el del esqueleto: 'peso' en videos.json) y cuáles van tumbados en un banco.
BANCO = {'press-banca', 'press-mancuernas', 'aperturas', 'pullover', 'press-frances', 'press-inclinado'}
PARALELAS = {'fondos'}
MATERIAL_EXTRA = {'fondos': 'paralelas', 'fondos-banco': 'banco-detras', 'colgado': 'barra-alta', 'remo-invertido': 'barra-baja',
                  'step-up': 'cajon', 'curl-concentrado': 'asiento', 'jalon': 'barra-alta', 'peso-muerto': 'barra', 'sentadilla-barra': 'barra',
                  'goblet': 'mancuerna-pecho', 'curl-fem': 'banco-bajo', 'ext-cuad': 'asiento', 'prensa': 'asiento', 'pec-deck': 'asiento'}


def en_banco(p):
    """La misma postura tumbada, subida a un banco: la espalda sobre el banco y los pies apoyados en el suelo."""
    q = {k: (v[:] if isinstance(v, list) else v) for k, v in p.items()}
    sube = 40
    for k in ('cabeza', 'cuello', 'cadera'): q[k] = [p[k][0], p[k][1] - sube]
    q['brazos'] = [[[x, y - sube] for x, y in br] for br in p['brazos']]
    cx, cy = q['cadera']
    q['piernas'] = [[[cx + 26, cy - 2], [cx + 32, 185]]]
    return q


# Lo que se lleva en la mano (mancuernas, barra, agarres de máquina) no se dibuja: el modelo lo hacía aparecer y
# desaparecer entre fotogramas. Los vídeos enseñan el movimiento con las manos vacías; lo fijo (banco, barra de
# dominadas, paralelas, asiento, cajón) sí se dibuja, porque no se mueve y sale estable.
EN_MANO = {'mancuernas', 'mancuerna-pecho', 'barra', 'pecho'}


def tipo(nombre, poses, peso=None):
    t = MATERIAL_EXTRA.get(nombre)
    if not t and peso: t = peso
    if not t:
        t = next((p['peso'] for p in poses if isinstance(p, dict) and p.get('peso')), None)
    return None if t in EN_MANO else t


def fijos(t, ks):
    """Lo que no se mueve en todo el clip (barras fijas, banco, asiento): se calcula una vez con todas las posturas."""
    manos = [k[i] for k in ks for i in (4, 7) if k[i]]
    cad = [k[i] for k in ks for i in (8, 11) if k[i]]
    f = {}
    if manos:
        f['mano_arriba'] = min(y for _, y in manos); f['mano_media'] = sum(y for _, y in manos) / len(manos)
        f['mano_x'] = (min(x for x, _ in manos), max(x for x, _ in manos))
    if cad: f['cadera'] = (sum(x for x, _ in cad) / len(cad), max(y for _, y in cad))
    tronco = [k[i] for k in ks for i in (1, 8, 11) if k[i]]
    if tronco: f['tronco_x'] = (min(x for x, _ in tronco), max(x for x, _ in tronco)); f['tronco_y'] = max(y for _, y in tronco)
    return f


def dibujar(t, k, S, f, frente):
    """Una imagen negra con el material en blanco, colocado según las articulaciones k (píxeles) de este fotograma."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (S, S), 'black')
    if not t: return im
    d = ImageDraw.Draw(im); w = max(3, S // 90); u = S / 200
    manos = [k[i] for i in (4, 7) if k[i]]
    suelo = S - 6 * u

    def mancuerna(c, horizontal):
        x, y = c; l = 9 * u; r = 4.5 * u
        if horizontal:
            d.line([(x - l, y), (x + l, y)], fill='white', width=w)
            for s in (-1, 1): d.rectangle([x + s * l - r * .6, y - r, x + s * l + r * .6, y + r], outline='white', width=w)
        else:
            d.ellipse([x - r * 1.4, y - r * 1.4, x + r * 1.4, y + r * 1.4], outline='white', width=w)

    if t in ('barra', 'barra-alta', 'barra-baja') and manos:
        y = sum(m[1] for m in manos) / len(manos)
        if t == 'barra-alta': y = f.get('mano_arriba', y)
        if t == 'barra-baja': y = f.get('mano_media', y)
        if frente or t != 'barra':
            x0 = min(m[0] for m in manos) - 30 * u; x1 = max(m[0] for m in manos) + 30 * u
            if t == 'barra-alta' or t == 'barra-baja': x0, x1 = 6 * u, S - 6 * u
            d.line([(x0, y), (x1, y)], fill='white', width=w + 1)
            if t == 'barra':
                for x in (x0 + 6 * u, x1 - 6 * u): d.rectangle([x - 3 * u, y - 16 * u, x + 3 * u, y + 16 * u], outline='white', width=w)
            else:
                for x in (x0, x1): d.line([(x, y), (x, suelo)], fill='white', width=w)
        else:
            # De perfil la barra se ve de punta: el disco, centrado en las manos.
            x = sum(m[0] for m in manos) / len(manos); r = 16 * u
            d.ellipse([x - r, y - r, x + r, y + r], outline='white', width=w + 1)
            d.ellipse([x - r * .25, y - r * .25, x + r * .25, y + r * .25], outline='white', width=w)
    elif t in ('mancuernas', 'mancuerna-pecho') and manos:
        if t == 'mancuerna-pecho': mancuerna((sum(m[0] for m in manos) / len(manos), sum(m[1] for m in manos) / len(manos)), False)
        else:
            for m in manos: mancuerna(m, frente)
    elif t == 'paralelas' and 'mano_media' in f:
        y = f['mano_media'] + 3 * u; x0, x1 = f['mano_x']
        d.line([(x0 - 40 * u, y), (x1 + 40 * u, y)], fill='white', width=w + 1)
        for x in (x0 - 34 * u, x1 + 34 * u): d.line([(x, y), (x, suelo)], fill='white', width=w)
    elif t == 'pecho' and manos:
        # Máquina: los agarres en las manos y la columna detrás.
        for m in manos: d.rectangle([m[0] - 4 * u, m[1] - 8 * u, m[0] + 4 * u, m[1] + 8 * u], outline='white', width=w)
    if t in ('cajon',) and 'cadera' in f:
        x = f['cadera'][0] + 18 * u; d.rectangle([x, suelo - 30 * u, x + 40 * u, suelo], outline='white', width=w)
    if t in ('asiento', 'banco-bajo', 'banco-detras') and 'cadera' in f:
        x, y = f['cadera']; y = min(y + 4 * u, suelo - 10 * u)
        x0, x1 = (x - 30 * u, x + 30 * u) if t != 'banco-detras' else (x - 50 * u, x - 4 * u)
        d.line([(x0, y), (x1, y)], fill='white', width=w + 1)
        for xx in (x0 + 6 * u, x1 - 6 * u): d.line([(xx, y), (xx, suelo)], fill='white', width=w)
    return im


def imagenes(nombre, poses, S, puntos, peso=None):
    """Una imagen de material por fotograma (None si el ejercicio no lleva material)."""
    ks = [puntos(p, S) for p in poses]
    t = tipo(nombre, poses, peso)
    if nombre in BANCO: t = t or 'banco'
    if not t: return None
    f = fijos(t, ks)
    frente = [bool(p.get('frente')) if isinstance(p, dict) else False for p in poses]
    ims = [dibujar(t, k, S, f, fr) for k, fr in zip(ks, frente)]
    if nombre in BANCO and 'tronco_x' in f:
        from PIL import ImageDraw
        u = S / 200; y = f['tronco_y'] + 6 * u; x0, x1 = f['tronco_x'][0] - 8 * u, f['tronco_x'][1] + 10 * u; w = max(3, S // 90)
        for im in ims:
            d = ImageDraw.Draw(im)
            d.rectangle([x0, y, x1, y + 6 * u], outline='white', width=w)
            for xx in (x0 + 8 * u, x1 - 8 * u): d.line([(xx, y + 6 * u), (xx, S - 6 * u)], fill='white', width=w)
    return ims
