# =============================================================================
# experimento_bt_robustez.py
# Experimento COMPLEMENTAR, feito após a verificação final independente, para
# responder a três ressalvas sobre a Busca Tabu (BT):
#
#  (a) "Tempo igual" era circular: o orçamento T era o tempo da própria BT,
#      que rodava sem limite. Aqui a BT roda COM LIMITE de tempo de T/2 e T/4
#      (T = tempo de referência de orcamento_igual/calibracao.csv), enquanto
#      GRASP e SA tiveram T inteiro em experimento_orcamento_igual.py.
#  (b) BT a partir da EDD é quase determinística (poucas trajetórias
#      distintas). Aqui a BT parte de PERMUTAÇÕES ALEATÓRIAS (uma por semente),
#      nos 5 cenários, com os parâmetros padrão.
#  (c) Conta o número de trajetórias distintas por método e cenário no
#      experimento principal (pseudorreplicação).
#
# Saída: resultados_estatisticos/robustez_bt/{bt_tempo_limitado.csv,
#        bt_partida_aleatoria.csv, trajetorias_distintas.csv, resumo.txt}
# Uso:   python experimento_bt_robustez.py
# =============================================================================
import csv
import os
import random
import time

import numpy as np
import pandas as pd
from scipy import stats

import _compat_gurobi  # noqa: F401
from heuristicas import avaliar_sequencia, construtiva_edd_setup, construtiva_parcialmente_gulosa
from busca_tabu import busca_tabu_detalhada
import experimento_estatistico as ee

MS, CA, CE, NM, VIZ = ee.MATRIZ_SETUP, ee.C_ATRASO, ee.C_ESTOQUE, ee.N_MAQ, ee.VIZ
PASTA = os.path.join(ee.PASTA_SAIDA, "robustez_bt")
SEMENTES = range(1, 31)
linhas_txt = []


def p(s=""):
    print(s, flush=True)
    linhas_txt.append(s)


def _linha(c, metodo, semente, frac, seq0, r, tempo):
    dados = ee._dados(c)
    cc = avaliar_sequencia(r['seq'], dados, MS, CA, CE, NM)
    assert abs(cc - r['custo']) < 1e-4 and sorted(r['seq']) == sorted(x['op'] for x in dados)
    ot = ee.OTIMO_BNB[c]
    return {'cenario': c, 'metodo': metodo, 'fracao_T': frac, 'semente': semente,
            'custo_inicial': round(avaliar_sequencia(seq0, dados, MS, CA, CE, NM), 2),
            'custo_final': round(cc, 2), 'rpd_pct': round(100 * (cc - ot) / ot, 6),
            'atingiu_otimo': int(abs(cc - ot) < 1e-6), 'tempo_s': round(tempo, 4),
            'iteracoes': r['iteracoes'], 'parada': r['parada'], 'sequencia': '-'.join(r['seq'])}


def tempo_limitado():
    cal = pd.read_csv(os.path.join(ee.PASTA_SAIDA, "orcamento_igual", "calibracao.csv")).set_index('cenario')
    rows = []
    for c in (3, 4, 5):
        dados = ee._dados(c)
        T = float(cal.loc[c, 'T_bt_s'])
        for frac in (0.5, 0.25):
            for ini in ('EDD', 'RCL'):
                for s in SEMENTES:
                    random.seed(s)
                    t0 = time.perf_counter()
                    if ini == 'EDD':
                        seq0, _ = construtiva_edd_setup(dados, MS, 5.0)
                    else:
                        seq0, _ = construtiva_parcialmente_gulosa(dados, MS, CA, CE, NM, 0.3)
                    resto = max(0.0, frac * T - (time.perf_counter() - t0))  # construção conta no orçamento
                    r = busca_tabu_detalhada(seq0, dados, MS, CA, CE, NM, estruturas=VIZ,
                                             intervalo_log=0, tempo_limite=resto)
                    rows.append(_linha(c, f'BT_{ini}', s, frac, seq0, r, time.perf_counter() - t0))
    return pd.DataFrame(rows)


def partida_aleatoria():
    rows = []
    for c in range(1, 6):
        dados = ee._dados(c)
        for s in SEMENTES:
            random.seed(s)
            t0 = time.perf_counter()
            seq0 = [x['op'] for x in dados]
            random.shuffle(seq0)
            r = busca_tabu_detalhada(seq0, dados, MS, CA, CE, NM, estruturas=VIZ, intervalo_log=0)
            rows.append(_linha(c, 'BT_ALEAT', s, 1.0, seq0, r, time.perf_counter() - t0))
    return pd.DataFrame(rows)


def trajetorias_distintas():
    d = pd.read_csv(os.path.join(ee.PASTA_SAIDA, "replicacoes.csv"))
    # trajetória identificada por (nº de avaliações, sequência final, custo inicial)
    d['traj'] = d['avaliacoes'].astype(str) + '|' + d['sequencia'] + '|' + d['custo_inicial'].astype(str)
    t = d.groupby(['cenario', 'metodo']).agg(trajetorias_distintas=('traj', 'nunique'),
                                             solucoes_iniciais_distintas=('custo_inicial', 'nunique'),
                                             sequencias_finais_distintas=('sequencia', 'nunique')).reset_index()
    return t


