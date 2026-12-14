import gc, random
from comum import *
H, L = importar_projeto()
def mk(dval): return [dict(op=f'OP{i}', familia='F1', p=[1.0]*4, d=dval) for i in range(5)]
def certo(lst): return simular([x['op'] for x in lst], {x['op']: dict(fam=x['familia'], p=x['p'], d=x['d']) for x in lst})[0]
erradas = 0; N = 300; random.seed(0)
for t in range(N):
    a = mk(float(random.randint(1, 200)))
    if abs(H.avaliar_sequencia([x['op'] for x in a], a, SETUP, CA, CE, 4) - certo(a)) > 1e-6: erradas += 1
    del a; gc.collect()
print(f'avaliacoes com resultado ERRADO por colisao de id no cache: {erradas}/{N}')
