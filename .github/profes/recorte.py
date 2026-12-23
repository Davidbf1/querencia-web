# Recorte fino de una figura pintada (BiRefNet, licencia MIT).
import cv2, numpy as np
def alfa(im, k, mar=60):
    """Recorte fino (BiRefNet), acercándose a la figura para ganar detalle en manos y pelo."""
    global REC
    if 'REC' not in globals():
        import onnxruntime as ort; from huggingface_hub import hf_hub_download
        o = ort.SessionOptions(); o.enable_cpu_mem_arena = False; REC = ort.InferenceSession((__import__('os').environ.get('BIREF') or hf_hub_download('onnx-community/BiRefNet_lite-ONNX', 'onnx/model.onnx')), o, providers=['CPUExecutionProvider'])
    k = np.array(k)[:, :2] * 1024 / 480; x0, y0 = k.min(0) - mar * 2; x1, y1 = k.max(0) + mar * 2; L = max(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    M = np.array([[1024 / L, 0, 512 - cx * 1024 / L], [0, 1024 / L, 512 - cy * 1024 / L]], np.float32); z = cv2.warpAffine(im, M, (1024, 1024), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    a = REC.run(None, {REC.get_inputs()[0].name: ((z / 255. - (.485, .456, .406)) / (.229, .224, .225)).transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    if a.min() < 0 or a.max() > 1: a = 1 / (1 + np.exp(-a))
    return cv2.warpAffine(a.astype(np.float32), M, (1024, 1024), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)
