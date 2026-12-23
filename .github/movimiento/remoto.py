"""Lee tensores sueltos de un .safetensors de Hugging Face sin guardarlo en disco."""
import json, struct, time, urllib.request, numpy as np, torch
from concurrent.futures import ThreadPoolExecutor
DT = {'F32': torch.float32, 'F16': torch.float16, 'BF16': torch.bfloat16, 'I64': torch.int64, 'I32': torch.int32, 'U8': torch.uint8}
def trozo(url, a, b):
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Range': f'bytes={a}-{b - 1}'}), timeout=60) as r:
                d = r.read()
            if len(d) == b - a: return d
        except Exception as e:
            if k == 5: raise
        time.sleep(1 + 2 * k)
class Remoto:
    def __init__(s, repo, f):
        s.url = f'https://huggingface.co/{repo}/resolve/main/{f}'; n = struct.unpack('<Q', trozo(s.url, 0, 8))[0]; s.h = json.loads(trozo(s.url, 8, 8 + n)); s.h.pop('__metadata__', None); s.o = 8 + n
    def bruto(s, a, b, P=16 << 20):
        c = [(x, min(x + P, b)) for x in range(a, b, P)]
        with ThreadPoolExecutor(8) as p: return bytearray(b''.join(p.map(lambda q: trozo(s.url, s.o + q[0], s.o + q[1]), c)))
    def lee(s, k, filas=None):
        m = s.h[k]; a, b = m['data_offsets']; t = DT[m['dtype']]; f = m['shape']
        if filas is None: return torch.frombuffer(s.bruto(a, b), dtype=t).reshape(f)
        w = (b - a) // f[0]
        with ThreadPoolExecutor(8) as p: return torch.stack(list(p.map(lambda i: torch.frombuffer(bytearray(trozo(s.url, s.o + a + i * w, s.o + a + (i + 1) * w)), dtype=t), filas))).reshape(len(filas), *f[1:])
    def varios(s, ks):
        """Tensores seguidos en el fichero, de una sola vez."""
        ks = sorted(ks, key=lambda k: s.h[k]['data_offsets'][0]); o = {}; g = []
        for k in ks:
            a, b = s.h[k]['data_offsets']
            if g and a == g[-1][2] and b - g[-1][1] < 6e8: g[-1][0].append(k); g[-1][2] = b
            else: g.append([[k], a, b])
        for K, a, b in g:
            d = s.bruto(a, b)
            for k in K: x, y = s.h[k]['data_offsets']; o[k] = torch.frombuffer(d, dtype=DT[s.h[k]['dtype']], count=(y - x) // DT[s.h[k]['dtype']].itemsize, offset=x - a).reshape(s.h[k]['shape']).clone()
        return o
