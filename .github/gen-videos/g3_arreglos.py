# Curls de pie DE PERFIL: de frente el codo se abría hacia fuera y parecía un remo al mentón.
# De perfil el codo se queda pegado al costado y solo gira el antebrazo (de la cadera al hombro).
import math
from gym3 import *
from g3_espalda import S, CABLE, P_, mochila_en
from g3_hombros import botellas2, botella_en
from g3_brazos import lin
Y = SUELO_Y
EI, ED = (233, 191), (239, 191)  # codos (lejano, cercano), justo bajo el hombro
ANTE = 51
def mano(E, a):
    r = math.radians(a); return (E[0] + math.cos(r) * ANTE, E[1] + math.sin(r) * ANTE)
def k(aI, aD):
    return P_((232, 236), -90, [mano(EI, aI), mano(ED, aD)], [(222, Y), (244, Y)], flexb=(1, 1))
ABAJO, ARRIBA, MEDIO = 84, -62, 10
def tramo(a0, a1, n=5, otro=None):
    """Fotogramas de a0 a a1 con aceleración suave (otro: ángulo fijo del brazo lejano; None = los dos a la vez)."""
    out = []
    for i in range(n + 1):
        t = (1 - math.cos(math.pi * i / n)) / 2; a = a0 + (a1 - a0) * t
        out.append(k(a if otro is None else otro, a))
    return out
def ida_vuelta(a0=ABAJO, a1=ARRIBA, otro=None, pausa=0):
    sube = tramo(a0, a1, otro=otro); baja = tramo(a1, a0, otro=otro)
    return lin(sube + [sube[-1]] * pausa + baja[1:-1])
def alterno():
    a = tramo(ABAJO, ARRIBA); b = tramo(ARRIBA, ABAJO)
    izq = [k(x['_a'], ABAJO) for x in []]
    keys = []
    for s in ('I', 'D'):
        for A, B in ((ABAJO, ARRIBA), (ARRIBA, ABAJO)):
            for i in range(6):
                t = (1 - math.cos(math.pi * i / 5)) / 2; v = A + (B - A) * t
                keys.append(k(v, ABAJO) if s == 'I' else k(ABAJO, v))
    return lin(keys)
def lento():
    return lin(tramo(ABAJO, ARRIBA, 10) + tramo(ARRIBA, ABAJO, 10)[1:-1])
def k21():
    return lin(ida_vuelta(ABAJO, MEDIO) + ida_vuelta(MEDIO, ARRIBA) + ida_vuelta(ABAJO, ARRIBA))
def banda(d, P, J):
    for s in 'ID': Ln(d, P['pie' + s], P['mano' + s], BANDA, 3)
def banda_D(d, P, J): Ln(d, P['pieD'], P['manoD'], BANDA, 3)
def martillo_mancuernas(d, P, J):
    for s in 'ID':
        Ci(d, P['mano' + s], 8, DISCO, M.OUT); Ci(d, P['mano' + s], 3, HIERRO)  # de perfil, la mancuerna en martillo se ve de frente
def polea_baja(agarre):
    def f(d, P, J):
        R(d, 290, 378, 318, 396, MET, 2); Ci(d, (304, 380), 7, MET2, MET); c = manos_c(P); Ln(d, (304, 380), c, CABLE, 1.6); agarre(d, c)
    return f
def mango(d, c): R(d, c[0] - 4, c[1] - 8, c[0] + 4, c[1] + 8, HIERRO, 2)
def cuerda(d, c): Ln(d, c, (c[0], c[1] + 14), (200, 170, 120), 3)
def polea_baja_D(d, P, J):
    R(d, 290, 378, 318, 396, MET, 2); Ci(d, (304, 380), 7, MET2, MET); Ln(d, (304, 380), P['manoD'], CABLE, 1.6); mango(d, P['manoD'])
