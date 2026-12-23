"""piernas.py <base> <salida.png> [y0]: solo las piernas, las manos y las zapatillas de una base buena, sobre gris liso, para dárselas al pintor como modelo sin que copie su alfombra ni su sitio."""
import sys, cv2, numpy as np, onnxruntime as ort
def alfa(im):
    o = ort.SessionOptions(); o.enable_cpu_mem_arena = False; s = ort.InferenceSession('/home/user/iconos/fig/biref/onnx/model.onnx', o, providers=['CPUExecutionProvider'])
    a = s.run(None, {s.get_inputs()[0].name: ((im[..., ::-1] / 255. - (.485, .456, .406)) / (.229, .224, .225)).transpose(2, 0, 1)[None].astype(np.float32)})[0][0, 0]
    return a if 0 <= a.min() and a.max() <= 1 else 1 / (1 + np.exp(-a))
if __name__ == '__main__':
    im = cv2.resize(cv2.imread(sys.argv[1]), (1024, 1024), interpolation=cv2.INTER_LANCZOS4); a = alfa(im); a = np.clip((a - .5) / .4, 0, 1); y0 = int(sys.argv[3]) if len(sys.argv) > 3 else 700
    a[:y0] = 0; o = (im * a[..., None] + 128 * (1 - a[..., None])).astype(np.uint8)[480:992, 192:832]; cv2.imwrite(sys.argv[2], cv2.resize(o, (1024, 816), interpolation=cv2.INTER_CUBIC))
