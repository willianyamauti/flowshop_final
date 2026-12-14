# =============================================================================
# executa_algoritmo_genetico.py
# Roda o Algoritmo Genético nos 5 cenários (semente EDD e semente RCL alpha=0,3), no
# MESMO formato de executa_grasp_sa.py: log com "RESUMO FINAL DA EXECUÇÃO",
# gráfico de Gantt e atualização da tabela comparativa PNG de cada cenário.
#
# Arquivo NOVO. Diferenças em relação a executa_grasp_sa.py:
#   * NÃO apaga os logs anteriores (os logs do B&B de 9.000 s seriam perdidos);
#     apenas acrescenta/substitui os logs do Algoritmo Genético.
#   * Semente fixa (SEMENTE) para a execução ser reproduzível.
#   * Antes de regerar a tabela PNG, guarda uma cópia da tabela anterior como
#     tabela_comparativa_cenario_N_antes_algoritmo_genetico.png (só na 1ª vez).
#
# Uso:  python executa_algoritmo_genetico.py
# =============================================================================
import os
import random
import shutil
import time

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import (
    avaliar_sequencia,
    construtiva_edd_setup,
    construtiva_parcialmente_gulosa,
    gerar_grafico_gantt,
)
from gera_tabela_cenario import processar_cenario
from algoritmo_genetico import algoritmo_genetico_detalhado

C_ATRASO = 600.0
C_ESTOQUE = 180.0
N_MAQ = 4
SEMENTE = 1
MATRIZ_SETUP = {
    'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0},
    'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
    'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0},
}
VIZ_PADRAO = ['insercao', 'swap', 'bloco']
CONFIGURACOES = [
    {"tipo_const": "edd", "alpha": 0.0},
    {"tipo_const": "rcl", "alpha": 0.3},
]
PASTA_RESULTADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados")


def executar(num_cenario, cfg, dados):
    random.seed(SEMENTE)
    t0 = time.perf_counter()
    if cfg["tipo_const"] == "edd":
        nome_const, slug_const = "Estratégia A (EDD + Setup)", "edd"
        seq0, log_const = construtiva_edd_setup(dados, MATRIZ_SETUP, peso_setup=5.0)
    else:
        a = cfg["alpha"]
        nome_const, slug_const = f"Estratégia B (Parcialmente Gulosa RCL alpha={a})", f"rcl_a{a}"
        seq0, log_const = construtiva_parcialmente_gulosa(dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ, a)
    c0 = avaliar_sequencia(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ)

    r = algoritmo_genetico_detalhado(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE,
                                     n_maq=N_MAQ)
    tempo = time.perf_counter() - t0
    seq, custo = r['seq'], r['custo']
    reducao = (c0 - custo) / c0 * 100.0 if c0 > 0 else 0.0

    pasta = os.path.join(PASTA_RESULTADOS, f"cenario_{num_cenario}")
    os.makedirs(pasta, exist_ok=True)
    slug_alg = "algoritmo_genetico"
    nome_png = os.path.join(pasta, f"gantt_cenario{num_cenario}_{slug_const}_{slug_alg}.png")
    nome_log = os.path.join(pasta, f"log_cenario{num_cenario}_{slug_const}_{slug_alg}.txt")

    try:
        gerar_grafico_gantt(seq, dados, MATRIZ_SETUP,
                            f"Gantt - Cenário {num_cenario} ({slug_const.upper()} + ALGORITMO GENÉTICO)",
                            nome_png, c_atraso=C_ATRASO, c_estoque=C_ESTOQUE, n_maq=N_MAQ)
    except Exception as e:  # noqa: BLE001
        print(f"  [AVISO] Falha ao gerar Gantt: {e}")

    with open(nome_log, 'w', encoding='utf-8') as f:
        for linha in log_const + r['log']:
            f.write(linha + "\n")
        f.write("\n" + "=" * 65 + "\n")
        f.write("RESUMO FINAL DA EXECUÇÃO:\n")
        f.write(f"Cenário: cenario_{num_cenario}.csv\n")
        f.write(f"Construtiva: {nome_const}\n")
        # gera_tabela_cenario.py monta o nome do método com o texto do refinamento
        f.write(f"Refinamento: Algoritmo Genetico (PMX + Mutação por Inserção)\n")
        f.write(f"Custo Inicial: R$ {c0:.2f}\n")
        f.write(f"Custo Final: R$ {custo:.2f}\n")
        f.write(f"Redução %: {reducao:.2f}%\n")
        f.write(f"Tempo Execução: {tempo:.4f} s\n")
        f.write(f"Iterações: {r['avaliacoes']}\n")
        f.write(f"Gerações: {r['geracoes']} (melhor na {r['ger_melhor']})\n")
        f.write(f"Sequência: {' -> '.join(seq)}\n")
        f.write(f"Gráfico Gantt: {nome_png}\n")
        f.write(f"Semente: {SEMENTE}\n")
        f.write("=" * 65 + "\n")
    print(f"  [OK] {slug_const} + algoritmo_genetico | Custo: R$ {custo:,.2f} ({reducao:.1f}%) | "
          f"Tempo: {tempo:.4f}s | ger={r['geracoes']} (melhor na {r['ger_melhor']})")


def main():
    for c in range(1, 6):
        print(f"\n=== CENÁRIO {c} ===")
        dados = carrega_cenario(f"cenario_{c}.csv")
        for cfg in CONFIGURACOES:
            executar(c, cfg, dados)
        pasta = os.path.join(PASTA_RESULTADOS, f"cenario_{c}")
        tab = os.path.join(pasta, f"tabela_comparativa_cenario_{c}.png")
        bak = os.path.join(pasta, f"tabela_comparativa_cenario_{c}_antes_algoritmo_genetico.png")
        if os.path.exists(tab) and not os.path.exists(bak):
            shutil.copy2(tab, bak)
        # processar_cenario usa caminho relativo "resultados": roda a partir da raiz do projeto
        cwd = os.getcwd()
        os.chdir(os.path.join(PASTA_RESULTADOS, ".."))
        try:
            processar_cenario(c)
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    main()
