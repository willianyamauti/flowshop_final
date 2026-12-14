# =============================================================================
# experimento_orcamento_igual.py
# Experimento COMPLEMENTAR: comparação com o MESMO orçamento de tempo.
#
# Motivo: na configuração original (executa_grasp_sa.py) o GRASP faz de 4,6x a
# 254x mais avaliações da função objetivo que o SA (achado da revisão
# independente). Isso favorece o GRASP. Aqui todos os métodos recebem,
# por cenário, aproximadamente o mesmo tempo de CPU: o tempo mediano da
# Busca Tabu (configuração padrão).
#
# Como o orçamento é igualado SEM editar o código existente (apenas pelos
# parâmetros que as funções já aceitam):
#   * Busca Tabu: parâmetros padrão (define o orçamento T do cenário).
#   * GRASP: max_iter = k, com k calibrado para durar ~T (mínimo 1).
#   * SA: iter_por_temp = L, com L calibrado para durar ~T (o número de
#     patamares de temperatura é fixo pela calibração automática).
# A calibração usa sementes 201..205 (fora das sementes do experimento).
#
# Saída: resultados_estatisticos/orcamento_igual/replicacoes.csv (mesmo
# formato de experimento_estatistico.py) e calibracao.csv.
# Só os cenários 3, 4 e 5 (nos cenários 1 e 2 todos os métodos já atingem o
# ótimo em 100% das execuções com o orçamento original).
#
# Uso:  python experimento_orcamento_igual.py [replicacoes] [processos]
# =============================================================================
import csv
import os
import random
import statistics
import sys
import time
from multiprocessing import Pool

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import (avaliar_sequencia, construtiva_edd_setup,
                         construtiva_parcialmente_gulosa, grasp, simulated_annealing)
from busca_tabu import busca_tabu_detalhada
import experimento_estatistico as ee

CENARIOS = [3, 4, 5]
PASTA = os.path.join(ee.PASTA_SAIDA, "orcamento_igual")
ARQ = os.path.join(PASTA, "replicacoes.csv")
ARQ_CAL = os.path.join(PASTA, "calibracao.csv")
MS, CA, CE, NM, VIZ = ee.MATRIZ_SETUP, ee.C_ATRASO, ee.C_ESTOQUE, ee.N_MAQ, ee.VIZ


def _t_bt(dados, seed):
    random.seed(seed)
    t = time.perf_counter()
    s0, _ = construtiva_edd_setup(dados, MS, 5.0)
    busca_tabu_detalhada(s0, dados, MS, CA, CE, NM, estruturas=VIZ, intervalo_log=0)
    return time.perf_counter() - t


def _t_grasp_por_iter(dados, alpha, seed, iters=8):
    random.seed(seed)
    t = time.perf_counter()
    s0, _ = construtiva_parcialmente_gulosa(dados, MS, CA, CE, NM, alpha)
    grasp(dados, MS, CA, CE, NM, alpha=alpha, max_iter=iters, estruturas=VIZ, seq_inicial=s0)
    return (time.perf_counter() - t) / (iters + 1)  # +1: iteração 0 (VND da solução inicial)


def _t_sa(dados, seed, L=50):
    random.seed(seed)
    t = time.perf_counter()
    s0, _ = construtiva_edd_setup(dados, MS, 5.0)
    simulated_annealing(s0, dados, MS, CA, CE, NM, temp_inicial=None, taxa_resfriamento=0.95,
                        iter_por_temp=L, estruturas=VIZ)
    return time.perf_counter() - t


def calibrar():
    """Mede, em um único processo, os tempos de referência por cenário."""
    cal = {}
    for c in CENARIOS:
        dados = carrega_cenario(f"cenario_{c}.csv")
        T = statistics.median(_t_bt(dados, s) for s in range(201, 206))
        g3 = statistics.median(_t_grasp_por_iter(dados, 0.3, s) for s in range(201, 204))
        g7 = statistics.median(_t_grasp_por_iter(dados, 0.7, s) for s in range(201, 204))
        tsa = statistics.median(_t_sa(dados, s) for s in range(201, 206))
        cal[c] = {
            'cenario': c, 'T_bt_s': T,
            't_grasp03_por_iter_s': g3, 'k_grasp03': max(1, round(T / g3) - 1),
            't_grasp07_por_iter_s': g7, 'k_grasp07': max(1, round(T / g7) - 1),
            't_sa_L50_s': tsa, 'L_sa': max(50, round(50 * T / tsa)),
        }
        print(cal[c], flush=True)
    return cal


