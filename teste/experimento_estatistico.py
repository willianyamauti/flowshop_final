# =============================================================================
# experimento_estatistico.py
# Experimento com REPLICAÇÕES independentes de todos os métodos estocásticos,
# para permitir testes de hipótese (ver analise_estatistica.py).
#
# Arquivo NOVO: só importa funções já existentes (heuristicas.py) e a Busca
# Tabu (busca_tabu.py). As configurações dos métodos antigos são as MESMAS de
# executa_grasp_sa.py, para que a comparação seja com o que já foi feito:
#
#   GRASP_a0.3 : construtiva RCL (alpha=0,3) + GRASP alpha=0,3, 100 iterações, VND (Ins+Swap+Bloco)
#   GRASP_a0.7 : construtiva RCL (alpha=0,7) + GRASP alpha=0,7, 100 iterações, VND (Ins+Swap+Bloco)
#   SA_EDD     : EDD + Setup -> Simulated Annealing auto-calibrado (0,95; L=50)
#   SA_RCL     : RCL (alpha=0,3) -> Simulated Annealing auto-calibrado
#   BT_EDD     : EDD + Setup -> Busca Tabu (parâmetros padrão)
#   BT_RCL     : RCL (alpha=0,3) -> Busca Tabu (parâmetros padrão)
#
# Cada execução usa random.seed(semente) ANTES da construtiva, logo qualquer
# linha do CSV pode ser reproduzida isoladamente. As sementes 1..R são as
# mesmas para todos os métodos (as sementes 101..105 foram usadas apenas no
# piloto de parâmetros da Busca Tabu e não entram aqui).
#
# Saída: resultados_estatisticos/replicacoes.csv (uma linha por execução,
# gravada assim que a execução termina; o script pode ser interrompido e
# retomado — execuções já gravadas são puladas).
#
# Uso:
#   python experimento_estatistico.py              # 30 replicações, 2 processos
#   python experimento_estatistico.py 30 2         # replicações, processos
# =============================================================================
import csv
import os
import random
import sys
import time
from multiprocessing import Pool

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import (
    avaliar_sequencia,
    construtiva_edd_setup,
    construtiva_parcialmente_gulosa,
    grasp,
    simulated_annealing,
)
from busca_tabu import busca_tabu_detalhada, parametros_padrao

C_ATRASO = 600.0
C_ESTOQUE = 180.0
N_MAQ = 4
MATRIZ_SETUP = {
    'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0},
    'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
    'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0},
}
VIZ = ['insercao', 'swap', 'bloco']

# Ótimos globais certificados pelo Branch-and-Bound (logs em resultados/cenario_N)
OTIMO_BNB = {1: 7920.0, 2: 20790.0, 3: 42570.0, 4: 41040.0, 5: 44460.0}

METODOS = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL']

PASTA_SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados_estatisticos")
ARQ_CSV = os.path.join(PASTA_SAIDA, "replicacoes.csv")
CAMPOS = [
    'cenario', 'n_ops', 'metodo', 'construtiva', 'semente',
    'custo_inicial', 'custo_final', 'otimo_bnb', 'rpd_pct', 'atingiu_otimo',
    'tempo_s', 'avaliacoes', 'iteracoes_bt', 'iter_melhor_bt', 'sequencia',
]

_CACHE_DADOS = {}


def _dados(cenario):
    if cenario not in _CACHE_DADOS:
        _CACHE_DADOS[cenario] = carrega_cenario(f"cenario_{cenario}.csv")
    return _CACHE_DADOS[cenario]