BOT = botellas2; MAN = mancuernas(); BAR = barra_perfil()
reg(S('Curl con botellas'), ida_vuelta(), encima=BOT)
reg(S('Curl martillo con botellas'), ida_vuelta(), encima=BOT)
reg(S('Curl Zottman con botellas'), ida_vuelta(), encima=BOT)
reg(S('Curl Zottman'), ida_vuelta(), encima=MAN)
reg(S('Curl martillo con mancuernas'), ida_vuelta(), encima=martillo_mancuernas)
reg(S('Curl con mochila'), ida_vuelta(), encima=lambda d, P, J: mochila_en(manos_c(P), d))
reg(S('Curl con banda'), ida_vuelta(), encima=banda)
reg(S('Curl martillo con banda'), ida_vuelta(), encima=banda)
reg(S('Curl a una mano con banda'), ida_vuelta(otro=ABAJO), encima=banda_D)
reg(S('Curl en pie con banda y pausa'), ida_vuelta(pausa=3), encima=banda)
reg(S('Curl alterno con botellas'), alterno(), encima=BOT)
reg(S('Curl alterno con mancuernas'), alterno(), encima=MAN)
reg(S('Curl con agarre cruzado'), alterno(), encima=BOT)
reg(S('Curl lento 4-1-4'), lento(), encima=BOT)
reg(S('Curl 21 con botellas'), k21(), encima=BOT)
reg(S('Curl 21'), k21(), encima=BAR)
reg(S('Curl con barra recta'), ida_vuelta(), encima=BAR)
reg(S('Curl con barra Z'), ida_vuelta(), encima=BAR)
reg(S('Curl con agarre inverso'), ida_vuelta(), encima=BAR)
reg(S('Curl en polea baja'), ida_vuelta(), encima=polea_baja(mango))
reg(S('Curl martillo con cuerda en polea'), ida_vuelta(), encima=polea_baja(cuerda))
reg(S('Curl a una mano en polea'), ida_vuelta(otro=ABAJO), encima=polea_baja_D)

# ---------- Elevaciones laterales: la mano recorre un arco alrededor del hombro con el brazo casi recto
# (antes la mano iba en línea recta y el codo se doblaba a mitad: parecían «alas de pollo»).
from g3_hombros import pie_f, banda_pies_f, polea_baja_f, PIES
import medita as M
def hombros(key, vista='frente'):
    P = M.esqueleto(a_J(key, vista)); return P['hI'], P['hD']
_HI, _HD = hombros(pie_f([(210, 238), (270, 238)], flexb=(1, -1)))
RB = 105
def arco(h, a, lado):
    r = math.radians(a); return (h[0] + lado * math.cos(r) * RB, h[1] + math.sin(r) * RB)
def lat(a, solo_D=False, a_bajo=82):
    i = arco(_HI, a_bajo if solo_D else a, -1); d = arco(_HD, a, 1)
    return pie_f([i, d], flexb=(1, -1))
def sube_baja(fn, a0=82, a1=4, n=6):
    ks = []
    for A, B in ((a0, a1), (a1, a0)):
        for j in range(n + (1 if A == a0 else 0)):
            t = (1 - math.cos(math.pi * j / n)) / 2; ks.append(fn(A + (B - A) * t))
    return lin(ks[:-1] if len(ks) > 1 else ks)
reg(S('Elevaciones laterales con botellas'), sube_baja(lat), vista='frente', encima=botellas2)
reg(S('Elevaciones laterales con mancuernas'), sube_baja(lat), vista='frente', encima=mancuernas())
reg(S('Elevaciones laterales con banda'), sube_baja(lat), vista='frente', encima=banda_pies_f)
reg(S('Elevaciones laterales en polea'), sube_baja(lambda a: lat(a, True)), vista='frente', fondo=polea_baja_f,
    encima=lambda d, P, J: (Ln(d, (68, 376), P['manoD'], CABLE, 1.6), R(d, P['manoD'][0] - 4, P['manoD'][1] - 6, P['manoD'][0] + 4, P['manoD'][1] + 6, HIERRO, 2)))
_inc = F((240, 236), -84, [(150, 130), (276, 238)], PIES, cab=-86, flexb=(1, -1), flexp=(1, -1))
_, _HDi = hombros(_inc)
def lat_inc(a): return F((240, 236), -84, [(150, 130), arco(_HDi, a, 1)], PIES, cab=-86, flexb=(1, -1), flexp=(1, -1))
reg(S('Elevaciones laterales inclinado'), sube_baja(lat_inc, 84, -6), vista='frente',
    fondo=lambda d, P, J: R(d, 124, 30, 138, 396, MET, 2), encima=lambda d, P, J: mancuernas(True)(d, P, J))

# ---------- Flexiones con los pies en alto: arriba los brazos casi rectos (hombro a ~100 del suelo), abajo el pecho cerca del suelo.
# (antes el hombro quedaba a 30-50 del suelo también «arriba»: brazos encogidos y manos bajo el suelo)
from g3_pecho import SY_
def decl(pie, alturas=(100, 44)):
    ks = []; hx = None
    for h in alturas:
        dy = (Y - h) - pie[1]; a = math.degrees(math.asin(dy / 253)); r = math.radians(a)
        hip = (pie[0] + 157 * math.cos(r), pie[1] + 157 * math.sin(r)); sh = pie[0] + 253 * math.cos(r)
        if hx is None: hx = sh + 2
        ks.append(F(hip, a, [(hx, Y), (hx + 3, Y)], [(pie[0], pie[1]), (pie[0] + 3, pie[1])], cab=a + 10, flexb=(-1, -1), flexp=(1, 1)))
    return ks
