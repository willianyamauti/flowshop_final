# Utilidades independentes do revisor (NAO importa o codigo do projeto)
import csv, sys, types
from pathlib import Path
PROJ = Path('/home/claude/projeto')
CEN = PROJ/'teste'/'cenarios'
SETUP = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0},
         'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
         'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
CA, CE = 600.0, 180.0

def ler_csv(n):
    ops = {}
    with open(CEN/f'cenario_{n}.csv', encoding='utf-8') as f:
        for row in csv.reader(f):
            if not row or row[0].startswith('#'): continue
            ops[row[0]] = dict(fam=row[1], p=[float(x) for x in row[2:6]], d=float(row[6]))
    return ops

def simular(seq, ops, setup=SETUP, ca=CA, ce=CE):
    """Simulador escrito do zero. Convencao: setup antecipatorio por maquina,
    sem setup antes da 1a OP; cronograma semi-ativo (sem ociosidade inserida)."""
    M = 4
    prevC = None; prevf = None; custo = 0.0; Cs = []
    for k, j in enumerate(seq):
        o = ops[j]; C = [0.0]*M
        s = 0.0 if k == 0 else setup[prevf][o['fam']]
        for m in range(M):
            pronto_maq = 0.0 if k == 0 else prevC[m] + s
            pronto_job = 0.0 if m == 0 else C[m-1]
            C[m] = max(pronto_maq, pronto_job) + o['p'][m]
        L = C[3] - o['d']
        custo += ca*max(0, L) + ce*max(0, -L)
        prevC, prevf = C, o['fam']; Cs.append(C)
    return custo, Cs

def importar_projeto():
    g = types.ModuleType('gurobipy'); g.GRB = types.SimpleNamespace(BINARY='B', CONTINUOUS='C', MINIMIZE=1)
    g.Model = None; g.quicksum = sum; sys.modules['gurobipy'] = g
    sys.path.insert(0, str(PROJ/'teste'))
    import heuristicas, leitor_dados
    return heuristicas, leitor_dados
