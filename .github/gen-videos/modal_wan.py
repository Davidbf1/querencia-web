# Wan 2.2 TI2V 5B (Apache 2.0) en Modal: imagen + indicación de movimiento → vídeo en acuarela. GPU de 48 GB, sin cola ni cuota.
# Despliegue: modal deploy modal_wan.py   (con MODAL_TOKEN_ID y MODAL_TOKEN_SECRET en el entorno)
import modal

app = modal.App('querencia-wan')
volumen = modal.Volume.from_name('querencia-modelos', create_if_missing=True)
imagen = (modal.Image.debian_slim(python_version='3.11')
          .pip_install('torch==2.7.1', 'diffusers>=0.35.1', 'transformers>=4.51', 'accelerate', 'ftfy', 'sentencepiece',
                       'imageio', 'imageio-ffmpeg', 'pillow', 'numpy')
          .env({'HF_HOME': '/modelos'}))
MODELO = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'

@app.cls(image=imagen, gpu='L40S', volumes={'/modelos': volumen}, timeout=1200, scaledown_window=300, max_containers=4)
class Wan:
    @modal.enter()
    def cargar(self):
        import torch
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
        vae = AutoencoderKLWan.from_pretrained(MODELO, subfolder='vae', torch_dtype=torch.float32)
        self.pipe = WanImageToVideoPipeline.from_pretrained(MODELO, vae=vae, torch_dtype=torch.bfloat16).to('cuda')
        volumen.commit()

    @modal.method()
    def animar(self, png: bytes, prompt: str, negativo: str, segundos: float = 4.0, semilla: int = 42, lado: int = 704, pasos: int = 40) -> bytes:
        import io, tempfile, torch
        from PIL import Image
        from diffusers.utils import export_to_video
        img = Image.open(io.BytesIO(png)).convert('RGB')
        # Cuadrado, múltiplo de 32 (el VAE comprime 16×16×4).
        img = img.resize((lado, lado))
        n = int(round(segundos * 24)); n = (n // 4) * 4 + 1
        frames = self.pipe(image=img, prompt=prompt, negative_prompt=negativo, height=lado, width=lado, num_frames=n,
                           guidance_scale=5.0, num_inference_steps=pasos, generator=torch.Generator('cuda').manual_seed(semilla)).frames[0]
        with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
            export_to_video(frames, f.name, fps=24)
            return open(f.name, 'rb').read()


# Wan 2.2 I2V A14B: mucho más fiel a la indicación de movimiento (dos expertos de 14B; necesita 80 GB).
MODELO14 = 'Wan-AI/Wan2.2-I2V-A14B-Diffusers'

@app.cls(image=imagen, gpu='H100', volumes={'/modelos': volumen}, timeout=1800, scaledown_window=300, max_containers=3)
class Wan14:
    @modal.enter()
    def cargar(self):
        import torch
        from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
        vae = AutoencoderKLWan.from_pretrained(MODELO14, subfolder='vae', torch_dtype=torch.float32)
        self.pipe = WanImageToVideoPipeline.from_pretrained(MODELO14, vae=vae, torch_dtype=torch.bfloat16).to('cuda')
        volumen.commit()

    @modal.method()
    def animar(self, png: bytes, prompt: str, negativo: str, segundos: float = 5.0, semilla: int = 42, lado: int = 640, pasos: int = 40) -> bytes:
        import io, tempfile, torch
        from PIL import Image
        from diffusers.utils import export_to_video
        img = Image.open(io.BytesIO(png)).convert('RGB').resize((lado, lado))
        n = int(round(segundos * 16)); n = (n // 4) * 4 + 1
        frames = self.pipe(image=img, prompt=prompt, negative_prompt=negativo, height=lado, width=lado, num_frames=n,
                           guidance_scale=3.5, num_inference_steps=pasos, generator=torch.Generator('cuda').manual_seed(semilla)).frames[0]
        with tempfile.NamedTemporaryFile(suffix='.mp4') as f:
            export_to_video(frames, f.name, fps=16)
            return open(f.name, 'rb').read()
