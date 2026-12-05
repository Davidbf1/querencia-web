"""Cerebro 3D por piezas a partir de BodyParts3D (© DBCLS, CC BY-SA 2.1 JP).
Descarga los OBJ, agrupa las piezas, las simplifica y guarda cerebro3d/cerebro.glb + piezas.json para el visor."""
import io, json, os, re, subprocess, sys, zipfile, urllib.request
import numpy as np, trimesh

B = 'https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/'
OUT = 'cerebro3d'
os.makedirs(OUT, exist_ok=True)

def baja(nombre):
    if not os.path.exists(nombre):
        subprocess.run(['curl', '-sLf', '-o', nombre, B + nombre], check=True)
    return nombre

# Concepto FMA -> elementos (ficheros FJ) de los dos árboles.
elem = {}
for f in ['partof_element_parts.txt', 'isa_element_parts.txt']:
    for linea in open(baja(f), encoding='utf-8', errors='ignore'):
        c = linea.rstrip('\n').split('\t')
        if len(c) >= 3 and c[0].startswith('FMA'):
            elem.setdefault(c[0], set()).add(c[2])

# (id, nombre, capa, color, conceptos). Orden = prioridad: cada fichero va a la primera pieza que lo pide.
L, R = 'izq', 'der'
P = [
  ('cuerpo_calloso', 'Cuerpo calloso', 'blanca', '#efe6da', ['FMA86464']),
  ('fornix_i', 'Fórnix', 'limbico', '#e8dccb', ['FMA72925']), ('fornix_d', 'Fórnix', 'limbico', '#e8dccb', ['FMA72924']),
  ('comisura_ant', 'Comisura anterior', 'blanca', '#efe6da', ['FMA61961']),
  ('hipocampo_i', 'Hipocampo', 'limbico', '#d9a35f', ['FMA72714', 'FMA261141']), ('hipocampo_d', 'Hipocampo', 'limbico', '#d9a35f', ['FMA72713', 'FMA261139']),
  ('amigdala_i', 'Amígdala', 'limbico', '#c8553d', ['FMA72833']), ('amigdala_d', 'Amígdala', 'limbico', '#c8553d', ['FMA72832']),
  ('talamo_i', 'Tálamo', 'nucleos', '#8c6db0', ['FMA258716']), ('talamo_d', 'Tálamo', 'nucleos', '#8c6db0', ['FMA258714']),
  ('hipotalamo', 'Hipotálamo', 'nucleos', '#b27ab8', ['FMA62008']),
  ('cuerpos_mamilares', 'Cuerpos mamilares', 'nucleos', '#c98fc0', ['FMA74877']),
  ('pineal', 'Glándula pineal', 'nucleos', '#d8b46a', ['FMA62033']),
  ('hipofisis', 'Hipófisis', 'nucleos', '#d8b46a', ['FMA13889']),
  ('caudado_i', 'Núcleo caudado', 'nucleos', '#6f8fc9', ['FMA72827']), ('caudado_d', 'Núcleo caudado', 'nucleos', '#6f8fc9', ['FMA72826']),
  ('putamen_i', 'Putamen', 'nucleos', '#5aa39a', ['FMA72829']), ('putamen_d', 'Putamen', 'nucleos', '#5aa39a', ['FMA72828']),
  ('palido_i', 'Globo pálido', 'nucleos', '#7fc1b0', ['FMA72831']), ('palido_d', 'Globo pálido', 'nucleos', '#7fc1b0', ['FMA72830']),
  ('ventriculo_lat_i', 'Ventrículo lateral', 'ventriculos', '#bfe3ff', ['FMA78450']), ('ventriculo_lat_d', 'Ventrículo lateral', 'ventriculos', '#bfe3ff', ['FMA78449']),
  ('ventriculo_3', 'Tercer ventrículo', 'ventriculos', '#bfe3ff', ['FMA78454']),
  ('acueducto', 'Acueducto cerebral', 'ventriculos', '#bfe3ff', ['FMA78467']),
  ('ventriculo_4', 'Cuarto ventrículo', 'ventriculos', '#bfe3ff', ['FMA78469']),
  ('mesencefalo', 'Mesencéfalo', 'tronco', '#d9b8a6', ['FMA61993']),
  ('protuberancia', 'Protuberancia (puente)', 'tronco', '#e0c2b0', ['FMA67943']),
  ('bulbo', 'Bulbo raquídeo', 'tronco', '#e6cbbb', ['FMA62004']),
  ('cerebelo', 'Cerebelo', 'cerebelo', '#e08f86', ['FMA67944']),
  ('willis', 'Polígono de Willis (arterias)', 'arterias', '#b3262e', ['FMA50454']),
  ('frontal_i', 'Lóbulo frontal', 'corteza', '#f2a7a0', ['FMA72970']), ('frontal_d', 'Lóbulo frontal', 'corteza', '#f2a7a0', ['FMA72969']),
  ('parietal_i', 'Lóbulo parietal', 'corteza', '#f4c19a', ['FMA72974']), ('parietal_d', 'Lóbulo parietal', 'corteza', '#f4c19a', ['FMA72973']),
  ('temporal_i', 'Lóbulo temporal', 'corteza', '#b9d39a', ['FMA72972']), ('temporal_d', 'Lóbulo temporal', 'corteza', '#b9d39a', ['FMA72971']),
  ('occipital_i', 'Lóbulo occipital', 'corteza', '#9fc4e4', ['FMA72976']), ('occipital_d', 'Lóbulo occipital', 'corteza', '#9fc4e4', ['FMA72975']),
  ('insula_i', 'Ínsula', 'corteza', '#e9d38f', ['FMA72978']), ('insula_d', 'Ínsula', 'corteza', '#e9d38f', ['FMA72977']),
  ('limbico_i', 'Lóbulo límbico (cíngulo)', 'corteza', '#d7a6d9', ['FMA72981']), ('limbico_d', 'Lóbulo límbico (cíngulo)', 'corteza', '#d7a6d9', ['FMA72980']),
  ('capsula_i', 'Cápsula interna', 'blanca', '#f3ece2', ['FMA72907']), ('capsula_d', 'Cápsula interna', 'blanca', '#f3ece2', ['FMA72906']),
  ('blanca_i', 'Sustancia blanca', 'blanca', '#f3ece2', ['FMA260794']), ('blanca_d', 'Sustancia blanca', 'blanca', '#f3ece2', ['FMA260791']),
  ('corteza_i', 'Corteza cerebral', 'corteza', '#f0b6ad', ['FMA242182']), ('corteza_d', 'Corteza cerebral', 'corteza', '#f0b6ad', ['FMA242180']),
]
usados, asig = set(), {}
for pid, _, _, _, cs in P:
    fs = set().union(*[elem.get(c, set()) for c in cs]) - usados
    asig[pid] = sorted(fs); usados |= fs
    print(pid, len(fs), file=sys.stderr)

