"""Teste do Branch-and-Bound do projeto contra enumeracao completa independente."""
import itertools, random, time, math
from comum import *
H, L = importar_projeto()

def forca_bruta(ops, setup=SETUP):
    """Enumeracao completa por DFS com prefixo compartilhado (sem poda) - exata."""
    ids = list(ops); n = len(ids); best = [math.inf, None]
    def rec(seq, usados, prevC, prevf, custo):
        if len(seq) == n:
            if custo < best[0]: best[0], best[1] = custo, seq.copy()
            return
        for j in ids:
            if j in usados: continue
            o = ops[j]; s = 0.0 if prevf is None else setup[prevf][o['fam']]
            C = [0.0]*4
            for m in range(4):
                a = 0.0 if prevf is None else prevC[m] + s
                b = 0.0 if m == 0 else C[m-1]
                C[m] = max(a, b) + o['p'][m]
            Lt = C[3]-o['d']; c = CA*max(0, Lt) + CE*max(0, -Lt)
            seq.append(j); usados.add(j)
            rec(seq, usados, C, o['fam'], custo + c)
            seq.pop(); usados.discard(j)
    rec([], set(), None, None, 0.0)
    return best

def para_dados(ops):
    return [dict(op=k, familia=v['fam'], p=v['p'], d=v['d']) for k, v in ops.items()]

def gera(n, rng, setup=SETUP):
    ops = {}
    for i in range(n):
        p = [rng.choice([0.5,1,1.5,2,2.5,3,3.5,4,5]) for _ in range(4)]
        ops[f'OP{i+1:02d}'] = dict(fam=rng.choice(['F1','F2','F3']), p=p, d=float(rng.randint(8, 6*n)))
    return ops

if __name__ == '__main__':
    t = time.time()
    ops = ler_csv(1)
    bf = forca_bruta(ops)
    seqb, cb, nos, _ = H.resolver_flowshop_bnb(para_dados(ops), SETUP, CA, CE, 4, time_limit=60, mostrar_progresso=False)
    print(f'Cenario 1: forca bruta 8! -> {bf[0]:.2f} {bf[1]} | B&B projeto -> {cb:.2f} (nos={nos}) | confere={abs(bf[0]-cb)<1e-6}  [{time.time()-t:.1f}s]')
    # contagem de otimos alternativos no cenario 1
    cnt = sum(1 for p in itertools.permutations(ops) if abs(simular(p, ops)[0]-bf[0]) < 1e-6)
    print(f'Cenario 1: numero de permutacoes otimas (custo {bf[0]}) = {cnt}')
    # Instancias aleatorias
    rng = random.Random(20261213)
    res = []
    for n in [7]*12 + [8]*12 + [9]*8:
        ops = gera(n, rng)
        bf = forca_bruta(ops)
        H._CACHE_INSTANCIAS.clear()  # evita colisao de id(dados) (ver achado do cache)
        _, cb, nos, log = H.resolver_flowshop_bnb(para_dados(ops), SETUP, CA, CE, 4, time_limit=60, mostrar_progresso=False)
        ok = abs(bf[0]-cb) < 1e-6
        res.append(ok)
        if not ok: print('  DIVERGENCIA', n, bf[0], cb)
    print(f'Aleatorias (matriz original, triangular): {sum(res)}/{len(res)} B&B == forca bruta  [{time.time()-t:.1f}s]')
