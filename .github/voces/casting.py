# Audición de voces nuevas (sintéticas, creadas con una descripción; no se imita a nadie real).
# Uso: python casting.py <motor: vox|qwen> <papel 0..5>. Deja casting/<motor>-<papel>-<toma>.wav y .json con medidas.
import sys, os, json, re, time, unicodedata, numpy as np, soundfile as sf, torch, librosa
motor, k = sys.argv[1], int(sys.argv[2])
ES = 'native speaker of Castilian Spanish from Spain, clear Madrid pronunciation, no foreign accent'
PAPELES = [
 ('noche', 'meditaciones y sueño', f'Man in his forties, {ES}. Very deep, dark, velvety bass voice with chest resonance and a little breath. Mystical and hypnotic, like someone telling a secret by a fire at night. Slow, with meaningful pauses; the melody rises and falls, some words almost whispered, others full and warm.',
  'Cierra los ojos un momento. ¿Lo oyes? Debajo de todo ese ruido hay un silencio antiguo, que lleva años esperándote. No tienes que ir a buscarlo. Solo deja que se acerque... despacio... como se acerca la marea cuando nadie la mira. Y entonces, sin hacer nada, respiras. Y algo dentro de ti, por fin, se sienta a descansar.'),
 ('luna', 'meditación, yoga y mindfulness', f'Woman in her late thirties, {ES}. Deep, smoky, velvety contralto voice, intimate and enveloping. Mystical storyteller, serene but magnetic. Slow, with expressive changes of pitch, soft breaths and pauses that create expectation; tender smile in the voice at the end of some sentences.',
  'Hay un lugar en tu cuerpo que siempre está en calma. Aunque hoy haya sido un día largo. Aunque no te lo creas. Lleva la mano al pecho... ahí. ¿Notas cómo se mueve? Ese vaivén te acompaña desde el primer día de tu vida, y nunca te ha pedido nada. Quédate un poco. Vamos a escucharlo juntos.'),
 ('misterio', 'psicología e historias', f'Man in his fifties, {ES}. Deep baritone, warm and mysterious, master storyteller. He builds intrigue: lowers his voice before a revelation, speeds up slightly with curiosity, stops, and then delivers the key sentence slowly. Very varied intonation, captivating, never monotonous.',
  'En mil novecientos cincuenta y nueve, tres hombres que decían ser la misma persona se encontraron en la misma habitación. Ninguno mentía. ¿Cómo reaccionarías tú, si alguien te asegurara, mirándote a los ojos, que es quien tú crees ser? Lo que ocurrió después cambió nuestra manera de entender la mente. Y empieza, curiosamente, con un silencio.'),
 ('cerebro', 'cerebro y ciencia', f'Woman in her forties, {ES}. Low, rich, elegant documentary narrator voice, full of wonder and curiosity. Intriguing and calm at the same time. Wide pitch range: rises with amazement, falls into a deep confident tone, emphasises key words, natural pauses.',
  'Ahora mismo, mientras me escuchas, ochenta y seis mil millones de neuronas están decidiendo qué merece tu atención. Y la mayor parte de lo que ocurre ahí dentro... no lo sabrás nunca. ¿No es extraño? Llevas toda la vida viviendo en una casa que apenas conoces. Hoy vamos a abrir una de sus puertas.'),
 ('cuento', 'cuentos para dormir', f'Mature woman, about fifty, {ES}. Deep, warm, slightly husky voice, like an ancient storyteller. Gentle, magical and soothing, with great variety of tones: wonder, tenderness, mystery. Unhurried, soft endings.',
  'Dicen que, al final del valle, vivía un farero que no tenía mar. Cada noche encendía su luz igualmente. Los vecinos se reían de él. Hasta que una madrugada de niebla, muy lejos, alguien levantó la vista... y encontró el camino a casa. Desde entonces, nadie volvió a preguntarle para qué servía un faro sin mar.'),
 ('fuerza', 'gimnasio y programas', f'Man in his thirties, {ES}. Deep, resonant, close and confident voice. Calm strength: encouraging without shouting, warm, with energy that grows and then settles. Expressive intonation, clear rhythm, sincere.',
  'No has venido a demostrar nada. Has venido a sentirte vivo. Coloca bien los pies, nota el suelo. Coge aire... y baja despacio, como si el tiempo fuera tuyo. ¡Eso es! ¿Ves? Había más fuerza ahí de la que pensabas. Descansa. Suelta los hombros. La siguiente la hacemos juntos, sin prisa.'),
 # Segunda vuelta (24-dic): la 6 sonaba a inglesa y la 8 iba deprisa. La descripción va en español para que el acento también lo sea.
 ('cerebrob', 'cerebro y ciencia', 'Mujer española de unos cuarenta y cinco años, nacida en Valladolid. Acento castellano puro de España, erres y ces bien marcadas, vocales limpias y cortas, sin ningún deje extranjero. Voz grave, aterciopelada y profunda, de narradora de documentales de Televisión Española. Habla despacio, con asombro y misterio: sube cuando algo la maravilla, baja a un tono hondo y seguro en lo importante, y deja pausas naturales.',
  'Ahora mismo, mientras me escuchas, ochenta y seis mil millones de neuronas están decidiendo qué merece tu atención. Y la mayor parte de lo que ocurre ahí dentro... no lo sabrás nunca. ¿No es extraño? Llevas toda la vida viviendo en una casa que apenas conoces. Hoy vamos a abrir una de sus puertas.'),
 ('cerebroc', 'cerebro y ciencia', 'Hombre español de unos cincuenta años, de Salamanca. Acento castellano puro de España, sin ningún deje extranjero. Voz de barítono, honda, cálida y elegante, de divulgador científico que cuenta un secreto asombroso. Habla sin prisa, con muchos cambios de tono: curiosidad, sorpresa, calma. Pausas naturales.',
  'Ahora mismo, mientras me escuchas, ochenta y seis mil millones de neuronas están decidiendo qué merece tu atención. Y la mayor parte de lo que ocurre ahí dentro... no lo sabrás nunca. ¿No es extraño? Llevas toda la vida viviendo en una casa que apenas conoces. Hoy vamos a abrir una de sus puertas.'),
 ('fuerzab', 'gimnasio y programas', 'Hombre español de unos cuarenta años, de Madrid. Acento castellano de España. Voz grave, profunda, con cuerpo y muy tranquila, de entrenador que lleva veinte años enseñando con paciencia. Habla muy despacio, dejando tiempo para hacer cada movimiento, con pausas largas entre frases. Cercano, firme y cálido; anima sin gritar y sin acelerarse nunca.',
  'No has venido a demostrar nada. Has venido a sentirte vivo. Coloca bien los pies... nota el suelo. Toma aire. Y ahora, baja despacio, como si el tiempo fuera tuyo. Eso es. ¿Ves? Había más fuerza ahí de la que pensabas. Descansa. Suelta los hombros. La siguiente la hacemos juntos, sin prisa.'),
 ('fuerzac', 'gimnasio y programas', 'Voz femenina, inconfundiblemente de mujer: una mujer española de unos treinta y ocho años, de Madrid. Acento castellano de España. Contralto cálida, con cuerpo, serena y con fuerza por dentro, de entrenadora que cuida a quien entrena. Habla despacio, con pausas para hacer cada movimiento, y cambia de tono: firme al indicar, cálida al animar. Nunca grita ni corre.',
  'No has venido a demostrar nada. Has venido a sentirte bien. Coloca bien los pies... nota el suelo. Toma aire. Y ahora, baja despacio, como si el tiempo fuera tuyo. Eso es. ¿Ves? Había más fuerza ahí de la que pensabas. Descansa. Suelta los hombros. La siguiente la hacemos juntos, sin prisa.'),
 # Una voz de mujer y otra de hombre en cada sección (24-dic).
 ('psicomujer', 'psicología e historias', 'Voz femenina, inconfundiblemente de mujer: una mujer española de unos cuarenta y cinco años, de Burgos. Acento castellano puro de España. Contralto aterciopelada, envolvente, con algo de misterio, de gran contadora de historias reales. Crea intriga: baja la voz antes de una revelación, se detiene, y dice despacio la frase importante. Mucha variedad de tonos, nunca monótona. Sin prisa.',
  'En mil novecientos cincuenta y nueve, tres hombres que decían ser la misma persona se encontraron en la misma habitación. Ninguno mentía. ¿Cómo reaccionarías tú, si alguien te asegurara, mirándote a los ojos, que es quien tú crees ser? Lo que ocurrió después cambió nuestra manera de entender la mente. Y empieza, curiosamente, con un silencio.'),
 ('cuentohombre', 'cuentos para dormir', 'Hombre español de unos sesenta años, de un pueblo de Segovia. Acento castellano puro de España. Voz muy grave, ronca y tierna, de abuelo que cuenta un cuento junto a la chimenea. Habla despacio, con asombro, ternura y misterio, y va bajando la voz al final de cada frase. Pausas largas y naturales.',
  'Dicen que, al final del valle, vivía un farero que no tenía mar. Cada noche encendía su luz igualmente. Los vecinos se reían de él. Hasta que una madrugada de niebla, muy lejos, alguien levantó la vista... y encontró el camino a casa. Desde entonces, nadie volvió a preguntarle para qué servía un faro sin mar.'),
 ('yogahombre', 'yoga, meditación y mindfulness', 'Hombre español de unos cuarenta y cinco años, de Madrid. Acento castellano de España. Voz grave, suave y cálida, serena y magnética, de profesor de yoga. Habla muy despacio, acompañando la respiración, con cambios de tono delicados y pausas largas. Transmite calma y cercanía.',
  'Siéntate como te resulte cómodo. Deja que la espalda crezca, sin tensarla. Al inspirar, los brazos suben... y al soltar el aire, bajan contigo. No busques la postura perfecta. Busca la que hoy te cuida. Ahí. Quédate tres respiraciones más, y nota cómo el cuerpo, poco a poco, te hace sitio.'),
 ('cocinamujer', 'cocina y comer bien', 'Voz femenina, inconfundiblemente de mujer: una mujer española de unos cuarenta y cinco años, de San Sebastián. Acento castellano de España. Contralto cálida y sabrosa, cercana, con una sonrisa. Habla sin prisa, disfrutando de cada palabra, con cambios de tono naturales, como si cocinara contigo en casa.',
  'Escucha la sartén. Cuando el aceite empieza a susurrar, es el momento. Echa la cebolla, y no la toques. Dale diez minutos de paciencia. Verás que primero llora, luego se rinde, y al final se vuelve dulce. ¿Lo hueles? Eso que está pasando ahora mismo en tu cocina es lo que llamamos hogar.'),
 ('cocinahombre', 'cocina y comer bien', 'Hombre español de unos cincuenta años, de Madrid. Acento castellano de España. Voz grave, redonda, cálida y alegre, de cocinero tranquilo que disfruta enseñando. Habla sin prisa, con cambios de tono naturales, buen humor y pausas.',
  'Escucha la sartén. Cuando el aceite empieza a susurrar, es el momento. Echa la cebolla, y no la toques. Dale diez minutos de paciencia. Verás que primero llora, luego se rinde, y al final se vuelve dulce. ¿Lo hueles? Eso que está pasando ahora mismo en tu cocina es lo que llamamos hogar.')]
