# =============================================================================
# piloto_busca_tabu.py
# Piloto usado para escolher a duração tabu (tenure) ANTES do experimento.
# Sementes 101..105 (o experimento estatístico usa 1..30). Cenários 3, 4 e 5.
# Resultado registrado em resultados_estatisticos/piloto/piloto_v2_atributo_final.csv
# (piloto_v1_... é o mesmo piloto com a 1ª versão do atributo tabu, que ciclava).
# Configuração escolhida: A (tenure ~ U[n/4, n/2]), que é o padrão de busca_tabu.py.
# =============================================================================
import csv, os, random, sys, time
import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import construtiva_edd_setup, construtiva_parcialmente_gulosa
import busca_tabu as bt

MS = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0}, 'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
      'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
OT = {1: 7920.0, 2: 20790.0, 3: 42570.0, 4: 41040.0, 5: 44460.0}
CONFIGS = {
    'E_t1-3_s10n': lambda n: dict(tenure_min=1, tenure_max=3, max_iter=50 * n, max_iter_sem_melhora=10 * n),
    'A_tn/4-n/2_s10n': lambda n: dict(tenure_min=max(3, round(n / 4)), tenure_max=max(5, round(n / 2)),
                                      max_iter=50 * n, max_iter_sem_melhora=10 * n),
    'B_t5-10_s10n': lambda n: dict(tenure_min=5, tenure_max=10, max_iter=50 * n, max_iter_sem_melhora=10 * n),
    'C_tn/2-n_s10n': lambda n: dict(tenure_min=max(3, round(n / 2)), tenure_max=n, max_iter=50 * n,
                                    max_iter_sem_melhora=10 * n),
    'D_t2-5_s10n': lambda n: dict(tenure_min=2, tenure_max=5, max_iter=50 * n, max_iter_sem_melhora=10 * n),
}

if __name__ == "__main__":
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "resultados_estatisticos", "piloto", "piloto_reexecucao.csv")
    with open(saida, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['config', 'cenario', 'semente', 'inicio', 'custo', 'rpd', 'tempo', 'iteracoes'])
        for c in [3, 4, 5]:
            dados = carrega_cenario(f'cenario_{c}.csv')
            n = len(dados)
            for nome, fpar in CONFIGS.items():
                for seed in range(101, 106):
                    for ini in ['edd', 'rcl']:
                        random.seed(seed)
                        if ini == 'edd':
                            s0, _ = construtiva_edd_setup(dados, MS, 5.0)
                        else:
                            s0, _ = construtiva_parcialmente_gulosa(dados, MS, 600., 180., 4, 0.3)
                        t = time.perf_counter()
                        r = bt.busca_tabu_detalhada(s0, dados, MS, 600., 180., 4, intervalo_log=0, **fpar(n))
                        dt = time.perf_counter() - t
                        w.writerow([nome, c, seed, ini, r['custo'], round(100 * (r['custo'] - OT[c]) / OT[c], 3),
                                    round(dt, 3), r['iteracoes']])
    print("Piloto gravado em", saida)
