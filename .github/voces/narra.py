# Graba con las voces nuevas (Qwen3-TTS Base, Apache 2.0): el timbre de .github/voces/ref/nuevas/<voz>.wav, siempre el mismo.
# Ninguna toma sale sin pasar por el «oído»: cada palabra tiene que sonar como se escribe (oido.py), sin silencios raros ni finales cortados.
# Uso: python narra.py <lista.json | redes:<id>:<voz>> <trozo> <trozos> <salida>
# Lista: [{"voz": "1luna", "texto": "…"}]. Deja <salida>/<voz>/<sha1 de 16 letras>.ogg y, con lo que se oyó, .json. Lo que ya está en hechos.txt se salta.
import sys, os, json, re, hashlib, time, numpy as np, soundfile as sf, torch, librosa
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from dicho import dicho
from oido import Oido, pausas
que, k, n, sal = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
sha = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]; T0 = time.time(); MIN = float(os.environ.get('MINUTOS', 300)); TOMAS = int(os.environ.get('TOMAS', 6))
if que.startswith('redes:'):
    _, i, voz = que.split(':'); g = json.load(open(f'{D}/../redes/guiones.json')); L = [{'voz': voz, 'texto': e['texto']} for x in g if x['id'] == i for e in x['escenas']]
else: L = json.load(open(que if os.path.exists(que) else f'{D}/listas/{que}.json'))
hechos = set(open('hechos.txt').read().split()) if os.path.exists('hechos.txt') else set()
L = L[k * len(L) // n:(k + 1) * len(L) // n]      # trozos seguidos: el 0 lleva lo más urgente. Se parte ANTES de quitar lo hecho, para que ningún trozo se deje frases
L = [x for x in L if f"{x['voz']}/{sha(x['texto'])}" not in hechos or x.get('desde')]; print(len(L), 'frases', flush=True)
if not L: sys.exit()
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(os.cpu_count()); bf = 'avx512_bf16' in open('/proc/cpuinfo').read()
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16 if bf else torch.float32)
wm = WhisperModel('small', device='cpu', compute_type='int8'); o = Oido(); P = {}
def timbre(v):
    if v not in P: P[v] = m.create_voice_clone_prompt(ref_audio=f'{D}/ref/nuevas/{v}.wav', ref_text=json.load(open(f'{D}/ref/nuevas/{v}.json'))['texto'])
    return P[v]
def arregla(w, sr):
    """Quita el aire de los lados sin comerse el final: deja 60 ms antes, 180 ms después y una bajada suave."""
    _, (a, b) = librosa.effects.trim(w, top_db=45); w = w[max(0, a - int(.06 * sr)):min(len(w), b + int(.18 * sr))].copy(); f = int(.09 * sr); w[-f:] *= np.linspace(1, 0, f) ** 1.5; w[:int(.01 * sr)] *= np.linspace(0, 1, int(.01 * sr))
    return w
def nota(w16, t, dur):
    """Lo que está mal en una toma. Vacío: se puede publicar."""
    mal, _ = o.revisa(w16, t)
    if mal: mal = o.segunda(w16, t, mal, [(dicho(x.word), float(x.start), float(x.end)) for s in wm.transcribe(w16, language='es', word_timestamps=True)[0] for x in s.words])
    c = len(t); mal = [list(x) for x in mal] + [['(pausa)', p[1], 1.] for p in pausas(w16) if 'silencio' not in p[1] or float(re.search(r'[\d.]+', p[1])[0]) > 1.4]
    if not c / 24 <= dur <= c / 7.5 + 1.5: mal.append(['(ritmo)', f'{c / dur:.0f} letras por segundo', 1.])
    return mal
for x in L:
    if time.time() - T0 > MIN * 60: print('sin tiempo'); break
    t, v = dicho(x['texto']), x['voz']; best = None; t0 = time.time()
    for i in range(x.get('desde', 0), x.get('desde', 0) + TOMAS):      # «desde»: se repite aunque ya esté grabada, con tomas nuevas
        torch.manual_seed(1234 + i * 7919); w, sr = m.generate_voice_clone(text=t, language='Spanish', voice_clone_prompt=timbre(v)); w = arregla(np.asarray(w[0], np.float32), sr); dur = len(w) / sr
        mal = nota(librosa.resample(w, orig_sr=sr, target_sr=16000), t, dur); peso = sum(q[2] for q in mal)
        if best is None or peso < best[0]: best = (peso, w, mal, i)
        if not mal: break
    os.makedirs(f'{sal}/{v}', exist_ok=True); f = f"{sal}/{v}/{sha(x['texto'])}"; sf.write(f + '.wav', best[1], sr, subtype='PCM_16')
    os.system(f"ffmpeg -v error -y -i {f}.wav -c:a libopus -b:a 64k {f}.ogg && rm {f}.wav")
    json.dump({'texto': x['texto'], 'dicho': t, 'dur': round(len(best[1]) / sr, 2), 'toma': best[3], 'mal': best[2]}, open(f + '.json', 'w'), ensure_ascii=False)
    print('BIEN' if not best[2] else 'MAL ', v, f"toma {best[3] + 1}", round(len(best[1]) / sr, 1), 's en', round(time.time() - t0), 's |', x['texto'][:60], '|', best[2] or '', flush=True)
