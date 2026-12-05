# Busca en Pexels (vídeos gratis; su licencia permite modificarlos) un vídeo real de cada ejercicio y elige el que mejor
# se presta a calcarlo: una sola persona, de cuerpo entero, cámara quieta y el movimiento repetido. De ese vídeo apunta una
# repetición completa (ini–fin) en calcos/<ejercicio>.json y deja una hoja con fotogramas para revisarla a ojo.
# Uso: PEXELS_KEY=... python buscar_calcos.py <trozo> <trozos> <salida>
import json, math, os, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calco import EJ, bajar, esqueletos, fotogramas

KEY = os.environ.get('PEXELS_KEY', '')
PIXABAY = os.environ.get('PIXABAY_KEY', '').strip()
KEY = KEY.strip()


def buscar(q):
    """Vídeos de Pexels o, si no hay clave de Pexels, de Pixabay (licencias gratis que permiten modificarlos), en un formato común."""
    if not KEY:
        url = 'https://pixabay.com/api/videos/?' + urllib.parse.urlencode({'key': PIXABAY, 'q': q, 'per_page': 10, 'safesearch': 'true'})
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'querencia-calcos'}), timeout=60) as r:
            hits = json.load(r).get('hits', [])
        return [{'id': h['id'], 'duration': h.get('duration', 0), 'url': h['pageURL'], 'user': {'name': h.get('user', '')},
                 'video_files': [{'width': v['width'], 'height': v['height'], 'link': v['url'], 'file_type': 'video/mp4'}
                                 for v in h.get('videos', {}).values() if v.get('url')]} for h in hits]
    url = 'https://api.pexels.com/videos/search?' + urllib.parse.urlencode({'query': q, 'per_page': 10, 'size': 'medium'})
    req = urllib.request.Request(url, headers={'Authorization': KEY, 'User-Agent': 'querencia-calcos'})
    with urllib.request.urlopen(req, timeout=60) as r: return json.load(r).get('videos', [])


# ---------- Mixkit (gratis, sin clave; su licencia permite usarlos y modificarlos en apps) ----------
ETIQUETAS = ['gym', 'workout', 'exercise', 'fitness', 'athlete', 'training', 'weightlifting', 'yoga', 'sport', 'crossfit']
GENERICAS = {'exercise', 'tutorial', 'machine', 'standing', 'lying', 'abs', 'with', 'on', 'the', 'in', 'place'}
_cat = None


def catalogo():
    """Todos los vídeos de deporte de Mixkit: id → (título sacado del enlace, url del mp4)."""
    global _cat
    if _cat is not None: return _cat
    import re
    _cat = {}
    for et in ETIQUETAS:
        for pag in range(1, 6):
            url = f'https://mixkit.co/free-stock-video/{et}/' + (f'?page={pag}' if pag > 1 else '')
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r: h = r.read().decode('utf-8', 'replace')
            except Exception: break
            titulos = {m.group(2): m.group(1) for m in re.finditer(r'href="/free-stock-video/([a-z0-9-]+)-(\d+)/"', h)}
            mp4 = {}
            for m in re.finditer(r'https://assets\.mixkit\.co/[^"\' ]*?/(\d+)(?:/\d+)?/\1-(?:video-)?(\d+)\.mp4', h):
                i, res = m.group(1), int(m.group(2))
                if res <= 720 and (i not in mp4 or res > mp4[i][0]): mp4[i] = (res, m.group(0))
            nuevos = 0
            for i, t in titulos.items():
                if i in mp4 and i not in _cat: _cat[i] = (t, mp4[i][1]); nuevos += 1
            if not nuevos and pag > 1: break
    print('mixkit:', len(_cat), 'vídeos de deporte', flush=True)
    return _cat


def mixkit(q):
    """Los vídeos de Mixkit cuyo título tiene las palabras del ejercicio (más coincidencias primero)."""
    pal = [w for w in q.lower().replace('-', ' ').split() if w not in GENERICAS]
    res = []
    for i, (t, url) in catalogo().items():
        tt = t.replace('-', ' ') + ' '
        n = sum(1 for w in pal if w in tt or w.rstrip('s') + 's ' in tt or w.replace('up', ' up') in tt)
        if n: res.append((n, i, t, url))
    res.sort(reverse=True)
    return [{'id': f'mixkit-{i}', 'duration': 30, 'url': f'https://mixkit.co/free-stock-video/{t}-{i}/', 'user': {'name': 'Mixkit'},
             'video_files': [{'width': 640, 'height': 360, 'link': url, 'file_type': 'video/mp4'}]} for n, i, t, url in res[:6] if n >= max(1, len(pal) - 1)]


def fichero(v):
    fs = [f for f in v['video_files'] if f.get('width') and f.get('link') and f.get('file_type') == 'video/mp4']
    fs.sort(key=lambda f: abs(min(f['width'], f['height']) - 540))
    return fs[0]['link'] if fs else None


def vector(k):
    """El cuerpo en coordenadas propias (centrado en el cuello y a escala del tronco): no cambia si la persona se desplaza."""
    if not k or not k[1] or not (k[8] or k[11]): return None
    cad = k[8] or k[11]; esc = math.dist(k[1], cad) or 1
    return [((p[0] - k[1][0]) / esc, (p[1] - k[1][1]) / esc) if p else None for p in k[2:14]]


