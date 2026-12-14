import re, glob, os
from comum import *
H, L = importar_projeto()
print('== 1. Leitura de dados')
for n in range(1, 6):
    raw = [l for l in open(CEN/f'cenario_{n}.csv', encoding='utf-8').read().splitlines() if l.strip() and not l.startswith('#')]
    dados = L.carrega_cenario(f'cenario_{n}.csv')
    meu = ler_csv(n)
    ok = all(meu[x['op']]['p'] == x['p'] and meu[x['op']]['d'] == x['d'] and meu[x['op']]['fam'] == x['familia'] for x in dados)
    fams = {}
    for x in dados: fams[x['familia']] = fams.get(x['familia'], 0)+1
    print(f'cenario {n}: linhas CSV={len(raw)} OPs lidas={len(dados)} iguais_ao_meu_parser={ok} familias={fams} '
          f'sum_p={sum(sum(x["p"]) for x in dados):.1f} d_min={min(x["d"] for x in dados)} d_max={max(x["d"] for x in dados)}')
print('\n== 2. Recalculo independente dos custos dos logs')
linhas = []
for f in sorted(glob.glob(str(PROJ/'resultados/cenario_*/log_*.txt'))):
    t = open(f, encoding='utf-8').read()
    n = int(re.search(r'cenario_(\d)', f).group(1))
    seq = re.search(r'Sequência: (.*)', t).group(1).split(' -> ')
    cf = float(re.search(r'Custo Final: R\$ ([\d.]+)', t).group(1))
    ops = ler_csv(n)
    meu, _ = simular(seq, ops)
    proj = H.avaliar_sequencia(seq, L.carrega_cenario(f'cenario_{n}.csv'), SETUP, CA, CE, 4)
    perm = sorted(seq) == sorted(ops)
    # custo inicial: reconstroi EDD deterministica quando aplicavel
    ci = float(re.search(r'Custo Inicial: R\$ ([\d.]+)', t).group(1))
    linhas.append((os.path.basename(f), cf, meu, proj, perm, abs(meu-cf) < 1e-6))
    print(f'{os.path.basename(f):50s} log={cf:10.2f} meu={meu:10.2f} projeto={proj:10.2f} permutacao_valida={perm} confere={abs(meu-cf)<1e-6}')
print('TODOS CONFEREM:', all(x[-1] and x[-2] for x in linhas))
# Gantt (_calcular_cronograma) vs simulador
print('\n== 2b. _calcular_cronograma (Gantt) vs simulador proprio')
import random
mx = 0
for n in range(1, 6):
    dados = L.carrega_cenario(f'cenario_{n}.csv'); ops = ler_csv(n)
    for _ in range(200):
        seq = list(ops); random.shuffle(seq)
        S, C = H._calcular_cronograma(seq, dados, SETUP, 4)
        _, C2 = simular(seq, ops)
        mx = max(mx, max(abs(a-b) for r1, r2 in zip(C, C2) for a, b in zip(r1, r2)))
        c1 = H.avaliar_sequencia(seq, dados, SETUP, CA, CE, 4); c2, _ = simular(seq, ops)
        mx = max(mx, abs(c1-c2))
print('max |diferenca| C e custo em 1000 permutacoes aleatorias:', mx)
print('\n== 2c. Custo inicial EDD dos logs (deterministico)')
for n in range(1, 6):
    dados = L.carrega_cenario(f'cenario_{n}.csv')
    s, _ = H.construtiva_edd_setup(dados, SETUP, 5.0)
    print(n, simular(s, ler_csv(n))[0])
