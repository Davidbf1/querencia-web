# Cómo se lee cada texto: cifras, siglas y números romanos con letras.
import re
from num2words import num2words
ROM = {'I': 'uno', 'II': 'dos', 'III': 'tres', 'IV': 'cuatro'}
LETRA = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'a be ce de e efe ge hache i jota ca ele eme ene o pe cu erre ese te u uve doble equis i_griega ceta'.replace('uve doble', 'uve uve_doble').split()))
# Siglas que se leen como palabra; las demás se deletrean.
PALABRA = {'ELA': 'ela', 'TAC': 'tac', 'TOC': 'toc', 'REM': 'rem', 'MEG': 'meg', 'PET': 'pet', 'GABA': 'gaba', 'AUDIT': 'áudit', 'SCOFF': 'scof', 'WHO': 'who', 'LOUD': 'laud', 'BIG': 'big', 'SNARE': 'esnér', 'PIR': 'pir', 'SPECT': 'espect', 'TEPT': 'tept', 'ANAR': 'anar', 'NASA': 'nasa', 'FLAIR': 'fler', 'OM': 'om', 'LAM': 'lam', 'VAM': 'vam', 'RAM': 'ram', 'YAM': 'yam', 'HAM': 'jam', 'ACT': 'act', 'ISRS': 'i ese erre ese', 'WHO-5': 'who cinco'}
# Nombres de ejercicios en inglés, escritos como los dice una persona hispanohablante.
SUENA = {'Curl': 'Cárl', 'Crunch': 'Cranch', 'Pec deck': 'Pec dec', 'Face pull': 'Féis pul', 'JM press': 'Jota eme pres', 'V-up': 'Uve ap', 'Woodchopper': 'Wud chóper', 'Pullover': 'Pulóver', 'Pallof press': 'Pálof pres', 'Pendlay': 'Péndlei', 'Hollow hold': 'Jólou jold', 'Russian twist': 'Rásian tuist', 'Hip thrust': 'Jip trast', 'Y-T-W': 'i griega, te, uve doble', 'Zottman': 'Zótman', 'Dead bug': 'Ded bag', 'Press': 'Pres', 'Remo en T': 'Remo en te',
         # Platos con nombre de fuera, también como se dicen aquí.
         '[Oo]vernight oats': 'óver nait outs', '[Cc]heesecake': 'chískeik', '[Ss]moothie': 'esmúdi', '[Ss]hakshuka': 'chacchuca', '[Ff]ish and chips': 'fish an chips', '[Kk]etchup': 'kétchup', 'choux': 'chu', '[Ss]ándwich club': 'sánduich clab', 'cuscús': 'cus cus'}
def dicho(t):
    # Lo que se le da a la voz: cifras, siglas y números romanos con letras (la clave del archivo sigue siendo el texto original).
    for a, b in SUENA.items(): t = re.sub(rf'\b{a}\b', b, t)
    t = re.sub(r'\b(guerrero) (I{1,3})\b', lambda m: f'{m[1]} {ROM[m[2]]}', t, flags=re.I)
    t = re.sub(r'\bsiglo XX\b', 'siglo veinte', t); t = re.sub(r'\bsiglo XVI\b', 'siglo dieciséis', t)
    t = re.sub(r'(?<=\d) ?[–-] ?(?=\d)', ' a ', t)                 # «10–20 min» se dice «diez a veinte minutos»
    t = re.sub(r'(\d) ?min\b', r'\1 minutos', t); t = re.sub(r'(\d) ?Hz\b', r'\1 hercios', t)
    t = t.replace('EE. UU.', 'Estados Unidos').replace('EE UU', 'Estados Unidos').replace(' – ', ', ').replace('–', ', ').replace('0,5', 'cero coma cinco')
    t = re.sub(r'(?<=\d)[.](?=\d{3}\b)', '', t); t = re.sub(r'(\d+) ?%', r'\1 por ciento', t); t = re.sub(r'\b024\b', 'cero veinticuatro', t); t = re.sub(r'\b0(\d\d)\b', r'cero \1', t)
    t = re.sub(r'(\d+)-(\d+)', r'\1 a \2', t).replace('×', ' por ').replace(' · ', ', ')
    def sigla(m):
        w = m[0]
        return PALABRA.get(w) or ' '.join(LETRA.get(c, c).replace('_', ' ') for c in w)
    t = re.sub(r'\b[A-Z]{2,}(?![a-záéíóú])', sigla, t); t = re.sub(r'(?<=[a-z])-(?=[\dA-Z])', ' ', t)
    return re.sub(r'\d+', lambda m: num2words(int(m[0]), lang='es'), t)
