# =============================================================================
# analise_estatistica_com_ag.py
# Testes de hipótese com os 8 métodos (6 anteriores + AG_EDD e AG_RCL).
#
# NÃO edita analise_estatistica.py: importa o módulo e apenas troca, em tempo
# de execução, a lista de métodos, rótulos, cores e pastas de saída; todas as
# funções estatísticas (já validadas e verificadas pela revisão) são as mesmas.
# Acrescenta: (i) conferência de que AG_RCL parte da mesma solução RCL dos
# outros métodos *_RCL; (ii) comparações pareadas AG_RCL x BT_RCL e
# AG_RCL x SA_RCL (Wilcoxon exato); (iii) comparação com os resultados de
# execução única incluindo os logs do AG; (iv) contagem de trajetórias distintas.
#
# Uso:
#   python analise_estatistica_com_ag.py principal
#   python analise_estatistica_com_ag.py orcamento
# =============================================================================
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

import analise_estatistica as A

METODOS8 = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL', 'AG_EDD', 'AG_RCL']
A.METODOS = METODOS8
A.ROTULO.update({'AG_EDD': 'Alg. Genético (EDD)', 'AG_RCL': 'Alg. Genético (RCL)'})
A.CURTO.update({'AG_EDD': 'AG\nEDD', 'AG_RCL': 'AG\nRCL'})
# slots 7 e 8 da paleta categórica validada (as 6 cores anteriores não mudam)
A.COR.update({'AG_EDD': '#6a4ce2', 'AG_RCL': '#ec4647'})


def configurar(modo):
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados_estatisticos")
    if modo == 'principal':
        A.PASTA = os.path.join(base, "com_ag")
        A.SUFIXO = " (AG = Algoritmo Genético)"
    else:
        A.PASTA = os.path.join(base, "orcamento_igual", "com_ag")
        A.SUFIXO = " — orçamento de tempo igual (AG = Algoritmo Genético)"
    A.PASTA_FIG = os.path.join(A.PASTA, "figuras")
    A.ARQ = os.path.join(A.PASTA, "replicacoes.csv")


def conferencia_ag(df):
    A.p("\nConferência adicional (AG):")
    piv = df[df.metodo.isin(['SA_RCL', 'AG_RCL'])].pivot_table(
        index=['cenario', 'semente'], columns='metodo', values='custo_inicial', observed=True)
    iguais = np.isclose(piv['SA_RCL'], piv['AG_RCL']).mean()
    A.p(f"  AG_RCL parte da mesma solução RCL de SA_RCL/BT_RCL/GRASP_a0.3: {100 * iguais:.1f}% dos pares")
    ag = df[df.metodo.isin(['AG_EDD', 'AG_RCL'])]
    if 'parada_ag' in ag:
        A.p("  Critério de parada do AG: " + str(ag.parada_ag.value_counts().to_dict()))
    return iguais == 1.0


def pareados_ag(df):
    A.p("\n" + "=" * 78)
    A.p("8b. COMPARAÇÕES PAREADAS COM O AG (mesma solução inicial RCL por semente; Wilcoxon exato)")
    A.p("=" * 78)
    linhas = []
    for outro in ('BT_RCL', 'SA_RCL'):
        for c in sorted(df.cenario.unique()):
            a = df[(df.cenario == c) & (df.metodo == 'AG_RCL')].set_index('semente').sort_index()
            b = df[(df.cenario == c) & (df.metodo == outro)].set_index('semente').sort_index()
            assert np.allclose(a.custo_inicial.values, b.custo_inicial.values)
            d = a.rpd_pct.values - b.rpd_pct.values  # > 0: o outro é melhor
            outro_melhor = int((d > 1e-9).sum())
            ag_melhor = int((d < -1e-9).sum())
            w, pv = A.wilcoxon_exato(a.rpd_pct.values, b.rpd_pct.values)
            linhas.append({'comparacao': f'AG_RCL x {outro}', 'cenario': c, 'AG_melhor': ag_melhor,
                           f'outro_melhor': outro_melhor, 'empates': 30 - ag_melhor - outro_melhor,
                           'dif_media_rpd_AG_menos_outro': d.mean(), 'W_mais': w, 'p_exato': pv})
            A.p(f"AG_RCL x {outro:<7} C{c}: AG melhor {ag_melhor:2d} | {outro} melhor {outro_melhor:2d} | "
                f"empates {30 - ag_melhor - outro_melhor:2d} | ΔRPD médio (AG − {outro}) = {d.mean():+.3f} p.p. | "
                f"p exato = {A.fmt_p(pv)}")
    pd.DataFrame(linhas).to_csv(os.path.join(A.PASTA, "pareado_AG_RCL.csv"), index=False, float_format="%.6g")


