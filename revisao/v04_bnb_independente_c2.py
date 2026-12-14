"""B&B independente (escrito pelo revisor) para provar o otimo do cenario 2.
Limitante usado (nao depende da desigualdade triangular): para cada OP j nao sequenciada,
C_j4 >= max_m ( c_m + sum_{m'>=m} p_jm' ) (setup >= 0); mais o limitante SPT/EDD na M4.
UB inicial = custo do log + 0.01 -> a busca prova que NAO existe sequencia estritamente melhor
e (como UB > otimo) encontra uma sequencia de custo igual ao reportado."""
import time, sys
from comum import *
n_cen = int(sys.argv[1]) if len(sys.argv) > 1 else 2
UB_LOG = {1: 7920.0, 2: 20790.0}[n_cen]
ops = ler_csv(n_cen); ids = list(ops); n = len(ids)
P = [ops[j]['p'] for j in ids]; D = [ops[j]['d'] for j in ids]; Fm = [ops[j]['fam'] for j in ids]
caudas = [[sum(P[j][m:]) for m in range(4)] for j in range(n)]
ordem_d = sorted(range(n), key=lambda j: D[j])
best = [UB_LOG + 0.01, None]; nos = [0]
def lb(mask, c):
    tot = 0.0; p3 = []; dd = []
    for j in ordem_d:
        if mask >> j & 1: continue
        e = max(c[m] + caudas[j][m] for m in range(4))
        if e > D[j]: tot += CA*(e - D[j])
        p3.append(P[j][3]); dd.append(D[j])
    p3.sort(); t = c[3]; cap = 0.0
    for a, b in zip(p3, dd):
        t += a
        if t > b: cap += CA*(t-b)
    return max(tot, cap)
def dfs(mask, c, f, acc, seq):
    nos[0] += 1
    if len(seq) == n:
        if acc < best[0]: best[0], best[1] = acc, seq.copy()
        return
    if acc + lb(mask, c) >= best[0]: return
    filhos = []
    for j in range(n):
        if mask >> j & 1: continue
        s = 0.0 if f is None else SETUP[f][Fm[j]]
        C = [0.0]*4
        for m in range(4):
            C[m] = max(0.0 if f is None else c[m]+s, 0.0 if m == 0 else C[m-1]) + P[j][m]
        Lt = C[3]-D[j]; nc = acc + (CA*Lt if Lt > 0 else -CE*Lt)
        if nc < best[0]: filhos.append((nc, j, C))
    filhos.sort()
    for nc, j, C in filhos:
        seq.append(j); dfs(mask | 1 << j, C, Fm[j], nc, seq); seq.pop()
t = time.time(); dfs(0, [0.0]*4, None, 0.0, [])
print(f'Cenario {n_cen}: B&B independente -> melhor={best[0]:.2f} seq={[ids[j] for j in best[1]] if best[1] else None} nos={nos[0]} tempo={time.time()-t:.1f}s')
print('Conclusao: nao existe sequencia com custo < %.2f; otimo = %.2f' % (UB_LOG, best[0]))
