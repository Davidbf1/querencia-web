# Revisión fotograma a fotograma de cada vídeo (antes de aceptarlo y, después, de todos los publicados):
#  - brazos, piernas, cabeza: el detector de posturas los tiene que ver en TODOS los fotogramas y sin saltos;
#  - nada aparece ni desaparece (una pesa, una mano, una mancha): la silueta y las zonas oscuras cambian poco a poco;
#  - la cara: boca cerrada, no caída ni torcida (puntos de la cara del detector, sobre la cara ampliada).
# Uso suelto: python3 revisar.py <carpeta con mp4> [--json informe.json]  → lista de clips con problemas.
import json, math, os, subprocess, sys

ARTIC = {2: 'hombro d', 3: 'codo d', 4: 'muñeca d', 5: 'hombro i', 6: 'codo i', 7: 'muñeca i', 8: 'cadera d', 9: 'rodilla d',
         10: 'tobillo d', 11: 'cadera i', 12: 'rodilla i', 13: 'tobillo i'}


def detectar(det, img, S, cara=False):
    import numpy as np
    r = det.detect_poses(np.array(img.convert('RGB').resize((S, S))), include_face=cara) if cara else det.detect_poses(np.array(img.convert('RGB').resize((S, S))))
    return r[0] if r else None


def cuerpo(det, frames, S):
    out = []
    for f in frames:
        r = detectar(det, f, S)
        out.append([None if q is None else (q.x, q.y) for q in r.body.keypoints] if r else None)
    return out


