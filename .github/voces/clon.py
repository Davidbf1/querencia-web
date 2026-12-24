# La voz elegida en la audición, fija para siempre: se graba cualquier texto con el mismo timbre (Qwen3-TTS Base, Apache 2.0).
# Prueba: python clon.py <papel 0..5>  -> casting/clon-<papel>-<modo>-<n>.wav con frases reales de la app y de las redes.
import sys, os, json, time, numpy as np, soundfile as sf, torch
k = int(sys.argv[1]); AQUI = os.path.dirname(os.path.abspath(__file__))
TOMA = [('0noche', 1), ('1luna', 1), ('2misterio', 0), ('3cerebro', 2), ('4cuento', 2), ('5fuerza', 2)][k]
REF = f'{AQUI}/ref/nuevas/{TOMA[0]}.wav'; TXT = json.load(open(f'{AQUI}/ref/nuevas/{TOMA[0]}.json'))['texto']
FRASES = ['Veintiún días. Seguro que lo has oído: repite algo veintiún días y ya es un hábito. Pues no.',
  'Una revisión de veinte estudios encontró algo muy distinto: entre cincuenta y nueve y sesenta y seis días. Y hubo quien tardó cuatro... y quien necesitó trescientos treinta y cinco.',
  'Entonces, si fallas el día veintidós, ¿has fracasado? No. Estás justo donde está casi todo el mundo.',
  'Siéntate como te resulte cómodo. Apoya los pies en el suelo. Y ahora, sin cambiar nada, escucha cómo respiras.']
from qwen_tts import Qwen3TTSModel
torch.set_num_threads(os.cpu_count()); bf = 'avx512_bf16' in open('/proc/cpuinfo').read()
m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-Base', device_map='cpu', dtype=torch.bfloat16 if bf else torch.float32)
os.makedirs('casting', exist_ok=True)
for modo in ('entero', 'timbre'):
    p = m.create_voice_clone_prompt(ref_audio=REF, ref_text=TXT, x_vector_only_mode=modo == 'timbre')
    for i, t in enumerate(FRASES):
        t0 = time.time(); torch.manual_seed(7 + i); w, sr = m.generate_voice_clone(text=t, language='Spanish', voice_clone_prompt=p)
        f = f'casting/clon-{TOMA[0]}-{modo}-{i}'; sf.write(f + '.wav', np.asarray(w[0], np.float32), sr, subtype='PCM_16')
        json.dump({'texto': t, 'dur': len(w[0]) / sr, 'coste': time.time() - t0, 'bf16': bf}, open(f + '.json', 'w'), ensure_ascii=False); print(f, round(len(w[0]) / sr, 1), 's en', round(time.time() - t0), flush=True)