def dist(a, b):
    ds = [math.dist(p, q) for p, q in zip(a, b) if p and q]
    return sum(ds) / len(ds) if len(ds) >= 5 else None


def analizar(f, fps=8, segs=16):
    ims = fotogramas(f, 0, segs, fps, ancho=480)
    ks = esqueletos(det, ims)
    if len(ims) < fps * 3: return None
    H = ims[0].height
    vis = sum(1 for k in ks if k and sum(1 for p in k[:14] if p) >= 10) / len(ks)
    altos = sorted((max(p[1] for p in k if p) - min(p[1] for p in k if p)) / H for k in ks if k)
    tam = altos[len(altos) // 2] if altos else 0
    vs = [vector(k) for k in ks]
    # Periodo: el desfase con el que el cuerpo vuelve a estar igual (entre 0,8 y 5 s).
    mejor = None
    # Al menos 1,2 s: una repetición real dura 1,5–4 s; menos suele ser medio movimiento o un temblor.
    for L in range(int(1.2 * fps), min(int(5 * fps), len(vs) // 2) + 1):
        ds = [dist(vs[t], vs[t + L]) for t in range(len(vs) - L) if vs[t] and vs[t + L]]
        ds = [d for d in ds if d is not None]
        if len(ds) < L: continue
        m = sum(ds) / len(ds)
        if mejor is None or m < mejor[0]: mejor = (m, L)
    if not mejor: return None
    L = mejor[1]
    # Cuánto se mueve dentro de una repetición (si no se mueve, no sirve).
    amp = []
    for t in range(len(vs) - L):
        if vs[t]: amp += [d for d in (dist(vs[t], vs[t + j]) for j in range(1, L) if vs[t + j]) if d is not None]
    amp = max(amp) if amp else 0
    # Inicio: el fotograma desde el que una repetición vuelve mejor al punto de partida.
    ts = [(dist(vs[t], vs[t + L]), t) for t in range(len(vs) - L) if vs[t] and vs[t + L]]
    ts = [x for x in ts if x[0] is not None]
    if not ts: return None
    d0, t0 = min(ts)
    nota = vis * min(1, tam / .45) * max(0, 1 - mejor[0] / max(amp, 1e-6)) * min(1, amp / .6)
    return {'nota': round(float(nota), 3), 'vis': round(vis, 2), 'tam': round(float(tam), 2), 'amp': round(amp, 2), 'ret': round(d0, 3),
            'ini': round(t0 / fps, 2), 'fin': round((t0 + L) / fps, 2), 'ims': ims[t0:t0 + L + 1], 'ks': ks[t0:t0 + L + 1]}


def hoja(r, salida):
    from PIL import Image, ImageDraw
    ims = r['ims']; n = min(8, len(ims)); sel = [ims[round(i * (len(ims) - 1) / max(1, n - 1))] for i in range(n)]
    w = 200; h = round(sel[0].height * w / sel[0].width)
    out = Image.new('RGB', (w * n, h), 'white')
    for i, im in enumerate(sel): out.paste(im.resize((w, h)), (i * w, 0))
    out.save(salida, quality=80)


if __name__ == '__main__':
    from controlnet_aux.open_pose import OpenposeDetector
    det = OpenposeDetector.from_pretrained('lllyasviel/Annotators')
    trozo, trozos, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    solo = sys.argv[sys.argv.index('--solo') + 1:] if '--solo' in sys.argv else None
    os.makedirs(OUT, exist_ok=True)
    # Para descubrir ejercicios nuevos: la lista entera de vídeos de deporte de Mixkit (solo el primer trozo).
    if trozo == 0: json.dump({i: t for i, (t, _) in catalogo().items()}, open(os.path.join(OUT, 'catalogo-mixkit.json'), 'w'), indent=0)
    for i, (patron, (q, material)) in enumerate(sorted(EJ.items())):
        if solo and patron not in solo: continue
        if not solo and i % trozos != trozo: continue
        print('==', patron, q, flush=True)
        try: vids = mixkit(q) + (buscar(q) if (KEY or PIXABAY) else [])
        except Exception as e:
            cuerpo = e.read().decode('utf-8', 'replace')[:200] if hasattr(e, 'read') else ''
            print('  búsqueda fallida', e, cuerpo, 'clave de', len(PIXABAY), 'caracteres', flush=True); continue
        mejor = None
        for v in vids[:8]:
            if not (4 <= v.get('duration', 0) <= 120): continue
            url = fichero(v)
            if not url: continue
            try: r = analizar(bajar(url))
            except Exception as e: print('  error', v['id'], e, flush=True); continue
            if not r: continue
            print('  ', v['id'], {k: r[k] for k in ('nota', 'vis', 'tam', 'amp', 'ret', 'ini', 'fin')}, flush=True)
            if mejor is None or r['nota'] > mejor[0]['nota']: mejor = (r, v, url)
        if not mejor or mejor[0]['nota'] < .15: print('  sin vídeo que sirva', flush=True); continue
        r, v, url = mejor
        json.dump({'url': url, 'pagina': v['url'], 'autor': v['user']['name'], 'ini': float(r['ini']), 'fin': float(r['fin']), 'nota': float(r['nota']), 'busqueda': q},
                  open(os.path.join(OUT, patron + '.json'), 'w'), ensure_ascii=False, indent=1)
        hoja(r, os.path.join(OUT, patron + '.jpg'))
        print('  elegido', v['url'], r['ini'], r['fin'], flush=True)