def mann_whitney_holm(df):
    """Robustez: Mann-Whitney bilateral par a par (postos calculados SÓ com os
    2 grupos do par, logo independentes de quais outros métodos estão no
    conjunto), com Holm sobre os 28 pares de cada cenário. Complementa o Dunn,
    cujos postos são conjuntos e mudam quando se acrescentam métodos."""
    from scipy import stats
    import itertools
    A.p("\n" + "=" * 78)
    A.p("4b. ROBUSTEZ: MANN-WHITNEY PAR A PAR + HOLM (28 pares por cenário) — RPD")
    A.p("=" * 78)
    linhas = []
    for c in sorted(df.cenario.unique()):
        sub = df[df.cenario == c]
        g = {m: sub[sub.metodo == m].rpd_pct.values for m in A.METODOS}
        if np.ptp(np.concatenate(list(g.values()))) == 0:
            A.p(f"Cenário {c}: sem variação.")
            continue
        tab = []
        for a, b in itertools.combinations(A.METODOS, 2):
            if np.ptp(np.concatenate([g[a], g[b]])) == 0:
                pv = 1.0
            else:
                pv = stats.mannwhitneyu(g[a], g[b], alternative='two-sided').pvalue
            tab.append({'cenario': c, 'A': a, 'B': b, 'p_bruto': pv, 'A12': A.a12(g[a], g[b])})
        t = pd.DataFrame(tab)
        t['p_holm'] = A.holm(t.p_bruto.values)
        linhas.append(t)
        sig = t[t.p_holm < 0.05]
        A.p(f"Cenário {c}: {len(sig)} de {len(t)} pares significativos")
    out = pd.concat(linhas, ignore_index=True) if linhas else pd.DataFrame()
    out.to_csv(os.path.join(A.PASTA, "mann_whitney_holm.csv"), index=False, float_format="%.6g")
    return out


def anteriores_com_ag(df):
    A.p("\n" + "=" * 78)
    A.p("9. EXECUÇÃO ÚNICA (logs) x DISTRIBUIÇÃO DAS 30 REPLICAÇÕES — inclui o AG")
    A.p("=" * 78)
    mapa = {'rcl_a0.3_grasp_a0.3_it100': 'GRASP_a0.3', 'rcl_a0.7_grasp_a0.7_it100': 'GRASP_a0.7',
            'edd_simulated_annealing': 'SA_EDD', 'rcl_a0.3_simulated_annealing': 'SA_RCL',
            'edd_busca_tabu': 'BT_EDD', 'rcl_a0.3_busca_tabu': 'BT_RCL',
            'edd_algoritmo_genetico': 'AG_EDD', 'rcl_a0.3_algoritmo_genetico': 'AG_RCL'}
    linhas = []
    for arq in sorted(glob.glob(os.path.join(A.BASE, "resultados", "cenario_*", "log_cenario*.txt"))):
        m = re.match(r"log_cenario(\d+)_(.+)\.txt", os.path.basename(arq))
        if not m or m.group(2) not in mapa:
            continue
        c, met = int(m.group(1)), mapa[m.group(2)]
        txt = open(arq, encoding='utf-8').read()
        resumo = txt[txt.index("RESUMO FINAL"):]
        custo = float(re.search(r"Custo Final: R\$ ([\d\.]+)", resumo).group(1))
        x = df[(df.cenario == c) & (df.metodo == met)]
        linhas.append({'cenario': c, 'metodo': met, 'custo_execucao_unica': custo,
                       'custo_medio_30': x.custo_final.mean(), 'taxa_otimo_30_pct': 100 * x.atingiu_otimo.mean(),
                       'pct_melhores': 100 * (x.custo_final < custo - 1e-6).mean(),
                       'pct_iguais': 100 * (np.abs(x.custo_final - custo) <= 1e-6).mean(),
                       'pct_piores': 100 * (x.custo_final > custo + 1e-6).mean()})
    t = pd.DataFrame(linhas).sort_values(['cenario', 'metodo'])
    t.to_csv(os.path.join(A.PASTA, "comparacao_resultados_anteriores.csv"), index=False, float_format="%.4f")
    for _, r in t[t.metodo.str.startswith('AG')].iterrows():
        A.p(f"C{r.cenario} {A.ROTULO[r.metodo]:<20} execução única R$ {r.custo_execucao_unica:>10,.2f} | "
            f"30 rep.: média R$ {r.custo_medio_30:>10,.2f}, ótimo em {r.taxa_otimo_30_pct:5.1f}% | "
            f"melhores/iguais/piores: {r.pct_melhores:.0f}/{r.pct_iguais:.0f}/{r.pct_piores:.0f}%")


