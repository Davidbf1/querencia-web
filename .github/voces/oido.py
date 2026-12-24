# «Oído»: escucha una grabación sonido a sonido (sin diccionario, sin corregir) y la compara con lo que tenía que decir.
# Caza lo que un transcriptor normal arregla solo: «ventin» por «veintiún», sílabas comidas, letras sueltas y coletillas.
# Uso: python oido.py <audio> "<texto>"   (o como módulo: Oido().revisa(onda16k, texto))
import os, re, sys, unicodedata, numpy as np
DIR = os.environ.get('OIDO', 'Cnam-LMSSC/wav2vec2-spanish-phonemizer')
VOC = 'aeiou'
EXTRA = {   # nombres y palabras que no suenan como se escriben en español
 'querencia': 'kerensia', 'polderman': 'polderman', 'google': 'gugel', 'play': 'plei', 'stress': 'estres', 'whatsapp': 'uasap', 'youtube': 'yutub', 'mindfulness': 'mainfulnes'}
def g2p(p):
    """Palabra en español -> lista de sonidos en una letra (seseo y yeísmo aceptados: cuentan igual)."""
    p = p.lower()
    if p in EXTRA: p = EXTRA[p]
    p = p.replace('ü', 'W').replace('ñ', 'N')
    p = unicodedata.normalize('NFD', p).encode('ascii', 'ignore').decode() if 'N' not in p and 'W' not in p else ''.join(c if c in 'NW' else unicodedata.normalize('NFD', c).encode('ascii', 'ignore').decode() for c in p)
    for a, b in [('ch', 'C'), ('ll', 'Y'), ('rr', 'R'), ('qu', 'k'), ('gue', 'Ge'), ('gui', 'Gi'), ('gW', 'Gu'), ('ge', 'xe'), ('gi', 'xi'), ('g', 'G'), ('ce', 'se'), ('ci', 'si'), ('z', 's'), ('c', 'k'), ('hue', 'ue'), ('hui', 'ui'), ('h', ''), ('v', 'b'), ('j', 'x'), ('w', 'u')]: p = p.replace(a, b)
    p = re.sub(r'^x', 'x' if p[:1] == 'x' and p[1:2] in VOC else 's', p)
    p = re.sub(r'y(?=[aeiou])', 'Y', p).replace('y', 'i')
    return [c for c in p]
def ipa(s):
    """Lo que oye el modelo -> las mismas letras."""
    s = s.replace('tʃ', 'C').replace('dʒ', 'Y').replace('ks', 'KS')
    m = {'ð': 'd', 'ŋ': 'n', 'ɛ': 'e', 'ɡ': 'G', 'ɣ': 'G', 'ɪ': 'i', 'j': 'i', 'w': 'u', 'ʊ': 'u', 'ɲ': 'N', 'ɾ': 'r', 'ʃ': 'C', 'ʎ': 'Y', 'ʝ': 'Y', 'ʒ': 'Y', 'ː': '', 'β': 'b', 'θ': 's'}
    return ''.join(m.get(c, c) for c in s).replace('KS', 'ks')
PARES = {frozenset(x): c for x, c in [('dt', .5), ('bp', .5), ('Gk', .5), ('mn', .3), ('nN', .4), ('rR', .1), ('rl', .5), ('rd', .5), ('ei', .6), ('ou', .6), ('ae', .7), ('oa', .7), ('iY', .3), ('sx', .7), ('sC', .6), ('CY', .5), ('kx', .6), ('Gx', .6), ('bf', .6), ('bm', .6), ('lY', .4), ('Gu', .5), ('bu', .5), ('GY', .7)]}
def coste(a, b): return 0 if a == b else PARES.get(frozenset((a, b)), 1.0)
FLOJAS = {'d': .5, 's': .7, 'n': .7, 'r': .7, 'G': .6, 'b': .6, 'k': .8, 'x': .8}      # se relajan al hablar («cansado», «doctor»)
def alinea(esp, oid):
    """Alinea sonidos esperados y oídos. Devuelve, por cada esperado, (oído o '', coste) y los que sobran antes de cada posición."""
    n, m = len(esp), len(oid); D = np.zeros((n + 1, m + 1)); B = np.zeros((n + 1, m + 1), int)
    qui = lambda i: 1.0 if esp[i] in VOC else FLOJAS.get(esp[i], .9)
    for i in range(1, n + 1): D[i, 0] = D[i - 1, 0] + qui(i - 1); B[i, 0] = 1
    for j in range(1, m + 1): D[0, j] = D[0, j - 1] + .9; B[0, j] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            o = (D[i - 1, j - 1] + coste(esp[i - 1], oid[j - 1]), D[i - 1, j] + qui(i - 1), D[i, j - 1] + .9); B[i, j] = int(np.argmin(o)); D[i, j] = o[B[i, j]]
    par, sobra = [('', 1.0)] * n, [0] * (n + 1); i, j = n, m
    while i or j:
        b = B[i, j] if i and j else (1 if i else 2)
        if b == 0: par[i - 1] = (oid[j - 1], coste(esp[i - 1], oid[j - 1])); i -= 1; j -= 1
        elif b == 1: par[i - 1] = ('', qui(i - 1)); i -= 1
        else: sobra[i] += 1; j -= 1
    return par, sobra