quien, para, desc, texto = PAPELES[k]
torch.set_num_threads(os.cpu_count()); T0 = time.time()
if motor == 'vox':
    from voxcpm import VoxCPM
    m = VoxCPM.from_pretrained('openbmb/VoxCPM2', load_denoiser=False); SR = m.tts_model.sample_rate
    hacer = lambda s: np.asarray(m.generate(text=f'({desc}){texto}', cfg_value=2.0, inference_timesteps=10), np.float32)
else:
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign', device_map='cpu', dtype=torch.bfloat16 if 'avx512_bf16' in open('/proc/cpuinfo').read() else torch.float32); SR = 24000
    def hacer(s):
        global SR
        w, SR = m.generate_voice_design(text=texto, language='Spanish', instruct=desc); return np.asarray(w[0], np.float32)
print('cargado', round(time.time() - T0), 's', flush=True)
os.makedirs('casting', exist_ok=True)
for toma in range(int(os.environ.get('TOMAS', 3))):
    if time.time() - T0 > 90 * 60: break
    t1 = time.time(); torch.manual_seed(100 + toma * 37 + k); w = hacer(toma)
    f = f'casting/{motor}-{k}{quien}-{toma}'; sf.write(f + '.wav', w, SR, subtype='PCM_16')
    print(f, f'{time.time() - t1:.0f}s para {len(w) / SR:.1f}s', flush=True)
    json.dump({'quien': quien, 'para': para, 'motor': motor, 'texto': texto, 'dur': len(w) / SR, 'coste': time.time() - t1}, open(f + '.json', 'w'), ensure_ascii=False)