def miembros(ks, esperado=None):
    """Una articulación que se ve en el clip y falta en algún tramo, o que salta de golpe entre dos fotogramas seguidos."""
    n = len(ks); malos = []
    for j, nom in ARTIC.items():
        vis = [bool(k and k[j]) for k in ks]
        if esperado is not None and not esperado.get(j, True): continue
        if sum(vis) < n * 0.5: continue  # casi nunca se ve (de perfil, tapada): no es que desaparezca
        # Huecos: fotogramas sin verla rodeados de fotogramas que sí la ven.
        hueco = 0
        for i in range(n):
            if not vis[i]: hueco += 1
            else:
                if hueco and i - hueco > 0: malos.append(f'desaparece {nom}') if hueco >= 2 or sum(vis) > n * .9 else None
                hueco = 0
        # Saltos: un paso mucho mayor que los de su alrededor (un movimiento rápido pero seguido no cuenta).
        pasos = [math.dist(ks[i][j], ks[i - 1][j]) if vis[i] and vis[i - 1] else None for i in range(1, n)]
        for i, p in enumerate(pasos):
            if p is None: continue
            vec = sorted(q for q in pasos[max(0, i - 3):i] + pasos[i + 1:i + 4] if q is not None)
            ref = vec[len(vec) // 2] if vec else 0.0
            if p > 0.08 and p > 3.5 * ref + 0.04:
                malos.append(f'salta {nom}'); break
    return sorted(set(malos))


def manchas(frames):
    """La silueta (todo lo que no es fondo) y lo oscuro: si de un fotograma a otro crecen o menguan de golpe, algo ha
    aparecido o desaparecido (una pesa, una mano, un objeto)."""
    import numpy as np
    A, O = [], []
    for f in frames:
        a = np.asarray(f.convert('RGB').resize((224, 224)), dtype=np.int16)
        borde = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
        fondo = np.median(borde, 0)
        d = np.abs(a - fondo).max(-1)
        A.append(float((d > 28).mean()))
        lum = a.mean(-1); sat = a.max(-1) - a.min(-1)
        O.append(float(((lum < 95) & (sat < 40)).mean()))
    malos = []
    n = len(frames)
    for i in range(n):
        v = sorted(A[max(0, i - 3):i] + A[i + 1:i + 4])
        if v:
            med = v[len(v) // 2]
            if med > 0.01 and abs(A[i] - med) / med > 0.22: malos.append('silueta cambia de golpe'); break
    for i in range(n):
        v = sorted(O[max(0, i - 3):i] + O[i + 1:i + 4])
        if v:
            med = v[len(v) // 2]
            if abs(O[i] - med) > 0.004 and abs(O[i] - med) / max(med, 0.002) > 0.6: malos.append('objeto aparece o desaparece'); break
    return malos, A, O


def boca(det, frames, ks, S, cara_lado=384):
    """Boca en la cara ampliada: caída (comisuras por debajo del centro), torcida o abierta. Devuelve problemas y medidas."""
    from PIL import Image
    medidas = []
    for f, k in zip(frames, ks):
        if not k or not k[0] or not k[1]: continue
        cara = [k[i] for i in (0, 14, 15) if k[i]]
        if len(cara) < 3: continue  # de perfil o de espaldas
        nx, ny = k[0][0] * S, k[0][1] * S
        t = 2.6 * math.dist((nx, ny), (k[1][0] * S, k[1][1] * S))
        if t < 12: continue
        x0, y0 = int(nx - t / 2), int(ny - t / 2)
        cr = f.convert('RGB').resize((S, S)).crop((x0, y0, x0 + int(t), y0 + int(t))).resize((cara_lado, cara_lado), Image.LANCZOS)
        r = detectar(det, cr, cara_lado, cara=True)
        if not r or r.face is None or len(r.face) < 68: continue
        p = [(q.x, q.y) if q is not None else None for q in r.face]
        if any(p[i] is None for i in (48, 54, 51, 57, 62, 66)): continue
        ancho = math.dist(p[48], p[54])
        if ancho < 0.03: continue
        centro = (p[51][1] + p[57][1] + p[62][1] + p[66][1]) / 4
        caida = ((p[48][1] + p[54][1]) / 2 - centro) / ancho          # > 0: comisuras por debajo (boca triste)
        torcida = abs(p[48][1] - p[54][1]) / ancho
        abierta = abs(p[66][1] - p[62][1]) / ancho
        medidas.append((caida, torcida, abierta))
    malos = []
    if medidas:
        m = len(medidas)
        if sum(c > 0.10 for c, _, _ in medidas) > m * 0.25: malos.append('boca caída')
        if sum(t > 0.22 for _, t, _ in medidas) > m * 0.25: malos.append('boca torcida')
        if sum(a > 0.30 for _, _, a in medidas) > m * 0.25: malos.append('boca abierta')
    return malos, medidas


def revisar(det, frames, S, esperado=None, con_boca=True):
    """Todos los problemas de un clip (lista vacía = bien). frames: los fotogramas reales (sin los intermedios)."""
    ks = cuerpo(det, frames, S)
    malos = miembros(ks, esperado)
    m, _, _ = manchas(frames); malos += m
    if con_boca:
        b, _ = boca(det, frames, ks, S); malos += b
    return malos


def leer_mp4(f, paso=3):
    import numpy as np
    from PIL import Image
    w, h = map(int, subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', f],
                                   capture_output=True, text=True).stdout.strip().split(',')[:2])
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    todos = [Image.fromarray(x) for x in a]
    return todos[::paso], todos


if __name__ == '__main__':
    from controlnet_aux.open_pose import OpenposeDetector
    det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
    carpeta = sys.argv[1]; informe = {}
    salida = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    nombres = sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else sorted(x for x in os.listdir(carpeta) if x.endswith('.mp4'))
    for n in nombres:
        f = os.path.join(carpeta, n if n.endswith('.mp4') else n + '.mp4')
        reales, todos = leer_mp4(f)
        S = reales[0].width
        malos = revisar(det, reales, S)
        # Los intermedios (RIFE) también: ahí es donde una pesa o una mano puede «parpadear».
        m2, _, _ = manchas(todos)
        malos += [x + ' (intermedios)' for x in m2 if x not in malos]
        informe[n] = malos
        print(('MAL ' if malos else 'ok  ') + n, malos, flush=True)
    if salida: json.dump(informe, open(salida, 'w'), ensure_ascii=False, indent=1)
