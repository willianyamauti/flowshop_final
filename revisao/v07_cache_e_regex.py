import re, gc
from comum import *
H, L = importar_projeto()
print('== Cache _CACHE_INSTANCIAS chaveado por id(dados)')
def mk(dval):
    return [dict(op=f'OP{i}', familia='F1', p=[1.0, 1.0, 1.0, 1.0], d=dval) for i in range(5)]
colisoes = 0; erradas = 0
for t in range(200):
    a = mk(10.0); ia = id(a); ca = H.avaliar_sequencia([x['op'] for x in a], a, SETUP, CA, CE, 4)
    del a; gc.collect()
    b = mk(100.0)  # mesma estrutura, prazos diferentes
    cb = H.avaliar_sequencia([x['op'] for x in b], b, SETUP, CA, CE, 4)
    certo = simular([x['op'] for x in b], {x['op']: dict(fam='F1', p=x['p'], d=x['d']) for x in b})[0]
    colisoes += (id(b) == ia); erradas += abs(cb-certo) > 1e-6
print(f'reuso de id em {colisoes}/200 tentativas; avaliacoes ERRADAS (dados antigos do cache): {erradas}/200')
# Exemplo minimo deterministico: mutar a lista in-place (mesmo id)
a = mk(10.0); c1 = H.avaliar_sequencia([x['op'] for x in a], a, SETUP, CA, CE, 4)
for x in a: x['d'] = 100.0
c2 = H.avaliar_sequencia([x['op'] for x in a], a, SETUP, CA, CE, 4)
print(f'mutacao in-place dos prazos: antes={c1:.2f} depois={c2:.2f} (correto seria {simular([x["op"] for x in a], {x["op"]: dict(fam="F1", p=x["p"], d=x["d"]) for x in a})[0]:.2f})')

print('\n== Regex de gera_tabela_cenario.py')
G = __import__('gera_tabela_cenario')
for txt in ['Custo Final: R$ 7920.00', 'Custo Final: R$ 7,920.00', 'Redução %: -3.50%', 'Custo Final: R$ 1e+05']:
    m = re.search(r'(?:Custo Final:\s*R\$\s*|Redução %:\s*)([\d\.]+)', txt)
    print(f'{txt!r:32s} -> captura {m.group(1) if m else None!r}')