# OBJ: se buscan los ficheros en los zip de BodyParts3D.
quiero = set(usados)
mallas = {}
for z in ['partof_BP3D_4.0_obj_99.zip', 'isa_BP3D_4.0_obj_99.zip']:
    try: baja(z)
    except Exception as e: print('sin', z, e, file=sys.stderr); continue
    with zipfile.ZipFile(z) as zf:
        for n in zf.namelist():
            fj = os.path.splitext(os.path.basename(n))[0]
            if n.endswith('.obj') and fj in quiero and fj not in mallas:
                mallas[fj] = trimesh.load(io.BytesIO(zf.read(n)), file_type='obj', force='mesh', process=False)
print('mallas', len(mallas), 'de', len(quiero), file=sys.stderr)

# BodyParts3D: Z arriba, mm. Se pasa a Y arriba y se centra en el cerebro.
rot = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
TOTAL = int(os.environ.get('CARAS', '220000'))
crudas = {}
for pid, *_ in P:
    ms = [mallas[f] for f in asig[pid] if f in mallas]
    if not ms: continue
    m = trimesh.util.concatenate(ms); m.apply_transform(rot); crudas[pid] = m
todo = trimesh.util.concatenate(list(crudas.values()))
centro = todo.bounds.mean(axis=0); escala = 1.0 / (todo.extents.max())
total_caras = sum(len(m.faces) for m in crudas.values())
escena = trimesh.Scene(); meta = []
for pid, nombre, capa, color, _ in P:
    if pid not in crudas: continue
    m = crudas[pid]; m.apply_translation(-centro); m.apply_scale(escala)
    objetivo = max(800, int(TOTAL * len(m.faces) / total_caras))
    if len(m.faces) > objetivo:
        try: m = m.simplify_quadric_decimation(face_count=objetivo)
        except Exception as e: print('no simplifica', pid, e, file=sys.stderr)
    m.merge_vertices(); m.fix_normals()
    c = trimesh.visual.color.hex_to_rgba(color)
    m.visual = trimesh.visual.ColorVisuals(m, face_colors=np.tile(c, (len(m.faces), 1)))
    escena.add_geometry(m, node_name=pid, geom_name=pid)
    lado = 'izq' if pid.endswith('_i') else 'der' if pid.endswith('_d') else 'centro'
    meta.append({'id': pid, 'nombre': nombre, 'capa': capa, 'color': color, 'lado': lado,
                 'centro': [round(float(v), 4) for v in m.bounds.mean(axis=0)], 'caras': int(len(m.faces))})
    print(pid, len(m.faces), file=sys.stderr)
escena.export(f'{OUT}/cerebro.glb')
json.dump({'fuente': 'BodyParts3D, © The Database Center for Life Science, CC BY-SA 2.1 JP', 'piezas': meta},
          open(f'{OUT}/piezas.json', 'w'), ensure_ascii=False, indent=1)
print('GLB', os.path.getsize(f'{OUT}/cerebro.glb') // 1024, 'KB', file=sys.stderr)