def trajetorias(df):
    df = df.copy()
    df['traj'] = df['avaliacoes'].astype(str) + '|' + df['sequencia'] + '|' + df['custo_inicial'].astype(str)
    t = df.groupby(['cenario', 'metodo'], observed=True)['traj'].nunique().unstack()[A.METODOS]
    t.to_csv(os.path.join(A.PASTA, "trajetorias_distintas.csv"))
    A.p("\nTrajetórias distintas em 30 sementes:\n" + t.T.to_string())


def diagrama_cd(pm, cd, ncen):
    """Redesenha o diagrama de diferença crítica com espaçamento para 8 métodos
    (o desenho de analise_estatistica.py foi dimensionado para 6)."""
    import matplotlib.pyplot as plt
    k = len(A.METODOS)
    fig, ax = plt.subplots(figsize=(9, 0.3 * k + 1.4))
    ax.set_xlim(0.3, k + 0.7)
    ax.set_ylim(0.45 - 0.42 * ((k + 1) // 2 - 1) - 0.3, 1.25)
    ax.axis('off')
    ax.hlines(0.75, 1, k, color=A.TXT2, lw=1)
    for r in range(1, k + 1):
        ax.vlines(r, 0.70, 0.80, color=A.TXT2, lw=1)
        ax.text(r, 0.86, str(r), ha='center', fontsize=8, color=A.TXT2)
    ax.hlines(1.08, 1, 1 + cd, color=A.TXT, lw=2)
    ax.text(1 + cd / 2, 1.11, f"CD = {cd:.2f}", ha='center', va='bottom', fontsize=8)
    ordem = pm.sort_values()
    metade = (k + 1) // 2
    for i, (m, r) in enumerate(ordem.items()):
        esquerda = i < metade
        j = i if esquerda else k - 1 - i
        y = 0.45 - 0.42 * j
        ax.scatter([r], [0.75], s=40, color=A.COR[m], zorder=3, edgecolor='white', lw=1.2)
        ax.plot([r, r], [0.75, y], color=A.COR[m], lw=1)
        xt = 0.75 if esquerda else k + 0.25
        ax.plot([r, xt], [y, y], color=A.COR[m], lw=1)
        ax.text(xt - 0.05 if esquerda else xt + 0.05, y, f"{A.ROTULO[m]} ({r:.2f})",
                ha='right' if esquerda else 'left', va='center', fontsize=8)
    ax.set_title(f"Postos médios do RPD nos {ncen} cenários (Friedman/Nemenyi; 1 = melhor)" + A.SUFIXO,
                 fontsize=10, pad=10)
    fig.tight_layout()
    fig.savefig(os.path.join(A.PASTA_FIG, "diferenca_critica_nemenyi.png"), dpi=200, bbox_inches='tight')
    plt.close(fig)


def main(modo):
    configurar(modo)
    A.saida_txt.clear()
    df = A.carregar()
    ok = A.conferencias(df) and conferencia_ag(df)
    if not ok:
        A.p("ATENÇÃO: conferências falharam.")
    desc = A.descritiva(df)
    A.pressupostos(df)
    A.testes_por_cenario(df)
    mann_whitney_holm(df)
    A.taxa_de_acerto(df)
    A.testes_por_cenario(df, 'tempo_s', 'tempo (s)', 'kruskal_wallis_tempo.csv', 'dunn_holm_tempo.csv')
    fr_rpd, pares_rpd, pm, cd = A.friedman_global(df)
    fr_t, _pares_t, _pm, _cd = A.friedman_global(df, 'tempo_s', 'tempo médio (s)')
    pd.concat([fr_rpd, fr_t]).to_csv(os.path.join(A.PASTA, "friedman_global.csv"), index=False, float_format="%.6g")
    pares_rpd.to_csv(os.path.join(A.PASTA, "nemenyi_rpd.csv"), index=False, float_format="%.4f")
    A.pareado_rcl(df)
    pareados_ag(df)
    if modo == 'principal':
        anteriores_com_ag(df)
    trajetorias(df)
    A.graficos(df, desc, pm, cd)
    diagrama_cd(pm, cd, df.cenario.nunique())
    with open(os.path.join(A.PASTA, "resumo_testes.txt"), 'w', encoding='utf-8') as f:
        f.write("\n".join(A.saida_txt) + "\n")
    print(f"\nArquivos gravados em {os.path.abspath(A.PASTA)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else 'principal')
