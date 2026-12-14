# =============================================================================
# experimento_estatistico_ag.py
# Replicações do ALGORITMO GENÉTICO nos mesmos moldes dos outros métodos,
# sem editar experimento_estatistico.py nem experimento_orcamento_igual.py
# (apenas importa suas constantes e funções).
#
#   AG_EDD : população semeada com a EDD + Setup (1 indivíduo), 25% RCL e o
#            restante aleatório; parâmetros padrão de algoritmo_genetico.py
#   AG_RCL : idem, com o indivíduo semente vindo da RCL (alpha=0,3) — é a
#            MESMA solução inicial de SA_RCL, BT_RCL e GRASP_a0.3 para a mesma
#            semente (permite teste pareado).
#
# Modos:
#   principal : 30 sementes x 5 cenários x 2 variantes (300 execuções). Grava
#               resultados_estatisticos/com_ag/replicacoes_ag.csv e o arquivo
#               combinado com as 900 execuções anteriores (replicacoes.csv).
#   orcamento : cenários 3-5, AG com LIMITE DE TEMPO = T (tempo de referência
#               de orcamento_igual/calibracao.csv, o mesmo dado a GRASP e SA),
#               contando a construtiva. Grava
#               resultados_estatisticos/orcamento_igual/com_ag/replicacoes_ag.csv
#               e o combinado com as 540 execuções anteriores.
#
# Uso:  python experimento_estatistico_ag.py principal [processos]
#       python experimento_estatistico_ag.py orcamento [processos]
# =============================================================================
import csv
import os
import random
import sys
import time
from multiprocessing import Pool

import pandas as pd

import _compat_gurobi  # noqa: F401
from heuristicas import avaliar_sequencia, construtiva_edd_setup, construtiva_parcialmente_gulosa
from algoritmo_genetico import algoritmo_genetico_detalhado
import experimento_estatistico as ee

MS, CA, CE, NM = ee.MATRIZ_SETUP, ee.C_ATRASO, ee.C_ESTOQUE, ee.N_MAQ
METODOS_AG = ['AG_EDD', 'AG_RCL']
CAMPOS = ee.CAMPOS + ['geracoes_ag', 'ger_melhor_ag', 'parada_ag']


def executar(tarefa):
    cenario, metodo, semente, limite = tarefa
    dados = ee._dados(cenario)
    random.seed(semente)
    t0 = time.perf_counter()
    if metodo == 'AG_EDD':
        construtiva = "EDD+Setup"
        seq0, _ = construtiva_edd_setup(dados, MS, peso_setup=5.0)
    else:
        construtiva = "RCL a=0.3"
        seq0, _ = construtiva_parcialmente_gulosa(dados, MS, CA, CE, NM, 0.3)
    c0 = avaliar_sequencia(seq0, dados, MS, CA, CE, NM)
    resto = None if limite is None else max(0.0, limite - (time.perf_counter() - t0))
    r = algoritmo_genetico_detalhado(seq0, dados, MS, CA, CE, NM, tempo_limite=resto, intervalo_log=0)
    tempo = time.perf_counter() - t0
    cc = avaliar_sequencia(r['seq'], dados, MS, CA, CE, NM)
    if abs(cc - r['custo']) > 1e-4 or sorted(r['seq']) != sorted(x['op'] for x in dados):
        raise AssertionError(f"Solução inconsistente em {tarefa}")
    ot = ee.OTIMO_BNB[cenario]
    return {'cenario': cenario, 'n_ops': len(dados), 'metodo': metodo, 'construtiva': construtiva,
            'semente': semente, 'custo_inicial': round(c0, 2), 'custo_final': round(cc, 2),
            'otimo_bnb': ot, 'rpd_pct': round(100.0 * (cc - ot) / ot, 6),
            'atingiu_otimo': int(abs(cc - ot) < 1e-6), 'tempo_s': round(tempo, 4),
            'avaliacoes': r['avaliacoes'], 'iteracoes_bt': '', 'iter_melhor_bt': '',
            'sequencia': '-'.join(r['seq']), 'geracoes_ag': r['geracoes'],
            'ger_melhor_ag': r['ger_melhor'], 'parada_ag': r['parada']}


def rodar(tarefas, arq, n_proc):
    feitas = set()
    if os.path.exists(arq):
        with open(arq, newline='', encoding='utf-8') as f:
            feitas = {(int(r['cenario']), r['metodo'], int(r['semente'])) for r in csv.DictReader(f)}
    tarefas = [t for t in tarefas if (t[0], t[1], t[2]) not in feitas]
    tarefas.sort(key=lambda t: -t[0] if t[0] != 4 else -10)  # mais pesadas primeiro
    print(f"{len(feitas)} já gravadas; {len(tarefas)} pendentes.", flush=True)
    novo = not os.path.exists(arq)
    t0 = time.perf_counter()
    with open(arq, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        with Pool(n_proc) as pool:
            for k, linha in enumerate(pool.imap_unordered(executar, tarefas), start=1):
                w.writerow(linha)
                f.flush()
                if k % 30 == 0 or k == len(tarefas):
                    print(f"[{k}/{len(tarefas)}] {time.perf_counter() - t0:.0f}s", flush=True)


def combinar(arq_antigo, arq_ag, arq_saida):
    """Junta as execuções anteriores (inalteradas) com as do AG."""
    a = pd.read_csv(arq_antigo)
    b = pd.read_csv(arq_ag)
    pd.concat([a, b], ignore_index=True).to_csv(arq_saida, index=False)
    print(f"Combinado: {len(a)} + {len(b)} = {len(a) + len(b)} linhas -> {arq_saida}")


def main(modo, n_proc):
    if modo == 'principal':
        pasta = os.path.join(ee.PASTA_SAIDA, "com_ag")
        os.makedirs(pasta, exist_ok=True)
        tarefas = [(c, m, s, None) for c in range(1, 6) for m in METODOS_AG for s in range(1, 31)]
        rodar(tarefas, os.path.join(pasta, "replicacoes_ag.csv"), n_proc)
        combinar(ee.ARQ_CSV, os.path.join(pasta, "replicacoes_ag.csv"), os.path.join(pasta, "replicacoes.csv"))
    elif modo == 'orcamento':
        base = os.path.join(ee.PASTA_SAIDA, "orcamento_igual")
        pasta = os.path.join(base, "com_ag")
        os.makedirs(pasta, exist_ok=True)
        cal = pd.read_csv(os.path.join(base, "calibracao.csv")).set_index('cenario')
        tarefas = [(c, m, s, float(cal.loc[c, 'T_bt_s'])) for c in (3, 4, 5) for m in METODOS_AG
                   for s in range(1, 31)]
        rodar(tarefas, os.path.join(pasta, "replicacoes_ag.csv"), n_proc)
        combinar(os.path.join(base, "replicacoes.csv"), os.path.join(pasta, "replicacoes_ag.csv"),
                 os.path.join(pasta, "replicacoes.csv"))
    else:
        raise SystemExit("modo deve ser 'principal' ou 'orcamento'")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else 'principal', int(sys.argv[2]) if len(sys.argv) > 2 else 2)
