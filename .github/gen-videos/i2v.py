# Imagen → vídeo con Wan 2.2 I2V 14B (Apache 2.0) a través de un Space público de Hugging Face (ZeroGPU).
# Anima una lámina en acuarela (primer fotograma) siguiendo una indicación de movimiento.
# Uso: python3 i2v.py <imagen> <salida.mp4> "<movimiento>" [segundos] [semilla]
import os, shutil, sys
from gradio_client import Client, handle_file

ESPACIOS = [s for s in os.environ.get('ESPACIOS', 'zerogpu-aoti/wan2-2-fp8da-aoti-faster').split(',') if s]
ESTILO = ('Soft watercolor illustration animation, the same woman, same clothes, same plain light background, '
          'locked static camera, full body always visible, smooth slow natural motion, anatomically correct. ')
NEG = ('camera movement, zoom, pan, cut, scene change, extra limbs, extra person, deformed hands, morphing face, '
       'text, watermark, photorealistic, 3d render, flicker, blurry, cropped body')

def animar_modal(img, salida, mov, seg, semilla):
    import modal
    f = modal.Cls.from_name('querencia-wan', 'Wan14' if os.environ.get('MODELO') == '14b' else 'Wan')()
    mp4 = f.animar.remote(open(img, 'rb').read(), ESTILO + mov, NEG, float(seg), int(semilla))
    open(salida, 'wb').write(mp4); print('ok (Modal)', salida, flush=True); return True

def animar(img, salida, mov, seg=3.0, semilla=42):
    if os.environ.get('MODAL_TOKEN_ID'):
        try: return animar_modal(img, salida, mov, seg, semilla)
        except Exception as e: print('Modal falla, pruebo los Spaces:', repr(e)[:300], flush=True)
    ultimo = None
    for esp in ESPACIOS:
        try:
            c = Client(esp, token=os.environ.get('HF_TOKEN') or None, verbose=False)
            api = c.view_api(return_format='dict', print_info=False)
            nombre = next(iter(api['named_endpoints']))
            params = [p['parameter_name'] for p in api['named_endpoints'][nombre]['parameters']]
            print('Space', esp, nombre, params, flush=True)
            valores = {'input_image': handle_file(img), 'prompt': ESTILO + mov, 'steps': 6, 'negative_prompt': NEG,
                       'duration_seconds': seg, 'guidance_scale': 1, 'guidance_scale_2': 1, 'seed': semilla, 'randomize_seed': False}
            r = c.predict(**{k: v for k, v in valores.items() if k in params}, api_name=nombre)
            v = r[0] if isinstance(r, (list, tuple)) else r
            if isinstance(v, dict): v = v.get('video') or v.get('path')
            shutil.copy(v, salida); print('ok', salida, flush=True); return True
        except Exception as e:
            ultimo = e; print('falla', esp, repr(e)[:300], flush=True)
    raise SystemExit(f'ningún Space respondió: {ultimo!r:.300}')

if __name__ == '__main__':
    a = sys.argv[1:]
    animar(a[0], a[1], a[2], float(a[3]) if len(a) > 3 else 3.0, int(a[4]) if len(a) > 4 else 42)