class Oido:
    def __init__(s):
        import torch; from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor; import json
        s.t = torch; s.m = Wav2Vec2ForCTC.from_pretrained(DIR).eval(); s.f = Wav2Vec2FeatureExtractor.from_pretrained(DIR)
        v = json.load(open(f'{DIR}/vocab.json')) if os.path.isdir(DIR) else __import__('transformers').AutoTokenizer.from_pretrained(DIR).get_vocab()
        s.v = {i: k for k, i in v.items()}
    def oye(s, w):
        with s.t.no_grad(): ids = s.m(s.f(w, sampling_rate=16000, return_tensors='pt').input_values).logits[0].argmax(-1).tolist()
        out, a = [], None
        for i in ids:
            if i != a and s.v[i] not in ('[PAD]', '[UNK]'): out.append(' ' if s.v[i] == '|' else s.v[i])
            a = i
        return ipa(''.join(out))
    def revisa(s, w, texto, umbral=.34):
        """Palabras mal dichas: (palabra, lo que suena, gravedad). Escucha tres veces, con distinto margen, y solo cuenta lo que falla en las tres."""
        w = np.asarray(w, np.float32); w = w / max(1e-6, np.abs(w).max()) * .7; r = np.random.default_rng(0); veces = []
        for p in (4000, 8000, 16000):
            z = np.pad(w, p); veces.append(s._una(z + r.normal(0, .002, len(z)).astype(np.float32), texto, umbral))
        comunes = set.intersection(*[{(k, x[0]) for k, x in v[0].items()} for v in veces])
        return [min((v[0][k] for v in veces), key=lambda x: x[2]) for k, _ in sorted(comunes)], veces[1][1]
    def segunda(s, w, texto, mal, palabras):
        """Segunda escucha de lo que sonó mal: solo ese trozo, con más o menos margen y con la voz algo más aguda o más lenta (las muy graves y los años largos se le escapan enteros).
        Como no usa diccionario, un «ventin» sigue sonando «bentin» en todas; lo bien dicho se entiende en alguna. palabras: [(palabra con letras, ini, fin)] de un transcriptor, solo para saber dónde está."""
        import difflib, librosa
        lim = lambda p: unicodedata.normalize('NFD', p.lower()).encode('ascii', 'ignore').decode()
        pal = re.findall(r"[a-záéíóúüñ]+", texto.lower()); oye = [(lim(q), a, b) for p, a, b in palabras for q in re.findall(r"[a-záéíóúüñ]+", p.lower())]; usados, idx, bien = set(), [], []
        for m in mal:
            k = next((i for i, p in enumerate(pal) if p == m[0] and i not in usados), None); usados.add(k); idx.append(k)
        A, B = [lim(p) for p in pal], [o[0] for o in oye]; de = {i + k: j + k for i, j, n in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks() for k in range(n)}
        w = np.asarray(w, np.float32); w = w / max(1e-6, np.abs(w).max()) * .7; r = np.random.default_rng(1)
        for m, k in zip(mal, idx):
            if k is None: continue
            # la palabra con una vecina a cada lado; si el año va en una sola pieza, todo el año
            i = k; j = k
            while i > 0 and (i - 1) in de and i in de and oye[de[i - 1]][1:] == oye[de[i]][1:]: i -= 1
            while j + 1 < len(pal) and (j + 1) in de and j in de and oye[de[j + 1]][1:] == oye[de[j]][1:]: j += 1
            i, j = max(0, i - 1), min(len(pal) - 1, j + 1); q = lambda k, c, d: oye[de[k]][c] if k in de else d
            a, b = q(i, 1, None), q(j, 2, None)
            if a is None: a = next((oye[de[x]][2] for x in range(i, -1, -1) if x in de), 0)
            if b is None: b = next((oye[de[x]][1] for x in range(j, len(pal)) if x in de), len(w) / 16000)
            ok = False
            for tono, vel in ((0, 1), (4, 1), (0, .8), (7, 1), (4, .85), (-3, 1)):
                for g in (.05, .2, .4):
                    x = w[max(0, int((a - g) * 16000)):int((b + g) * 16000)]
                    if len(x) < 3000: continue
                    if tono: x = librosa.effects.pitch_shift(x, sr=16000, n_steps=tono)
                    if vel != 1: x = librosa.effects.time_stretch(x, rate=vel)
                    y = np.pad(x, 6000); f, _ = s._una(y + r.normal(0, .002, len(y)).astype(np.float32), ' '.join(pal[i:j + 1]), .34)
                    if (k - i) not in f: ok = True; break
                if ok: break
            if not ok: bien.append(m)
        return bien
    def _una(s, w, texto, umbral):
        pal = re.findall(r"[a-záéíóúüñ]+", texto.lower()); esp, de = [], []
        for k, p in enumerate(pal):
            for c in g2p(p): esp.append(c); de.append(k)
        # vocales iguales seguidas entre palabras se funden al hablar («va a hacer»)
        oid = [c for c in s.oye(w) if c != ' ']; par, sobra = alinea(esp, oid); mal = {}
        for k, p in enumerate(pal):
            ix = [i for i, d in enumerate(de) if d == k]
            if not ix: continue
            c = 0
            for i in ix:
                x = par[i][1]
                if par[i][0] == '' and ((i and esp[i - 1] == esp[i]) or (i + 1 < len(esp) and esp[i + 1] == esp[i])): x = 0
                elif par[i][0] == '' and i == ix[0] and i and esp[i] in VOC and esp[i - 1] in VOC: x *= .5
                c += x
            c += sum(.9 * sobra[i] for i in ix[1:]); v = [i for i in ix if esp[i] in VOC and par[i][0] == '' and par[i][1] == 1.0 and not (i and esp[i - 1] == esp[i]) and i != ix[0]]
            g = c / len(ix)
            if g > umbral and c >= .95 or (len(v) >= 1 and len(ix) >= 4 and c >= 1.0): mal[k] = (p, ''.join(par[i][0] for i in ix), round(g, 2))
            # los números en «veinti-»: la i del medio se tiene que oír entera («ventin», «veintcuatro» y «veinte cuatro» no valen)
            elif p.startswith('veinti') and not ''.join(par[i][0] for i in ix).startswith('beinti'): mal[k] = (p, ''.join(par[i][0] for i in ix), 1.0)
        cola = sobra[len(esp)]
        if cola >= 2: mal[len(pal)] = (('(final)', 'sobran ' + str(cola) + ' sonidos', 1.0))
        if sobra[0] >= 2: mal[-1] = (('(principio)', 'sobran ' + str(sobra[0]) + ' sonidos', 1.0))
        return mal, ''.join(oid)
