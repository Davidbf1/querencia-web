# Graba con Kokoro (Apache 2.0) o Piper (MIT) las frases de textos.json, con el mismo formato que grabar.py: res/<voz>/<sha1>.ogg
# Uso: python grabar_rapida.py <voz> <parte> <partes>
import hashlib, json, os, sys, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dicho import dicho
voz, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); D = os.path.dirname(os.path.abspath(__file__))
sha = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]
hechos = set(open('hechos.txt').read().split()) if os.path.exists('hechos.txt') else set()
textos = [t for t in json.load(open(f'{D}/{os.environ.get("TEXTOS") or "textos"}.json'))[k::n] if sha(t) not in hechos]
KOK = {'brisa': 0.88, 'alex': 0.85, 'santi': 0.85}
PIP = {'sara': ('es_ES-sharvard-medium', 1), 'pablo': ('es_ES-sharvard-medium', 0), 'david': ('es_ES-davefx-medium', None), 'daniela': ('es_AR-daniela-high', None), 'mateo': ('es_MX-claude-high', None)}
if voz in KOK:
    from kokoro_onnx import Kokoro
    m = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin'); V = m.get_voice_style
    st = {'brisa': lambda: 0.6 * V('ef_dora') + 0.4 * V('ff_siwis'), 'alex': lambda: V('em_alex'), 'santi': lambda: V('em_santa')}[voz]()
    def habla(t): a, sr = m.create(t, voice=st, speed=KOK[voz], lang='es'); return np.asarray(a, np.float32), sr
else:
    from piper import PiperVoice, SynthesisConfig
    f, h = PIP[voz]; m = PiperVoice.load(f'{f}.onnx'); cfg = SynthesisConfig(speaker_id=h, length_scale=1.15)
    def habla(t): return np.concatenate([np.asarray(c.audio_float_array, np.float32) for c in m.synthesize(t, syn_config=cfg)]), m.config.sample_rate
os.makedirs(f'res/{voz}', exist_ok=True)
for i, t in enumerate(textos):
    w, sr = habla(dicho(t)); y = np.where(np.abs(w) > .006)[0]                     # sin silencios de más en los bordes
    w = w[max(0, y[0] - int(.05 * sr)):y[-1] + int(.12 * sr)] if len(y) else w
    sf.write(f'res/{voz}/{sha(t)}.ogg', w, sr, format='OGG', subtype='VORBIS'); json.dump({'t': t, 'nota': 0}, open(f'res/{voz}/{sha(t)}.json', 'w'), ensure_ascii=False)
    if i % 100 == 0: print(i, len(textos), flush=True)