def executar_uma(tarefa):
    """Executa (cenário, método, semente) e devolve a linha do CSV."""
    cenario, metodo, semente = tarefa
    dados = _dados(cenario)
    random.seed(semente)
    t0 = time.perf_counter()
    it_bt = it_melhor_bt = ''

    if metodo.startswith('GRASP'):
        alpha = float(metodo.split('_a')[1])
        construtiva = f"RCL a={alpha}"
        seq0, _ = construtiva_parcialmente_gulosa(dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ, alpha)
        c0 = avaliar_sequencia(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ)
        seq, custo, aval, _ = grasp(dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, n_maq=N_MAQ,
                                    alpha=alpha, max_iter=100, estruturas=VIZ, seq_inicial=seq0)
    else:
        if metodo.endswith('EDD'):
            construtiva = "EDD+Setup"
            seq0, _ = construtiva_edd_setup(dados, MATRIZ_SETUP, peso_setup=5.0)
        else:
            construtiva = "RCL a=0.3"
            seq0, _ = construtiva_parcialmente_gulosa(dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ, 0.3)
        c0 = avaliar_sequencia(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ)
        if metodo.startswith('SA'):
            seq, custo, aval, _ = simulated_annealing(
                seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, n_maq=N_MAQ,
                temp_inicial=None, taxa_resfriamento=0.95, iter_por_temp=50, estruturas=VIZ)
        else:
            r = busca_tabu_detalhada(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE,
                                     n_maq=N_MAQ, estruturas=VIZ, intervalo_log=0)
            seq, custo, aval = r['seq'], r['custo'], r['avaliacoes']
            it_bt, it_melhor_bt = r['iteracoes'], r['iter_melhor']

    tempo = time.perf_counter() - t0

    # conferência independente do custo devolvido por cada método
    custo_conf = avaliar_sequencia(seq, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ)
    if abs(custo_conf - custo) > 1e-4 or sorted(seq) != sorted(x['op'] for x in dados):
        raise AssertionError(f"Solução inconsistente em {tarefa}: {custo} vs {custo_conf}")

    otimo = OTIMO_BNB[cenario]
    return {
        'cenario': cenario, 'n_ops': len(dados), 'metodo': metodo, 'construtiva': construtiva,
        'semente': semente, 'custo_inicial': round(c0, 2), 'custo_final': round(custo_conf, 2),
        'otimo_bnb': otimo, 'rpd_pct': round(100.0 * (custo_conf - otimo) / otimo, 6),
        'atingiu_otimo': int(abs(custo_conf - otimo) < 1e-6), 'tempo_s': round(tempo, 4),
        'avaliacoes': aval, 'iteracoes_bt': it_bt, 'iter_melhor_bt': it_melhor_bt,
        'sequencia': '-'.join(seq),
    }


# tempo aproximado por execução (s), só para ordenar as tarefas (mais pesadas primeiro)
_PESO = {('GRASP_a0.7', 4): 106, ('GRASP_a0.3', 4): 45, ('GRASP_a0.7', 5): 34,
         ('GRASP_a0.3', 5): 24, ('GRASP_a0.7', 3): 5.4, ('GRASP_a0.3', 3): 3.6}


def main(n_rep=30, n_proc=2):
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    feitas = set()
    if os.path.exists(ARQ_CSV):
        with open(ARQ_CSV, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                feitas.add((int(row['cenario']), row['metodo'], int(row['semente'])))
    tarefas = [(c, m, s) for c in range(1, 6) for m in METODOS for s in range(1, n_rep + 1)
               if (c, m, s) not in feitas]
    tarefas.sort(key=lambda t: -_PESO.get((t[1], t[0]), 1.0))
    print(f"{len(feitas)} execuções já gravadas; {len(tarefas)} pendentes. Processos: {n_proc}", flush=True)

    novo = not os.path.exists(ARQ_CSV)
    t0 = time.perf_counter()
    with open(ARQ_CSV, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        with Pool(n_proc) as pool:
            for k, linha in enumerate(pool.imap_unordered(executar_uma, tarefas), start=1):
                w.writerow(linha)
                f.flush()
                if k % 10 == 0 or k == len(tarefas):
                    print(f"[{k}/{len(tarefas)}] {time.perf_counter() - t0:7.1f}s | último: "
                          f"C{linha['cenario']} {linha['metodo']} s{linha['semente']} "
                          f"RPD={linha['rpd_pct']:.2f}% t={linha['tempo_s']:.2f}s", flush=True)
    print("Concluído.", flush=True)


if __name__ == "__main__":
    n_rep = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    n_proc = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    main(n_rep, n_proc)
