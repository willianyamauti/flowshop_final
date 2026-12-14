# =============================================================================
# piloto_algoritmo_genetico.py
# Piloto para escolher os parâmetros do AG ANTES do experimento estatístico.
# Sementes 101..105 (o experimento usa 1..30). Cenários 3, 4 e 5, partidas
# EDD e RCL. Grade: P in {50, 100} x pm in {0,3; 0,8} x cruzamento in {OX, PMX},
# com parada longa (200n gerações ou 50n sem melhora), e as 2 regras de
# parada curtas (40n / 10n) para a melhor combinação.
# Saída: resultados_estatisticos/piloto_ag/piloto_ag.csv
# Uso:   python piloto_algoritmo_genetico.py [processos]
# =============================================================================
import csv
import itertools
import os
import random
import sys
import time
from multiprocessing import Pool

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import construtiva_edd_setup, construtiva_parcialmente_gulosa
import algoritmo_genetico as ag

MS = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0}, 'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
      'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
OT = {1: 7920.0, 2: 20790.0, 3: 42570.0, 4: 41040.0, 5: 44460.0}
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados_estatisticos", "piloto_ag")

CONFIGS = {}
for P, pm, cx in itertools.product((50, 100), (0.3, 0.8), ('ox', 'pmx')):
    CONFIGS[f"P{P}_pm{pm}_{cx}_longa"] = dict(tam_pop=P, prob_mutacao=pm, cruzamento=cx,
                                              parada=(200, 50))


CONFIGS_R2 = {}
for P, pm in itertools.product((100, 200), (0.1, 0.3)):
    CONFIGS_R2[f"P{P}_pm{pm}_pmx_longa"] = dict(tam_pop=P, prob_mutacao=pm, cruzamento='pmx',
                                                parada=(200, 50))
CONFIGS.update({k: v for k, v in CONFIGS_R2.items() if k not in CONFIGS})


def roda(tarefa):
    nome, c, seed, ini = tarefa
    cfg = CONFIGS[nome]
    dados = carrega_cenario(f'cenario_{c}.csv')
    n = len(dados)
    random.seed(seed)
    if ini == 'edd':
        s0, _ = construtiva_edd_setup(dados, MS, 5.0)
    else:
        s0, _ = construtiva_parcialmente_gulosa(dados, MS, 600., 180., 4, 0.3)
    t = time.perf_counter()
    r = ag.algoritmo_genetico_detalhado(s0, dados, MS, 600., 180., 4, tam_pop=cfg['tam_pop'],
                                        prob_mutacao=cfg['prob_mutacao'], cruzamento=cfg['cruzamento'],
                                        max_geracoes=cfg['parada'][0] * n,
                                        max_ger_sem_melhora=cfg['parada'][1] * n, intervalo_log=0)
    dt = time.perf_counter() - t
    return [nome, c, seed, ini, r['custo'], round(100 * (r['custo'] - OT[c]) / OT[c], 3), round(dt, 3),
            r['geracoes'], r['ger_melhor']]


if __name__ == "__main__":
    nproc = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    rodada = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    os.makedirs(PASTA, exist_ok=True)
    nomes = [k for k in CONFIGS if k not in CONFIGS_R2 or k == 'P100_pm0.3_pmx_longa'] if rodada == 1 \
        else list(CONFIGS_R2)
    tarefas = [(nm, c, s, i) for nm in nomes for c in (3, 4, 5) for s in range(101, 106) for i in ('edd', 'rcl')]
    with Pool(nproc) as pool:
        linhas = pool.map(roda, tarefas)
    arq = "piloto_ag.csv" if rodada == 1 else "piloto_ag_rodada2.csv"
    with open(os.path.join(PASTA, arq), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['config', 'cenario', 'semente', 'inicio', 'custo', 'rpd', 'tempo', 'geracoes', 'ger_melhor'])
        w.writerows(linhas)
    print("Piloto gravado.")