def pausas(w, sr=16000):
    """Silencios de más de 0,9 s, cortes en seco (la voz pasa de golpe a silencio; los cierres de p, t y k duran menos de 0,12 s y son naturales) y finales comidos."""
    import librosa
    r = librosa.feature.rms(y=w, frame_length=400, hop_length=160)[0]; db = 20 * np.log10(np.maximum(r, 1e-6)); ref = np.percentile(db, 95); call = db < ref - 35; out = []; i = 0
    while i < len(call):
        if call[i]:
            j = i
            while j < len(call) and call[j]: j += 1
            if i > 3 and j < len(call) - 3:
                if (j - i) / 100 > .9: out.append((round(i / 100, 2), f'silencio de {(j - i) / 100:.1f} s'))
                if j - i > 12 and db[i - 2] > ref - 14 and db[i - 4] - db[i + 1] > 25: out.append((round(i / 100, 2), 'corte en seco'))
            i = j
        else: i += 1
    # la grabación se acaba con la voz todavía sonando: a la última sílaba le falta su caída (lo natural son 0,1 s o más)
    r = librosa.feature.rms(y=w, frame_length=320, hop_length=80)[0]; db = 20 * np.log10(np.maximum(r, 1e-6)); u = np.nonzero(db > np.percentile(db, 95) - 22)[0]
    if len(u) and (len(db) - u[-1]) * 5 < 90: out.append((round(len(w) / sr, 2), 'final comido'))
    return out
if __name__ == '__main__':
    import librosa; y, _ = librosa.load(sys.argv[1], sr=16000); o = Oido(); print(o.revisa(y, sys.argv[2])); print(pausas(y))