reg('flexiones-declinadas-con-pies-en-la-silla', decl((104, SY_ - 2)), fondo=silla(60, 130, SY_ + 4))
_pe = [k for k in CLIPS['flexiones-con-pies-elevados']['keys'][:1]]
reg('flexiones-con-pies-elevados', decl((104, 350)), fondo=CLIPS['flexiones-con-pies-elevados']['fondo'], encima=CLIPS['flexiones-con-pies-elevados']['encima'])

# ---------- Flexiones inclinadas en la silla: las manos en el asiento (a 92 del suelo) y el hombro por encima de ellas.
from g3_pecho import flex
_fi = flex((70, Y), SY_, 196, 132)
_hx = _fi[0]['manos'][0][0]
reg('flexiones-inclinadas-en-la-silla', _fi, fondo=silla(_hx - 14, _hx + 66, SY_))

# ---------- Pájaros con pesas: los brazos se abren en arco, casi rectos (antes se doblaban como alas)
from g3_hombros import pajaro
_pHI, _pHD = hombros(pajaro(False))
def paj(a):
    return F((240, 252), -90, [arco(_pHI, a, -1), arco(_pHD, a, 1)], [(214, Y), (266, Y)], cab=-90, flexb=(1, -1), flexp=(1, -1), esc=.55)
reg(S('Pájaros con botellas'), sube_baja(paj, 86, 8), vista='frente', encima=botellas2)
reg(S('Pájaros con mancuernas'), sube_baja(paj, 86, 8), vista='frente', encima=mancuernas())

# ---------- Jalón con agarre cerrado: asa en V fina (el bloque negro tapaba la cara al pasar por delante)
from g3_espalda import jalon_maq, sent_f
def asa_v(d, P, J):
    c = manos_c(P); Ln(d, (240, 46), (240, c[1] - 10), (226, 226, 236), 1.6)
    Ln(d, (240, c[1] - 10), P['manoI'], HIERRO, 3); Ln(d, (240, c[1] - 10), P['manoD'], HIERRO, 3)
reg('jalon-con-agarre-cerrado', [sent_f([(230, 100), (250, 100)]), sent_f([(230, 206), (250, 206)])], vista='frente', fondo=jalon_maq, encima=asa_v)

# ---------- Remos invertidos: abajo los brazos rectos con la barra justo encima del pecho; arriba el pecho cerca de la barra
from g3_espalda import invertido, mesa
def inv_keys(by=262):
    r = math.radians(6); bx = 96 + 256 * math.cos(r) + 2
    return [invertido(6.5, bx, by), invertido(21, bx, by)], bx
_ik, _bx = inv_keys()
_mesa = lambda d, P, J: (R(d, _bx - 60, 256, _bx + 120, 266, MADERA, 3), R(d, _bx - 50, 266, _bx - 42, 396, MADERA2, 1), R(d, _bx + 102, 266, _bx + 110, 396, MADERA2, 1))
_smith = lambda d, P, J: (R(d, _bx - 20, 60, _bx - 8, 396, MET), R(d, _bx + 60, 60, _bx + 72, 396, MET))
_bar = lambda d, P, J: (Ln(d, (_bx - 50, 262), (_bx + 90, 262), HIERRO, 5), Ci(d, (_bx + 90, 262), 14, DISCO, M.OUT))
for n, fo, en in (('Remo invertido bajo una mesa', _mesa, None), ('Remo supino bajo una mesa', _mesa, None),
                  ('Remo invertido en Smith', _smith, _bar), ('Remo supino en Smith', _smith, _bar)):
    reg(S(n), inv_keys()[0], vista='perfil-izq', fondo=fo, encima=en)

# ---------- Zancada lateral: se flexiona UNA rodilla y la otra pierna queda estirada (antes bajaban las dos: era una sentadilla sumo)
def zl(hx, hy):
    return pie_f([(hx - 8, hy - 44), (hx + 8, hy - 44)], hip=(hx, hy), pies=[(170, Y), (340, Y)], flexb=(1, -1))
reg(S('Zancada lateral'), [zl(255, 258), zl(200, 316), zl(255, 258), zl(310, 316)], vista='frente')
