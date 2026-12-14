"""Hipotese de modelagem: o simulador usa cronograma semi-ativo (cada operacao inicia o mais cedo
possivel). Como ha custo de ANTECIPACAO, atrasar deliberadamente uma OP (ociosidade inserida)
pode reduzir o custo. Para cada sequencia final dos logs resolvemos o LP de temporizacao otima
(sequencia fixa, ociosidade permitida) e comparamos."""
import re, glob, os
import numpy as np
from scipy.optimize import linprog
from comum import *
def lp_tempo(seq, ops):
    n = len(seq); M = 4; nC = n*M
    idx = lambda k, m: k*M+m; iT = lambda k: nC+k; iE = lambda k: nC+n+k
    nv = nC+2*n; c = np.zeros(nv); A = []; b = []
    for k in range(n): c[iT(k)] = CA; c[iE(k)] = CE
    for k, j in enumerate(seq):
        o = ops[j]
        for m in range(M):
            if m > 0:   # C[k,m] >= C[k,m-1] + p
                r = np.zeros(nv); r[idx(k,m-1)] = 1; r[idx(k,m)] = -1; A.append(r); b.append(-o['p'][m])
            else:
                r = np.zeros(nv); r[idx(k,0)] = -1; A.append(r); b.append(-o['p'][0])
            if k > 0:
                s = SETUP[ops[seq[k-1]]['fam']][o['fam']]
                r = np.zeros(nv); r[idx(k-1,m)] = 1; r[idx(k,m)] = -1; A.append(r); b.append(-(s+o['p'][m]))
        r = np.zeros(nv); r[idx(k,3)] = 1; r[iT(k)] = -1; A.append(r); b.append(o['d'])
        r = np.zeros(nv); r[idx(k,3)] = -1; r[iE(k)] = -1; A.append(r); b.append(-o['d'])
    res = linprog(c, A_ub=np.array(A), b_ub=np.array(b), bounds=[(0, None)]*nv, method='highs')
    return res.fun
vistos = set()
for f in sorted(glob.glob(str(PROJ/'resultados/cenario_*/log_*.txt'))):
    t = open(f, encoding='utf-8').read(); n = int(re.search(r'cenario_(\d)', f).group(1))
    seq = tuple(re.search(r'Sequência: (.*)', t).group(1).split(' -> '))
    if seq in vistos: continue
    vistos.add(seq); ops = ler_csv(n)
    sa, _ = simular(seq, ops); lp = lp_tempo(seq, ops)
    print(f'{os.path.basename(f):48s} semi-ativo={sa:10.2f}  com_ociosidade_otima={lp:10.2f}  ganho={sa-lp:9.2f} ({100*(sa-lp)/sa:5.2f}%)')