def fisher_vs(df_bt, c, metodo_bt, frac, ref):
    """Fisher exato: BT com fração do tempo x cada método do experimento de tempo igual (T inteiro)."""
    a = df_bt[(df_bt.cenario == c) & (df_bt.metodo == metodo_bt) & (df_bt.fracao_T == frac)].atingiu_otimo
    out = []
    for m in ee.METODOS:
        if m.startswith('BT'):
            continue
        b = ref[(ref.cenario == c) & (ref.metodo == m)].atingiu_otimo
        _, pv = stats.fisher_exact([[a.sum(), len(a) - a.sum()], [b.sum(), len(b) - b.sum()]])
        out.append((m, int(b.sum()), pv))
    return int(a.sum()), out


def holm(pv):
    pv = np.asarray(pv, float)
    o = np.argsort(pv)
    aj = np.empty(len(pv))
    acc = 0
    for r, i in enumerate(o):
        acc = max(acc, (len(pv) - r) * pv[i])
        aj[i] = min(1, acc)
    return aj


def main():
    os.makedirs(PASTA, exist_ok=True)
    p("=" * 78)
    p("(a) BUSCA TABU COM TEMPO LIMITADO (T/2 e T/4) x GRASP e SA COM T INTEIRO")
    p("=" * 78)
    tl = tempo_limitado()
    tl.to_csv(os.path.join(PASTA, "bt_tempo_limitado.csv"), index=False)
    ref = pd.read_csv(os.path.join(ee.PASTA_SAIDA, "orcamento_igual", "replicacoes.csv"))
    cal = pd.read_csv(os.path.join(ee.PASTA_SAIDA, "orcamento_igual", "calibracao.csv")).set_index('cenario')
    for c in (3, 4, 5):
        T = cal.loc[c, 'T_bt_s']
        p(f"\nCenário {c}  (T = {T:.3f} s; GRASP/SA com T inteiro: "
          + ", ".join(f"{m} {int(ref[(ref.cenario == c) & (ref.metodo == m)].atingiu_otimo.sum())}/30"
                      for m in ee.METODOS if not m.startswith('BT')) + ")")
        for frac in (0.5, 0.25):
            for mb in ('BT_EDD', 'BT_RCL'):
                sub = tl[(tl.cenario == c) & (tl.metodo == mb) & (tl.fracao_T == frac)]
                ac, comp = fisher_vs(tl, c, mb, frac, ref)
                aj = holm([x[2] for x in comp])
                sig = [f"{m} ({k}/30, p_Holm={q:.4f})" for (m, k, _), q in zip(comp, aj) if q < 0.05]
                p(f"  {mb} com {frac:.2f}T: ótimo {ac}/30 | RPD médio {sub.rpd_pct.mean():.3f}% | "
                  f"t mediano {sub.tempo_s.median():.3f}s | paradas por tempo {int((sub.parada == 'tempo_limite').sum())}/30"
                  f" | melhor que (Fisher-Holm): {', '.join(sig) if sig else 'nenhum com significância'}")

    p("\n" + "=" * 78)
    p("(b) BUSCA TABU A PARTIR DE PERMUTAÇÕES ALEATÓRIAS (parâmetros padrão)")
    p("=" * 78)
    pa = partida_aleatoria()
    pa.to_csv(os.path.join(PASTA, "bt_partida_aleatoria.csv"), index=False)
    for c in range(1, 6):
        sub = pa[pa.cenario == c]
        p(f"Cenário {c}: ótimo em {int(sub.atingiu_otimo.sum())}/30 | RPD médio {sub.rpd_pct.mean():.3f}% "
          f"(máx {sub.rpd_pct.max():.2f}%) | soluções iniciais distintas {sub.custo_inicial.nunique()} | "
          f"custo inicial médio R$ {sub.custo_inicial.mean():,.0f} | t mediano {sub.tempo_s.median():.3f}s")
    p(f"Total: {int(pa.atingiu_otimo.sum())}/{len(pa)} no ótimo")

    p("\n" + "=" * 78)
    p("(c) TRAJETÓRIAS DISTINTAS EM 30 SEMENTES (experimento principal)")
    p("=" * 78)
    td = trajetorias_distintas()
    td.to_csv(os.path.join(PASTA, "trajetorias_distintas.csv"), index=False)
    piv = td.pivot(index='metodo', columns='cenario', values='trajetorias_distintas').loc[ee.METODOS]
    p(piv.to_string())
    with open(os.path.join(PASTA, "resumo.txt"), 'w', encoding='utf-8') as f:
        f.write("\n".join(linhas_txt) + "\n")


if __name__ == "__main__":
    main()
