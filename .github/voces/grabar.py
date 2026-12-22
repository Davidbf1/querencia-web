# Graba frases sueltas con Chatterbox Multilingual (Resemble AI, MIT) en CPU. Uso: python grabar.py <voz> <trozo> <trozos>
# Lee textos.json; salta lo que ya esté en hechos.txt (sha1 de 16 letras); deja res/<voz>/<sha1>.ogg.
# Whisper comprueba cada frase: si no se entiende lo escrito o la duración es rara, se repite con otra semilla.
import sys, os, json, re, hashlib, time, unicodedata, numpy as np, soundfile as sf, torch, librosa
D = os.path.dirname(os.path.abspath(__file__)); voz, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
MIN = float(os.environ.get('MINUTOS', '300')); T0 = time.time()
sha = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]
hechos = set(open('hechos.txt').read().split()) if os.path.exists('hechos.txt') else set()
textos = [t for t in json.load(open(f'{D}/{os.environ.get("TEXTOS", "textos")}.json')) if sha(t) not in hechos][k::n]
print(len(textos), 'frases', flush=True)
if not textos: sys.exit()
torch.set_num_threads(os.cpu_count())
_load = torch.load; torch.load = lambda *a, **kw: _load(*a, **{**kw, 'map_location': 'cpu'})
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel
ref = None if voz == 'luna' else f'{D}/ref/{voz}.wav'
EX, CFG = (0.5, 0.5) if ref is None else (0.4, 0.4)
m = ChatterboxMultilingualTTS.from_pretrained(device='cpu')
if ref: m.prepare_conditionals(ref, exaggeration=EX)
flags = open('/proc/cpuinfo').read()
if 'amx_bf16' in flags or 'avx512_bf16' in flags:
    m.t3.tfmr.to(torch.bfloat16); _inf = m.t3.inference
    def inf(*a, **kw):
        with torch.autocast('cpu', dtype=torch.bfloat16): return _inf(*a, **kw)
    m.t3.inference = inf; print('bf16', flush=True)
wm = WhisperModel('small', device='cpu', compute_type='int8'); SR = m.sr
norm = lambda s: re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()).split()
def wer(a, b):
    a, b = norm(a), norm(b); d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1] / max(1, len(a))
from num2words import num2words
ROM = {'I': 'uno', 'II': 'dos', 'III': 'tres', 'IV': 'cuatro'}
LETRA = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'a be ce de e efe ge hache i jota ca ele eme ene o pe cu erre ese te u uve doble equis i_griega ceta'.replace('uve doble', 'uve uve_doble').split()))
# Siglas que se leen como palabra; las demás se deletrean.
PALABRA = {'TAC': 'tac', 'TOC': 'toc', 'REM': 'rem', 'MEG': 'meg', 'PET': 'pet', 'GABA': 'gaba', 'AUDIT': 'áudit', 'SCOFF': 'scof', 'WHO': 'who', 'LOUD': 'laud', 'BIG': 'big', 'SNARE': 'esnér', 'PIR': 'pir', 'SPECT': 'espect', 'TEPT': 'tept', 'ANAR': 'anar', 'NASA': 'nasa', 'FLAIR': 'fler', 'OM': 'om', 'LAM': 'lam', 'VAM': 'vam', 'RAM': 'ram', 'YAM': 'yam', 'HAM': 'jam', 'ACT': 'act', 'ISRS': 'i ese erre ese', 'WHO-5': 'who cinco'}
def dicho(t):
    # Lo que se le da a la voz: cifras, siglas y números romanos con letras (la clave del archivo sigue siendo el texto original).
    t = re.sub(r'\b(guerrero) (I{1,3})\b', lambda m: f'{m[1]} {ROM[m[2]]}', t, flags=re.I)
    t = re.sub(r'\bsiglo XX\b', 'siglo veinte', t); t = re.sub(r'\bsiglo XVI\b', 'siglo dieciséis', t)
    t = t.replace('EE. UU.', 'Estados Unidos').replace('EE UU', 'Estados Unidos').replace(' – ', ', ').replace('–', ', ').replace('0,5', 'cero coma cinco')
    t = re.sub(r'(?<=\d)[.](?=\d{3}\b)', '', t); t = re.sub(r'(\d+) ?%', r'\1 por ciento', t); t = re.sub(r'\b024\b', 'cero veinticuatro', t); t = re.sub(r'\b0(\d\d)\b', r'cero \1', t)
    t = re.sub(r'(\d+)-(\d+)', r'\1 a \2', t).replace('×', ' por ').replace(' · ', ', ')
    def sigla(m):
        w = m[0]
        return PALABRA.get(w) or ' '.join(LETRA.get(c, c).replace('_', ' ') for c in w)
    t = re.sub(r'\b[A-Z]{2,}(?![a-záéíóú])', sigla, t); t = re.sub(r'(?<=[a-z])-(?=[\dA-Z])', ' ', t)
    return re.sub(r'\d+', lambda m: num2words(int(m[0]), lang='es'), t)
def una(t):
    t = dicho(t)
    best = None
    for i in range(5):
        torch.manual_seed(1234 + i * 7919)
        w = m.generate(t, language_id='es', exaggeration=EX, cfg_weight=CFG).squeeze(0).cpu().numpy()
        w, _ = librosa.effects.trim(w, top_db=40); dur, c = len(w) / SR, len(t)
        txt = ' '.join(s.text for s in wm.transcribe(librosa.resample(w, orig_sr=SR, target_sr=16000), language='es', beam_size=1)[0])
        e = wer(t, dicho(txt)); mal = not (c / 32 <= dur <= c / 7 + 1.0)
        if best is None or e + mal < best[0]: best = (e + mal, w, txt)
        if e <= 0.12 and not mal: break
    return best
def trozos(t, maxc=240):
    out, cur = [], ''
    for f in re.split(r'(?<=[.!?…:;])\s+', t):
        if cur and len(cur) + len(f) + 1 > maxc: out.append(cur); cur = f
        else: cur = (cur + ' ' + f).strip()
    return out + [cur]
sal = f'res/{voz}'; os.makedirs(sal, exist_ok=True)
for i, t in enumerate(textos):
    if time.time() - T0 > MIN * 60: print('sin tiempo'); break
    t1 = time.time(); ps = [una(x) for x in trozos(t)]; s5 = np.zeros(int(.05 * SR), np.float32)
    w = np.concatenate([s5] + [x for p in ps for x in (p[1], np.zeros(int(.25 * SR), np.float32))][:-1] + [s5]).astype(np.float32)
    f = f'{sal}/{sha(t)}'; sf.write(f + '.ogg', w, SR, format='OGG', subtype='VORBIS')
    nota = max(p[0] for p in ps); json.dump({'t': t, 'nota': round(nota, 3), 'oido': ' '.join(p[2] for p in ps)}, open(f + '.json', 'w'), ensure_ascii=False)
    print(f'{i + 1}/{len(textos)} {time.time() - t1:.0f}s/{len(w) / SR:.1f}s nota={nota:.2f} {t[:50]}', flush=True)
