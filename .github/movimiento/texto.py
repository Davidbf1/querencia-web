"""texto.py <frases.json> <salida.pt>: codifica las órdenes de movimiento con el lector UMT5 capa a capa, sin guardarlo en disco."""
import json, sys, time, torch
from remoto import Remoto
from accelerate import init_empty_weights
from transformers import AutoTokenizer, UMT5EncoderModel, UMT5Config
F = json.load(open(sys.argv[1])); R = Remoto('Comfy-Org/Wan_2.1_ComfyUI_repackaged', 'split_files/text_encoders/umt5_xxl_fp16.safetensors')
D = 'engineerA314/Wan2.1-Fun-V1.1-1.3B-InP-Diffusers'; tk = AutoTokenizer.from_pretrained(D, subfolder='tokenizer'); c = UMT5Config.from_pretrained(D, subfolder='text_encoder')
with init_empty_weights(): M = UMT5EncoderModel(c)
E = M.encoder; ks = list(F); T = [tk(F[k], add_special_tokens=True).input_ids for k in ks]; ids = sorted({i for t in T for i in t})
emb = [k for k in R.h if 'shared' in k or 'embed_tokens' in k][0]; W = dict(zip(ids, R.lee(emb, ids).float())); H = [torch.stack([W[i] for i in t])[None] for t in T]
def pon(mod, pre):
    p = R.varios([k for k in R.h if k.startswith(pre)]); mod.load_state_dict({k[len(pre):]: v.float() for k, v in p.items()}, assign=True)
t0 = time.time(); torch.set_num_threads(4)
with torch.no_grad():
    for i, b in enumerate(E.block):
        pon(b, f'encoder.block.{i}.')
        for j, h in enumerate(H):
            m = torch.zeros(1, 1, h.shape[1], h.shape[1]); o = b(h, attention_mask=m); H[j] = o[0] if isinstance(o, (tuple, list)) else o
        b.to_empty(device='meta'); print(i, round(time.time() - t0), 's', flush=True)
    pon(E.final_layer_norm, 'encoder.final_layer_norm.')
    H = [E.final_layer_norm(h)[0].to(torch.bfloat16) for h in H]
torch.save(dict(zip(ks, H)), sys.argv[2]); print({k: (tuple(h.shape), round(float(h.float().std()), 3)) for k, h in zip(ks, H)})