# Medidas: si se entiende, cuánto varía el tono y cómo de grave es.
del m
from faster_whisper import WhisperModel
import glob, difflib
wm = WhisperModel('small', device='cpu', compute_type='int8')
norm = lambda s: re.sub(r'[^a-z0-9 ]', ' ', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()).split()
for j in sorted(glob.glob('casting/*.json')):
    d = json.load(open(j)); y, sr = librosa.load(j[:-5] + '.wav', sr=16000); seg, info = wm.transcribe(y, beam_size=1); t = ' '.join(s.text for s in seg)
    f0, v, _ = librosa.pyin(y, fmin=55, fmax=420, sr=sr); f0 = f0[~np.isnan(f0)]; st = 12 * np.log2(f0 / np.median(f0))
    r = librosa.feature.rms(y=y)[0]; r = 20 * np.log10(r[r > r.max() * .03])
    d.update(oido=t, idioma=info.language, seguro=round(info.language_probability, 2), parecido=round(difflib.SequenceMatcher(None, norm(d['texto']), norm(t)).ratio(), 3), tono=round(float(np.median(f0))), variacion=round(float(st.std()), 2), recorrido=round(float(np.percentile(st, 95) - np.percentile(st, 5)), 1), fuerza=round(float(r.std()), 1))
    json.dump(d, open(j, 'w'), ensure_ascii=False); print(j, {x: d[x] for x in ('parecido', 'tono', 'variacion', 'recorrido', 'fuerza', 'dur', 'coste')}, flush=True)
