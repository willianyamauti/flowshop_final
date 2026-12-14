"""Busca Tabu ingenua escrita do zero pelo revisor (simulador proprio, vizinhos proprios,
lista tabu propria) comparada com busca_tabu.busca_tabu_detalhada (versao rapida com corte).
Mesma semente -> deve gerar a MESMA trajetoria (as regras de desempate consomem o rng igual)."""
import sys, random, math, types
sys.path.insert(0, '/home/claude/projeto/teste'); sys.dont_write_bytecode = True
import busca_tabu as bt, heuristicas as H
SETUP = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0}, 'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5}, 'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
CA, CE, EPS = 600.0, 180.0, 1e-6

def custo(seq, ops):
    prev = None; tot = 0.0
    for k, j in enumerate(seq):
        o = ops[j]; s = 0.0 if k == 0 else SETUP[ops[seq[k-1]]['f']][o['f']]; C = [0.0]*4
        for m in range(4):
            C[m] = max(0.0 if k == 0 else prev[m] + s, 0.0 if m == 0 else C[m-1]) + o['p'][m]
        L = C[3] - o['d']; tot += CA*max(L, 0) + CE*max(-L, 0); prev = C
    return tot

def vizinhos(seq):
    n = len(seq); out = []
    for i in range(n):                       # insercao (sem j=i-1, duplicata de (i-1 -> i))
        for j in range(n):
            if j in (i, i-1): continue
            v = seq[:i] + seq[i+1:]; v.insert(j, seq[i]); out.append(v)
    for i in range(n):                       # swap nao adjacente
        for j in range(i+2, n):
            v = seq[:]; v[i], v[j] = v[j], v[i]; out.append(v)
    if n > 2:
        for i in range(n-1):                 # bloco de 2
            for j in range(n-1):
                if j == i: continue
                r = seq[:i] + seq[i+2:]; out.append(r[:j] + seq[i:i+2] + r[j:])
    return out

def bt_ingenua(seq0, ops, max_iter, max_sem, tmin, tmax, seed):
    rng = random.Random(seed); seq = list(seq0); c_at = custo(seq, ops); best, bseq = c_at, seq[:]
    tabu = {}; sem = 0; traj = []; asp = 0; todos = 0
    for it in range(1, max_iter+1):
        cands = []
        for v in vizinhos(seq):
            c = custo(v, ops); t = any(v[k] != seq[k] and tabu.get((v[k], k), 0) >= it for k in range(len(v)))
            cands.append((c, t, v))
        adm = [(c, t, v) for c, t, v in cands if not t or c < best - EPS]
        pool = adm if adm else cands
        if not adm: todos += 1
        # desempate: menor custo; empates na ordem de geracao (como na versao rapida)
        cm = None; lst = []
        for c, t, v in pool:
            if cm is None or c < cm - EPS: cm, lst = c, [(c, t, v)]
            elif abs(c - cm) <= EPS: lst.append((c, t, v))
        c, t, v = rng.choice(lst); asp += (t and bool(adm))
        exp = it + rng.randint(tmin, tmax)
        for k in range(len(v)):
            if v[k] != seq[k]: tabu[(seq[k], k)] = exp
        seq, c_at = v, c; traj.append(round(c_at, 4))
        if c_at < best - EPS: best, bseq, sem = c_at, seq[:], 0
        else:
            sem += 1
            if sem >= max_sem: break
    return best, bseq, traj, asp, todos

def gera(n, rng, prazos_iguais=False):
    ops = {}
    for i in range(n):
        ops[f'OP{i+1:02d}'] = dict(f=rng.choice('123') and 'F'+rng.choice('123'), p=[float(rng.randint(1, 4)) for _ in range(4)],
                                   d=20.0 if prazos_iguais else float(rng.randint(5, 5*n)))
    return ops

rng = random.Random(99); tot = ok = 0; tot_asp = tot_todos = 0
casos = []
for n in [3, 4, 5, 6, 7, 8, 9]:
    for rep in range(6):
        casos.append((n, rep % 3 == 2, (3, 5) if rep % 2 == 0 else (40, 60)))
for n, iguais, (tmin, tmax) in casos:
    ops = gera(n, rng, iguais); ids = list(ops); rng.shuffle(ids)
    dados = [dict(op=k, familia=ops[k]['f'], p=ops[k]['p'], d=ops[k]['d']) for k in ops]
    H._CACHE_INSTANCIAS.clear()
    seed = rng.randint(0, 10**6); traj_r = []
    r = bt.busca_tabu_detalhada(ids, dados, SETUP, CA, CE, 4, max_iter=60, max_iter_sem_melhora=25,
                                tenure_min=tmin, tenure_max=tmax, rng=random.Random(seed), intervalo_log=0,
                                ao_fim_da_iteracao=lambda it, c, b: traj_r.append(round(c, 4)))
    b, bs, traj, asp, todos = bt_ingenua(ids, ops, 60, 25, tmin, tmax, seed)
    igual = traj == traj_r and abs(b - r['custo']) < 1e-6 and bs == r['seq']
    tot += 1; ok += igual; tot_asp += r['movs_tabu_aspirados']; tot_todos += r['iteracoes_todos_tabu']
    if not igual: print('DIVERGENCIA', n, iguais, tmin, tmax, b, r['custo'])
    if r['iteracoes_todos_tabu'] != todos: print('contagem todos-tabu difere', n, r['iteracoes_todos_tabu'], todos)
print(f'BT rapida == BT ingenua do revisor (trajetoria, melhor custo e sequencia): {ok}/{tot}')
print(f'cobertura: aspiracoes na rapida={tot_asp}, iteracoes com TODOS os vizinhos tabu (reserva)={tot_todos}')