def executar(tarefa):
    c, metodo, semente, par = tarefa
    dados = ee._dados(c)
    random.seed(semente)
    t0 = time.perf_counter()
    it_bt = it_m = ''
    if metodo.startswith('GRASP'):
        alpha = float(metodo.split('_a')[1])
        k = par['k_grasp03'] if alpha == 0.3 else par['k_grasp07']
        construtiva = f"RCL a={alpha}"
        s0, _ = construtiva_parcialmente_gulosa(dados, MS, CA, CE, NM, alpha)
        c0 = avaliar_sequencia(s0, dados, MS, CA, CE, NM)
        seq, custo, aval, _ = grasp(dados, MS, CA, CE, NM, alpha=alpha, max_iter=k, estruturas=VIZ, seq_inicial=s0)
    else:
        if metodo.endswith('EDD'):
            construtiva = "EDD+Setup"
            s0, _ = construtiva_edd_setup(dados, MS, 5.0)
        else:
            construtiva = "RCL a=0.3"
            s0, _ = construtiva_parcialmente_gulosa(dados, MS, CA, CE, NM, 0.3)
        c0 = avaliar_sequencia(s0, dados, MS, CA, CE, NM)
        if metodo.startswith('SA'):
            seq, custo, aval, _ = simulated_annealing(s0, dados, MS, CA, CE, NM, temp_inicial=None,
                                                      taxa_resfriamento=0.95, iter_por_temp=par['L_sa'],
                                                      estruturas=VIZ)
        else:
            r = busca_tabu_detalhada(s0, dados, MS, CA, CE, NM, estruturas=VIZ, intervalo_log=0)
            seq, custo, aval, it_bt, it_m = r['seq'], r['custo'], r['avaliacoes'], r['iteracoes'], r['iter_melhor']
    tempo = time.perf_counter() - t0
    cc = avaliar_sequencia(seq, dados, MS, CA, CE, NM)
    assert abs(cc - custo) < 1e-4 and sorted(seq) == sorted(x['op'] for x in dados)
    ot = ee.OTIMO_BNB[c]
    return {'cenario': c, 'n_ops': len(dados), 'metodo': metodo, 'construtiva': construtiva, 'semente': semente,
            'custo_inicial': round(c0, 2), 'custo_final': round(cc, 2), 'otimo_bnb': ot,
            'rpd_pct': round(100 * (cc - ot) / ot, 6), 'atingiu_otimo': int(abs(cc - ot) < 1e-6),
            'tempo_s': round(tempo, 4), 'avaliacoes': aval, 'iteracoes_bt': it_bt, 'iter_melhor_bt': it_m,
            'sequencia': '-'.join(seq)}


def main(n_rep=30, n_proc=2):
    os.makedirs(PASTA, exist_ok=True)
    if os.path.exists(ARQ_CAL):
        with open(ARQ_CAL, newline='', encoding='utf-8') as f:
            cal = {int(r['cenario']): {k: (float(v) if '.' in v else int(v)) for k, v in r.items()}
                   for r in csv.DictReader(f)}
        print("Calibração reaproveitada de", ARQ_CAL)
    else:
        cal = calibrar()
        with open(ARQ_CAL, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(next(iter(cal.values())).keys()))
            w.writeheader()
            for c in CENARIOS:
                w.writerow(cal[c])
    feitas = set()
    if os.path.exists(ARQ):
        with open(ARQ, newline='', encoding='utf-8') as f:
            feitas = {(int(r['cenario']), r['metodo'], int(r['semente'])) for r in csv.DictReader(f)}
    tarefas = [(c, m, s, cal[c]) for c in CENARIOS for m in ee.METODOS for s in range(1, n_rep + 1)
               if (c, m, s) not in feitas]
    novo = not os.path.exists(ARQ)
    t0 = time.perf_counter()
    with open(ARQ, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=ee.CAMPOS)
        if novo:
            w.writeheader()
        with Pool(n_proc) as pool:
            for k, linha in enumerate(pool.imap_unordered(executar, tarefas), start=1):
                w.writerow(linha)
                f.flush()
                if k % 30 == 0 or k == len(tarefas):
                    print(f"[{k}/{len(tarefas)}] {time.perf_counter() - t0:.0f}s", flush=True)
    print("Concluído.")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30, int(sys.argv[2]) if len(sys.argv) > 2 else 2)
