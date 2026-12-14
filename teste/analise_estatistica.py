# =============================================================================
# analise_estatistica.py
# Testes de hipótese sobre as replicações de experimento_estatistico.py.
#
# Variável-resposta principal: RPD (%) em relação ao ótimo certificado pelo
# Branch-and-Bound,  RPD = 100 * (C_método - C_ótimo) / C_ótimo.
# Respostas secundárias: atingir ou não o ótimo (taxa de sucesso) e tempo (s).
#
# Roteiro (alfa = 0,05 em todos os testes):
#  1. Conferências: 30 replicações por célula; nenhum custo abaixo do ótimo
#     (se houvesse, o "ótimo" do B&B estaria errado).
#  2. Estatística descritiva por cenário x método.
#  3. Pressupostos da ANOVA paramétrica: Shapiro-Wilk (normalidade, por célula)
#     e Brown-Forsythe/Levene (homogeneidade de variâncias, por cenário).
#     Como são violados (RPD é limitado em 0, discreto e com muitos empates),
#     usa-se o teste não paramétrico de Kruskal-Wallis.
#  4. Por cenário: Kruskal-Wallis (H0: as 6 distribuições de RPD são iguais),
#     tamanho de efeito epsilon^2 e pós-teste de Dunn com correção de Holm,
#     com o tamanho de efeito A12 de Vargha-Delaney para cada par.
#  5. Por cenário: taxa de acerto do ótimo. Teste global por permutação
#     (qui-quadrado de Monte Carlo, 20.000 permutações) e pares por teste
#     exato de Fisher com correção de Holm.
#  6. Por cenário: tempo de execução (Kruskal-Wallis + Dunn-Holm).
#  7. Global (5 cenários como blocos): Friedman com correção de Iman-Davenport
#     e diferença crítica de Nemenyi (Demšar, 2006).
#  8. Comparação PAREADA SA_RCL x BT_RCL: com a mesma semente as duas partem
#     da MESMA solução RCL (conferido), então cabe Wilcoxon pareado.
#  9. Comparação com os resultados já obtidos (execução única de cada
#     configuração, logs em resultados/cenario_N): onde cada resultado antigo
#     cai na distribuição das 30 replicações.
# 10. Gráficos (boxplots, mapa de taxa de acerto, tempos, eficiência e CD).
#
# Referências: Kruskal & Wallis (1952); Dunn (1964); Holm (1979);
# Vargha & Delaney (2000); Friedman (1937); Iman & Davenport (1980);
# Demšar (2006) JMLR 7:1-30; Derrac et al. (2011) Swarm Evol. Comput. 1:3-18.
#
# Uso:  python analise_estatistica.py
# =============================================================================
import glob
import itertools
import os
import re

import numpy as np
import pandas as pd
from scipy import stats

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ALFA = 0.05
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PASTA = os.path.join(BASE, "resultados_estatisticos")
PASTA_FIG = os.path.join(PASTA, "figuras")
ARQ = os.path.join(PASTA, "replicacoes.csv")
# ANALISE_PASTA: analisa outra pasta (ex.: resultados_estatisticos/orcamento_igual)
# ANALISE_TITULO: texto acrescentado aos títulos dos gráficos
SUFIXO = os.environ.get("ANALISE_TITULO", "")
if os.environ.get("ANALISE_PASTA"):
    PASTA = os.environ["ANALISE_PASTA"]
    PASTA_FIG = os.path.join(PASTA, "figuras")
    ARQ = os.path.join(PASTA, "replicacoes.csv")

METODOS = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL']
ROTULO = {
    'GRASP_a0.3': 'GRASP α=0,3', 'GRASP_a0.7': 'GRASP α=0,7',
    'SA_EDD': 'SA (EDD)', 'SA_RCL': 'SA (RCL)',
    'BT_EDD': 'Busca Tabu (EDD)', 'BT_RCL': 'Busca Tabu (RCL)',
}
# paleta categórica validada (ordem fixa; a cor acompanha o método)
COR = dict(zip(METODOS, ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']))
CURTO = {'GRASP_a0.3': 'GRASP\n0,3', 'GRASP_a0.7': 'GRASP\n0,7', 'SA_EDD': 'SA\nEDD',
         'SA_RCL': 'SA\nRCL', 'BT_EDD': 'BT\nEDD', 'BT_RCL': 'BT\nRCL'}
TXT, TXT2, GRADE = '#191919', '#666666', '#e6e6e6'

saida_txt = []


def p(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    saida_txt.append(s)


def fmt_p(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    return "< 0,0001" if v < 1e-4 else f"{v:.4f}".replace('.', ',')


# -----------------------------------------------------------------------------
# Funções estatísticas auxiliares
# -----------------------------------------------------------------------------
def holm(pvals):
    """Correção de Holm-Bonferroni (devolve p ajustados, na ordem original)."""
    pv = np.asarray(pvals, float)
    m = len(pv)
    ordem = np.argsort(pv)
    ajust = np.empty(m)
    acum = 0.0
    for r, i in enumerate(ordem):
        acum = max(acum, (m - r) * pv[i])
        ajust[i] = min(1.0, acum)
    return ajust


def dunn_holm(grupos):
    """Pós-teste de Dunn (1964) com correção de empates e ajuste de Holm.
    grupos: dict nome -> array. Devolve DataFrame com z, p bruto e p Holm."""
    nomes = list(grupos)
    todos = np.concatenate([grupos[g] for g in nomes])
    N = len(todos)
    postos = stats.rankdata(todos)
    _, t = np.unique(todos, return_counts=True)
    corr_emp = (t ** 3 - t).sum() / (12.0 * (N - 1))
    s2 = N * (N + 1) / 12.0 - corr_emp
    rm, n, ini = {}, {}, 0
    for g in nomes:
        k = len(grupos[g])
        rm[g] = postos[ini:ini + k].mean()
        n[g] = k
        ini += k
    linhas = []
    for a, b in itertools.combinations(nomes, 2):
        se = np.sqrt(s2 * (1 / n[a] + 1 / n[b])) if s2 > 0 else np.nan
        z = (rm[a] - rm[b]) / se if se and se > 0 else 0.0
        pb = 2 * stats.norm.sf(abs(z)) if se and se > 0 else 1.0
        linhas.append({'A': a, 'B': b, 'posto_medio_A': rm[a], 'posto_medio_B': rm[b], 'z': z, 'p_bruto': pb})
    df = pd.DataFrame(linhas)
    df['p_holm'] = holm(df['p_bruto'].values)
    return df


def a12(x, y):
    """A12 de Vargha-Delaney para MINIMIZAÇÃO: P(X < Y) + 0,5 P(X = Y).
    > 0,5 significa que A tende a dar RPD MENOR (melhor) que B."""
    x, y = np.asarray(x), np.asarray(y)
    menor = (x[:, None] < y[None, :]).sum()
    igual = (x[:, None] == y[None, :]).sum()
    return (menor + 0.5 * igual) / (len(x) * len(y))


def magnitude_a12(v):
    d = abs(v - 0.5)
    return "desprezível" if d < 0.06 else "pequeno" if d < 0.14 else "médio" if d < 0.21 else "grande"


def qui2_permutacao(sucessos, n, n_perm=20000, seed=12345):
    """Teste de homogeneidade das proporções (k grupos) por permutação do
    estatístico qui-quadrado: não depende de contagens esperadas >= 5."""
    sucessos = np.asarray(sucessos)
    n = np.asarray(n)
    total_s = sucessos.sum()
    N = n.sum()
    if total_s == 0 or total_s == N:
        return np.nan, np.nan

    def chi2(s):
        e1 = n * total_s / N
        e0 = n - e1
        return (((s - e1) ** 2) / e1 + (((n - s) - e0) ** 2) / e0).sum()

    obs = chi2(sucessos)
    rng = np.random.default_rng(seed)
    rotulo = np.repeat(np.arange(len(n)), n)
    vetor = np.zeros(N, int)
    vetor[:total_s] = 1
    cont = 0
    for _ in range(n_perm):
        rng.shuffle(vetor)
        s = np.bincount(rotulo, weights=vetor, minlength=len(n))
        cont += chi2(s) >= obs - 1e-12
    return obs, (cont + 1) / (n_perm + 1)


# -----------------------------------------------------------------------------
def wilcoxon_exato(x, y):
    """p bilateral EXATO do teste de postos sinalizados de Wilcoxon, por
    enumeração da distribuição de W+ (programação dinâmica sobre os postos
    duplicados, o que trata empates nos |d|). Diferenças nulas são descartadas
    (zero_method='wilcox'). Devolve (W+, p)."""
    d = np.asarray(x, float) - np.asarray(y, float)
    d = d[np.abs(d) > 1e-12]
    m = len(d)
    if m == 0:
        return np.nan, np.nan
    r2 = np.rint(2 * stats.rankdata(np.abs(d))).astype(int)   # postos x2 (inteiros)
    w_obs = int(r2[d > 0].sum())
    total = int(r2.sum())
    dist = np.zeros(total + 1)
    dist[0] = 1.0
    for r in r2:
        novo = dist.copy()
        novo[r:] += dist[:total + 1 - r]
        dist = novo
    dist /= 2.0 ** m
    media = total / 2.0
    desvio = abs(w_obs - media)
    k = np.arange(total + 1)
    p = dist[np.abs(k - media) >= desvio - 1e-9].sum()
    return w_obs / 2.0, min(1.0, p)


def carregar():
    df = pd.read_csv(ARQ)
    df['metodo'] = pd.Categorical(df['metodo'], METODOS, ordered=True)
    return df


def conferencias(df):
    p("=" * 78)
    p("1. CONFERÊNCIAS DOS DADOS")
    p("=" * 78)
    cont = df.groupby(['cenario', 'metodo'], observed=False).size().unstack()
    p("Replicações por célula:\n" + cont.to_string())
    dup = df.duplicated(['cenario', 'metodo', 'semente']).sum()
    p(f"Linhas duplicadas (cenário, método, semente): {dup}")
    abaixo = df[df['custo_final'] < df['otimo_bnb'] - 1e-6]
    p(f"Execuções com custo ABAIXO do ótimo do B&B: {len(abaixo)} "
      f"({'o ótimo certificado não foi contradito' if len(abaixo) == 0 else 'ATENÇÃO: ótimo contradito!'})")
    # pareamento SA_RCL x BT_RCL x GRASP_a0.3: mesma solução inicial por semente?
    piv = df[df['metodo'].isin(['SA_RCL', 'BT_RCL', 'GRASP_a0.3'])].pivot_table(
        index=['cenario', 'semente'], columns='metodo', values='custo_inicial', observed=True)
    iguais = (np.isclose(piv['SA_RCL'], piv['BT_RCL']) & np.isclose(piv['SA_RCL'], piv['GRASP_a0.3'])).mean()
    p(f"Mesma solução inicial RCL (α=0,3) em SA_RCL, BT_RCL e GRASP_a0.3 por semente: {100 * iguais:.1f}% dos pares")
    return len(abaixo) == 0 and dup == 0 and (cont.values == cont.values.max()).all()


def descritiva(df):
    p("\n" + "=" * 78)
    p("2. ESTATÍSTICA DESCRITIVA (RPD % em relação ao ótimo do B&B)")
    p("=" * 78)
    g = df.groupby(['cenario', 'metodo'], observed=True)
    d = g.agg(n=('rpd_pct', 'size'), rpd_media=('rpd_pct', 'mean'), rpd_dp=('rpd_pct', 'std'),
              rpd_mediana=('rpd_pct', 'median'), rpd_min=('rpd_pct', 'min'), rpd_max=('rpd_pct', 'max'),
              taxa_otimo_pct=('atingiu_otimo', lambda x: 100 * x.mean()),
              custo_medio=('custo_final', 'mean'), tempo_medio_s=('tempo_s', 'mean'),
              tempo_mediano_s=('tempo_s', 'median'), avaliacoes_medianas=('avaliacoes', 'median')).reset_index()
    # IC 95% bootstrap (percentil) para a média do RPD
    rng = np.random.default_rng(2026)
    ic_inf, ic_sup = [], []
    for (_c, _m), sub in g:
        x = sub['rpd_pct'].values
        bs = rng.choice(x, size=(10000, len(x)), replace=True).mean(axis=1)
        ic_inf.append(np.percentile(bs, 2.5))
        ic_sup.append(np.percentile(bs, 97.5))
    d['ic95_media_inf'] = ic_inf
    d['ic95_media_sup'] = ic_sup
    d.to_csv(os.path.join(PASTA, "descritiva.csv"), index=False, float_format="%.4f")
    for c in sorted(df['cenario'].unique()):
        sub = d[d['cenario'] == c]
        p(f"\nCenário {c} (n = {df[df.cenario == c]['n_ops'].iloc[0]} OPs, ótimo = R$ {df[df.cenario == c]['otimo_bnb'].iloc[0]:,.2f})")
        p(f"  {'Método':<18}{'RPD méd':>9}{'DP':>8}{'IC95% méd':>18}{'Máx':>8}{'% ótimo':>9}{'t méd(s)':>10}")
        for _, r in sub.iterrows():
            p(f"  {ROTULO[r.metodo]:<18}{r.rpd_media:9.3f}{r.rpd_dp:8.3f}"
              f"{f'[{r.ic95_media_inf:.2f}; {r.ic95_media_sup:.2f}]':>18}{r.rpd_max:8.2f}"
              f"{r.taxa_otimo_pct:9.1f}{r.tempo_medio_s:10.3f}")
    # visão global
    glob_ = df.groupby('metodo', observed=True).agg(
        rpd_medio=('rpd_pct', 'mean'), taxa_otimo_pct=('atingiu_otimo', lambda x: 100 * x.mean()),
        tempo_medio_s=('tempo_s', 'mean')).reset_index()
    glob_.to_csv(os.path.join(PASTA, "descritiva_global.csv"), index=False, float_format="%.4f")
    p(f"\nGlobal ({len(df) // len(METODOS)} execuções por método):")
    for _, r in glob_.iterrows():
        p(f"  {ROTULO[r.metodo]:<18} RPD médio {r.rpd_medio:6.3f}% | ótimo em {r.taxa_otimo_pct:5.1f}% | t médio {r.tempo_medio_s:8.3f}s")
    return d


def pressupostos(df):
    p("\n" + "=" * 78)
    p("3. PRESSUPOSTOS DA ANOVA PARAMÉTRICA")
    p("=" * 78)
    linhas = []
    for c in sorted(df['cenario'].unique()):
        sub = df[df['cenario'] == c]
        for m in METODOS:
            x = sub[sub['metodo'] == m]['rpd_pct'].values
            if np.ptp(x) == 0:
                linhas.append({'cenario': c, 'metodo': m, 'teste': 'Shapiro-Wilk', 'estatistica': np.nan,
                               'p': np.nan, 'obs': f'constante (todas as {len(x)} execuções com RPD = {x[0]:.2f}%)'})
            else:
                w, pv = stats.shapiro(x)
                linhas.append({'cenario': c, 'metodo': m, 'teste': 'Shapiro-Wilk', 'estatistica': w, 'p': pv,
                               'obs': 'normalidade rejeitada' if pv < ALFA else 'não rejeitada'})
        grupos = [sub[sub['metodo'] == m]['rpd_pct'].values for m in METODOS]
        if all(np.ptp(g) == 0 for g in grupos) and len({g[0] for g in grupos}) == 1:
            linhas.append({'cenario': c, 'metodo': 'todos', 'teste': 'Brown-Forsythe', 'estatistica': np.nan,
                           'p': np.nan, 'obs': 'todas as execuções idênticas'})
        else:
            f, pv = stats.levene(*grupos, center='median')
            linhas.append({'cenario': c, 'metodo': 'todos', 'teste': 'Brown-Forsythe', 'estatistica': f, 'p': pv,
                           'obs': 'variâncias diferentes' if pv < ALFA else 'não rejeitada'})
    t = pd.DataFrame(linhas)
    t.to_csv(os.path.join(PASTA, "pressupostos.csv"), index=False, float_format="%.6f")
    sw = t[t.teste == 'Shapiro-Wilk']
    p(f"Shapiro-Wilk: {int((sw.p < ALFA).sum())} de {int(sw.p.notna().sum())} células testáveis rejeitam a normalidade; "
      f"{int(sw.p.isna().sum())} células são constantes (variância zero, normalidade impossível).")
    for _, r in t[t.teste == 'Brown-Forsythe'].iterrows():
        p(f"  Cenário {r.cenario}: Brown-Forsythe p = {fmt_p(r.p)} ({r.obs})")
    p("Conclusão: pressupostos da ANOVA violados -> testes não paramétricos (Kruskal-Wallis, Dunn, Friedman).")
    return t


def testes_por_cenario(df, resposta='rpd_pct', rotulo_resp='RPD', arquivo_kw='kruskal_wallis.csv',
                       arquivo_dunn='dunn_holm.csv'):
    p("\n" + "=" * 78)
    p(f"{'4' if resposta == 'rpd_pct' else '6'}. KRUSKAL-WALLIS + DUNN-HOLM POR CENÁRIO — resposta: {rotulo_resp}")
    p("=" * 78)
    kw_l, dunn_l = [], []
    for c in sorted(df['cenario'].unique()):
        sub = df[df['cenario'] == c]
        grupos = {m: sub[sub['metodo'] == m][resposta].values for m in METODOS}
        todos = np.concatenate(list(grupos.values()))
        if np.ptp(todos) == 0:
            kw_l.append({'cenario': c, 'H': np.nan, 'gl': len(METODOS) - 1, 'p': np.nan, 'epsilon2': np.nan,
                         'decisao': 'sem variação: todos os métodos idênticos (H0 trivialmente aceita)'})
            p(f"Cenário {c}: todas as {len(todos)} execuções têm o mesmo valor -> não há o que testar (métodos empatados).")
            continue
        H, pv = stats.kruskal(*grupos.values())
        N = len(todos)
        eps2 = H / (N - 1)
        dec = 'rejeita H0' if pv < ALFA else 'não rejeita H0'
        kw_l.append({'cenario': c, 'H': H, 'gl': len(METODOS) - 1, 'p': pv, 'epsilon2': eps2, 'decisao': dec})
        p(f"Cenário {c}: H({len(METODOS) - 1}) = {H:.2f}; p = {fmt_p(pv)}; ε² = {eps2:.3f} -> {dec}")
        if pv < ALFA:
            dn = dunn_holm(grupos)
            dn['cenario'] = c
            dn['A12'] = [a12(grupos[a], grupos[b]) for a, b in zip(dn.A, dn.B)]
            dn['magnitude_A12'] = dn['A12'].map(magnitude_a12)
            dn['mediana_A'] = [np.median(grupos[a]) for a in dn.A]
            dn['mediana_B'] = [np.median(grupos[b]) for b in dn.B]
            dn['media_A'] = [np.mean(grupos[a]) for a in dn.A]
            dn['media_B'] = [np.mean(grupos[b]) for b in dn.B]

            def _dec(r):
                if r.p_holm >= ALFA:
                    return 'sem diferença significativa'
                melhor = r.A if r.posto_medio_A < r.posto_medio_B else r.B
                return f'{melhor} melhor' if resposta == 'rpd_pct' else f'{melhor} mais rápido'
            dn['conclusao'] = dn.apply(_dec, axis=1)
            dunn_l.append(dn)
            sig = dn[dn.p_holm < ALFA]
            p(f"   Dunn-Holm: {len(sig)} de {len(dn)} pares diferem (p ajustado < {ALFA}).")
            for _, r in sig.iterrows():
                p(f"     {ROTULO[r.A]:<17} x {ROTULO[r.B]:<17} z = {r.z:6.2f}  p_Holm = {fmt_p(r.p_holm):>9}  "
                  f"A12 = {r.A12:.2f} ({r.magnitude_A12}) -> {r.conclusao.replace(r.conclusao.split()[0], ROTULO[r.conclusao.split()[0]])}")
    kw = pd.DataFrame(kw_l)
    kw.to_csv(os.path.join(PASTA, arquivo_kw), index=False, float_format="%.6g")
    dunn = pd.concat(dunn_l, ignore_index=True) if dunn_l else pd.DataFrame()
    if not dunn.empty:
        cols = ['cenario', 'A', 'B', 'media_A', 'media_B', 'mediana_A', 'mediana_B', 'posto_medio_A',
                'posto_medio_B', 'z', 'p_bruto', 'p_holm', 'A12', 'magnitude_A12', 'conclusao']
        dunn[cols].to_csv(os.path.join(PASTA, arquivo_dunn), index=False, float_format="%.6g")
    return kw, dunn


def taxa_de_acerto(df):
    p("\n" + "=" * 78)
    p("5. TAXA DE ACERTO DO ÓTIMO (permutação global + Fisher exato par a par, Holm)")
    p("=" * 78)
    glob_l, par_l = [], []
    for c in sorted(df['cenario'].unique()):
        sub = df[df['cenario'] == c]
        s = np.array([sub[sub.metodo == m]['atingiu_otimo'].sum() for m in METODOS])
        n = np.array([(sub.metodo == m).sum() for m in METODOS])
        chi, pv = qui2_permutacao(s, n)
        glob_l.append({'cenario': c, **{f'acertos_{m}': int(k) for m, k in zip(METODOS, s)},
                       'qui2': chi, 'p_permutacao': pv})
        if np.isnan(pv):
            p(f"Cenário {c}: acertos {dict(zip(METODOS, s.tolist()))} -> todos iguais, nada a testar.")
            continue
        p(f"Cenário {c}: acertos/30 = " + ", ".join(f"{ROTULO[m]} {k}" for m, k in zip(METODOS, s))
          + f" | χ² = {chi:.2f}, p (permutação) = {fmt_p(pv)}")
        linhas = []
        for (i, a), (j, b) in itertools.combinations(enumerate(METODOS), 2):
            _, pf = stats.fisher_exact([[s[i], n[i] - s[i]], [s[j], n[j] - s[j]]])
            linhas.append({'cenario': c, 'A': a, 'B': b, 'acertos_A': int(s[i]), 'acertos_B': int(s[j]), 'p_bruto': pf})
        t = pd.DataFrame(linhas)
        t['p_holm'] = holm(t.p_bruto.values)
        par_l.append(t)
        for _, r in t[t.p_holm < ALFA].iterrows():
            p(f"     {ROTULO[r.A]:<17} ({r.acertos_A}/30) x {ROTULO[r.B]:<17} ({r.acertos_B}/30): p_Holm = {fmt_p(r.p_holm)}")
    pd.DataFrame(glob_l).to_csv(os.path.join(PASTA, "taxa_otimo_global.csv"), index=False, float_format="%.6g")
    if par_l:
        pd.concat(par_l).to_csv(os.path.join(PASTA, "taxa_otimo_fisher_holm.csv"), index=False, float_format="%.6g")


def nemenyi_cd(k, N, alfa=ALFA):
    q = stats.studentized_range.ppf(1 - alfa, k, np.inf) / np.sqrt(2)
    return q, q * np.sqrt(k * (k + 1) / (6.0 * N))


def friedman_global(df, resposta='rpd_pct', nome='RPD médio'):
    p("\n" + "=" * 78)
    p(f"7. FRIEDMAN GLOBAL (blocos = {df.cenario.nunique()} cenários; resposta = {nome} por cenário)")
    p("=" * 78)
    tab = df.groupby(['cenario', 'metodo'], observed=True)[resposta].mean().unstack()[METODOS]
    postos = tab.rank(axis=1, method='average')
    pm = postos.mean()
    N, k = tab.shape
    chi, pv = stats.friedmanchisquare(*[tab[m].values for m in METODOS])
    ff = (N - 1) * chi / (N * (k - 1) - chi) if N * (k - 1) - chi > 0 else np.inf
    p_ff = stats.f.sf(ff, k - 1, (k - 1) * (N - 1)) if np.isfinite(ff) else 0.0
    q, cd = nemenyi_cd(k, N)
    p("Postos médios (1 = melhor): " + ", ".join(f"{ROTULO[m]} {pm[m]:.2f}" for m in METODOS))
    p(f"Friedman χ²({k - 1}) = {chi:.3f}; p = {fmt_p(pv)} | Iman-Davenport F({k - 1},{(k - 1) * (N - 1)}) = {ff:.3f}; "
      f"p = {fmt_p(p_ff)}")
    p(f"Nemenyi: q(0,05; k={k}) = {q:.3f}; diferença crítica CD = {cd:.3f} postos")
    pares = []
    for a, b in itertools.combinations(METODOS, 2):
        dif = abs(pm[a] - pm[b])
        pares.append({'A': a, 'B': b, 'posto_A': pm[a], 'posto_B': pm[b], 'diferenca': dif, 'CD': cd,
                      'significativo': dif > cd})
    pares = pd.DataFrame(pares)
    sig = pares[pares.significativo]
    p(f"Pares com |Δposto| > CD: {len(sig)}" + ("" if sig.empty else " -> " + "; ".join(
        f"{ROTULO[r.A]} x {ROTULO[r.B]} ({r.diferenca:.2f})" for _, r in sig.iterrows())))
    p(f"Observação: com apenas N = {N} blocos o teste global tem baixo poder; a evidência principal "
      "são os testes por cenário (30 replicações por método).")
    out = pd.DataFrame([{'resposta': nome, 'N_blocos': N, 'k': k, 'chi2': chi, 'p': pv, 'F_ID': ff,
                         'p_ID': p_ff, 'q_nemenyi': q, 'CD': cd,
                         **{f'posto_{m}': pm[m] for m in METODOS}}])
    return out, pares, pm, cd


def pareado_rcl(df):
    p("\n" + "=" * 78)
    p("8. COMPARAÇÃO PAREADA: SA_RCL x BT_RCL (mesma solução inicial por semente)")
    p("=" * 78)
    linhas = []
    for c in sorted(df['cenario'].unique()):
        a = df[(df.cenario == c) & (df.metodo == 'SA_RCL')].set_index('semente').sort_index()
        b = df[(df.cenario == c) & (df.metodo == 'BT_RCL')].set_index('semente').sort_index()
        assert np.allclose(a.custo_inicial.values, b.custo_inicial.values)
        d = a.rpd_pct.values - b.rpd_pct.values
        melhor_bt = int((d > 1e-9).sum())
        melhor_sa = int((d < -1e-9).sum())
        empates = int((np.abs(d) <= 1e-9).sum())
        if melhor_bt + melhor_sa == 0:
            w, pv, pv_aprox = np.nan, np.nan, np.nan
        else:
            w, pv = wilcoxon_exato(a.rpd_pct.values, b.rpd_pct.values)
            _, pv_aprox = stats.wilcoxon(a.rpd_pct.values, b.rpd_pct.values, zero_method='wilcox',
                                         alternative='two-sided', method='approx')
        linhas.append({'cenario': c, 'BT_melhor': melhor_bt, 'SA_melhor': melhor_sa, 'empates': empates,
                       'dif_media_rpd_SA_menos_BT': d.mean(), 'W_mais': w, 'p_exato': pv,
                       'p_aprox_normal': pv_aprox})
        p(f"Cenário {c}: BT melhor em {melhor_bt}, SA melhor em {melhor_sa}, empates {empates}; "
          f"ΔRPD médio (SA − BT) = {d.mean():.3f} p.p.; Wilcoxon p exato = {fmt_p(pv)} "
          f"(aprox. normal {fmt_p(pv_aprox)})")
    pd.DataFrame(linhas).to_csv(os.path.join(PASTA, "pareado_SA_RCL_x_BT_RCL.csv"), index=False, float_format="%.6g")


def comparacao_anteriores(df):
    p("\n" + "=" * 78)
    p("9. RESULTADOS JÁ OBTIDOS (1 execução por configuração) x DISTRIBUIÇÃO DAS 30 REPLICAÇÕES")
    p("=" * 78)
    mapa = {'rcl_a0.3_grasp_a0.3_it100': 'GRASP_a0.3', 'rcl_a0.7_grasp_a0.7_it100': 'GRASP_a0.7',
            'edd_simulated_annealing': 'SA_EDD', 'rcl_a0.3_simulated_annealing': 'SA_RCL',
            'edd_busca_tabu': 'BT_EDD', 'rcl_a0.3_busca_tabu': 'BT_RCL', 'edd_bnb_exato': 'BnB'}
    linhas = []
    for arq in sorted(glob.glob(os.path.join(BASE, "resultados", "cenario_*", "log_cenario*.txt"))):
        nome = os.path.basename(arq)
        m = re.match(r"log_cenario(\d+)_(.+)\.txt", nome)
        if not m or m.group(2) not in mapa:
            continue
        c, met = int(m.group(1)), mapa[m.group(2)]
        txt = open(arq, encoding='utf-8').read()
        custo = float(re.search(r"Custo Final: R\$ ([\d\.]+)", txt).group(1))
        tempo = float(re.search(r"Tempo Execução: ([\d\.]+)", txt).group(1))
        lin = {'cenario': c, 'metodo': met, 'custo_execucao_unica': custo, 'tempo_execucao_unica_s': tempo}
        if met in METODOS:
            x = df[(df.cenario == c) & (df.metodo == met)]
            lin.update({
                'custo_medio_30': x.custo_final.mean(), 'custo_min_30': x.custo_final.min(),
                'custo_max_30': x.custo_final.max(), 'taxa_otimo_30_pct': 100 * x.atingiu_otimo.mean(),
                'pct_replicacoes_melhores': 100 * (x.custo_final < custo - 1e-6).mean(),
                'pct_replicacoes_iguais': 100 * (np.abs(x.custo_final - custo) <= 1e-6).mean(),
                'pct_replicacoes_piores': 100 * (x.custo_final > custo + 1e-6).mean(),
                'tempo_medio_30_s': x.tempo_s.mean(),
                'origem': 'nova (Busca Tabu)' if met.startswith('BT') else 'anterior',
            })
        else:
            lin['origem'] = 'anterior (exato)'
        linhas.append(lin)
    t = pd.DataFrame(linhas).sort_values(['cenario', 'metodo'])
    t.to_csv(os.path.join(PASTA, "comparacao_resultados_anteriores.csv"), index=False, float_format="%.4f")
    for _, r in t.iterrows():
        if r.metodo == 'BnB':
            continue
        p(f"C{r.cenario} {ROTULO[r.metodo]:<17} execução única R$ {r.custo_execucao_unica:>10,.2f} | "
          f"30 rep.: média R$ {r.custo_medio_30:>10,.2f}, ótimo em {r.taxa_otimo_30_pct:5.1f}% | "
          f"rep. melhores/iguais/piores: {r.pct_replicacoes_melhores:4.0f}/{r.pct_replicacoes_iguais:4.0f}/"
          f"{r.pct_replicacoes_piores:4.0f}%")
    return t


# -----------------------------------------------------------------------------
# GRÁFICOS
# -----------------------------------------------------------------------------
def _estilo(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#bbbbbb')
    ax.tick_params(colors=TXT2, labelsize=8)
    ax.yaxis.grid(True, color=GRADE, lw=0.8)
    ax.set_axisbelow(True)


def graficos(df, desc, pm, cd):
    pm_cen = sorted(df.cenario.unique())
    os.makedirs(PASTA_FIG, exist_ok=True)
    plt.rcParams.update({'font.size': 9, 'text.color': TXT, 'axes.labelcolor': TXT2})
    cen = sorted(df.cenario.unique())
    rng = np.random.default_rng(0)

    # (1) boxplots do RPD por cenário (só cenários em que algum método variou)
    cen_var = [c for c in cen if df[df.cenario == c].rpd_pct.max() > 1e-9]
    cen_const = [c for c in cen if c not in cen_var]
    fig, axes = plt.subplots(1, max(1, len(cen_var)), figsize=(4.2 * max(1, len(cen_var)) + 1, 4.6), squeeze=False)
    axes = axes[0]
    for ax, c in zip(axes, cen_var):
        sub = df[df.cenario == c]
        dados = [sub[sub.metodo == m].rpd_pct.values for m in METODOS]
        bp = ax.boxplot(dados, widths=0.55, patch_artist=True, showfliers=False,
                        medianprops=dict(color=TXT, lw=1.6))
        for patch, m in zip(bp['boxes'], METODOS):
            patch.set_facecolor(COR[m] + '55')
            patch.set_edgecolor(COR[m])
            patch.set_linewidth(1.4)
        for w in bp['whiskers'] + bp['caps']:
            w.set_color('#999999')
        for i, (x, m) in enumerate(zip(dados, METODOS), start=1):
            jit = rng.uniform(-0.18, 0.18, len(x))
            ax.scatter(np.full(len(x), i) + jit, x, s=9, color=COR[m], edgecolor='white', lw=0.4, zorder=3)
        ax.set_xticks(range(1, len(METODOS) + 1))
        ax.set_xticklabels([CURTO[m] for m in METODOS], rotation=0, fontsize=7.5)
        ax.set_title(f"Cenário {c} ({sub.n_ops.iloc[0]} OPs)", fontsize=10, color=TXT)
        _estilo(ax)
        ymax = max(0.5, max(x.max() for x in dados))
        ax.set_ylim(-0.04 * ymax * 1.15, ymax * 1.15)
        for i, (x, m) in enumerate(zip(dados, METODOS), start=1):
            ax.text(i, ymax * 1.1, f"{int(round(100 * (x <= 1e-9).mean()))}%", ha='center', fontsize=7, color=TXT2)
    axes[0].set_ylabel("RPD em relação ao ótimo (%)")
    if len(cen_const) == 1:
        nota = f"  |  Cenário {cen_const[0]} omitido: todos os métodos no ótimo em 100% das execuções"
    elif cen_const:
        nota = (f"  |  Cenários {', '.join(map(str, cen_const))} omitidos: todos os métodos no ótimo "
                f"em 100% das execuções")
    else:
        nota = ""
    fig.suptitle("RPD nas 30 replicações" + SUFIXO + " (topo: % de execuções no ótimo; BT = Busca Tabu)" + nota,
                 fontsize=10.5, color=TXT)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_FIG, "boxplot_rpd_por_cenario.png"), dpi=200)
    plt.close(fig)

    # (2) mapa de calor da taxa de acerto (sequencial azul, valor escrito em cada célula)
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('azul', ['#f5f9fe', '#84b9f3', '#257de0', '#0e3d7e'])
    tx = desc.pivot(index='metodo', columns='cenario', values='taxa_otimo_pct').loc[METODOS]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.imshow(tx.values, cmap=cmap, vmin=0, vmax=100, aspect='auto')
    for i in range(tx.shape[0]):
        for j in range(tx.shape[1]):
            v = tx.values[i, j]
            ax.text(j, i, f"{v:.0f}%", ha='center', va='center', fontsize=9,
                    color='white' if v > 60 else TXT)
    ax.set_xticks(range(tx.shape[1]))
    ax.set_xticklabels([f"Cenário {c}" for c in tx.columns], fontsize=8)
    ax.set_yticks(range(tx.shape[0]))
    ax.set_yticklabels([ROTULO[m] for m in METODOS], fontsize=8)
    ax.set_title("Execuções que atingiram o ótimo certificado (30 por célula)" + SUFIXO, fontsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, tx.shape[1], 1), minor=True)
    ax.set_yticks(np.arange(-.5, tx.shape[0], 1), minor=True)
    ax.grid(which='minor', color='white', lw=2)
    ax.tick_params(which='both', length=0)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_FIG, "taxa_otimo.png"), dpi=200)
    plt.close(fig)

    # (3) tempo de execução (escala log) por cenário
    fig, axes = plt.subplots(1, len(cen), figsize=(16, 4.2))
    for ax, c in zip(axes, cen):
        sub = df[df.cenario == c]
        dados = [sub[sub.metodo == m].tempo_s.values for m in METODOS]
        bp = ax.boxplot(dados, widths=0.55, patch_artist=True, showfliers=True,
                        medianprops=dict(color=TXT, lw=1.6), flierprops=dict(markersize=3))
        for patch, m in zip(bp['boxes'], METODOS):
            patch.set_facecolor(COR[m] + '55')
            patch.set_edgecolor(COR[m])
        ax.set_yscale('log')
        ax.set_xticks(range(1, len(METODOS) + 1))
        ax.set_xticklabels([CURTO[m] for m in METODOS], fontsize=7.5)
        ax.set_title(f"Cenário {c}", fontsize=10)
        _estilo(ax)
    axes[0].set_ylabel("Tempo por execução (s, escala log)")
    fig.suptitle("Tempo de execução nas 30 replicações" + SUFIXO + " (BT = Busca Tabu; 2 processos em paralelo)", fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_FIG, "tempo_por_cenario.png"), dpi=200)
    plt.close(fig)

    # (4) eficiência: tempo médio x RPD médio (um painel por cenário; rótulos diretos,
    #     com métodos de resultado quase igual agrupados num único rótulo)
    from matplotlib.ticker import LogLocator, NullFormatter
    fig, axes = plt.subplots(1, len(cen), figsize=(17, 4.2))
    for ax, c in zip(axes, cen):
        sub = desc[desc.cenario == c].copy()
        for _, r in sub.iterrows():
            ax.scatter(r.tempo_medio_s, r.rpd_media, s=60, color=COR[r.metodo], edgecolor='white', lw=1.5, zorder=3)
        ymax = max(0.5, sub.rpd_media.max())
        # agrupa pontos próximos (mesmo RPD a 2% da escala e tempo a menos de 1,6x)
        restantes = list(sub.itertuples())
        grupos = []
        while restantes:
            r0 = restantes.pop(0)
            g = [r0]
            for r in restantes[:]:
                if (abs(r.rpd_media - r0.rpd_media) <= 0.1 * ymax
                        and max(r.tempo_medio_s, r0.tempo_medio_s) / min(r.tempo_medio_s, r0.tempo_medio_s) < 2.6):
                    g.append(r)
                    restantes.remove(r)
            grupos.append(g)
        pos = []
        for g in grupos:
            x = np.exp(np.mean([np.log(r.tempo_medio_s) for r in g]))
            y = np.mean([r.rpd_media for r in g])
            pos.append((x, y, "\n".join(ROTULO[r.metodo] for r in g)))
        pos.sort()
        abaixo_ant = True
        for i, (x, y, texto) in enumerate(pos):
            # se o grupo anterior está na mesma altura e perto no eixo x, alterna acima/abaixo
            vizinho = i > 0 and abs(pos[i - 1][1] - y) <= 0.15 * ymax and x / pos[i - 1][0] < 6
            abaixo = (not abaixo_ant) if vizinho else False
            ax.annotate(texto, (x, y), xytext=(0, -9 if abaixo else 9), textcoords='offset points',
                        fontsize=7, color=TXT2, ha='center', va='top' if abaixo else 'bottom')
            abaixo_ant = abaixo
        ax.set_xscale('log')
        ax.xaxis.set_major_locator(LogLocator(base=10))
        ax.xaxis.set_minor_formatter(NullFormatter())
        xs = sub.tempo_medio_s
        ax.set_xlim(xs.min() / 2.5, xs.max() * 2.5)
        ax.set_ylim(-0.3 * ymax, ymax * 1.35)
        ax.set_yticks([t for t in ax.get_yticks() if -1e-9 <= t <= ymax * 1.35])
        ax.set_title(f"Cenário {c}", fontsize=10)
        ax.set_xlabel("Tempo médio (s, log)")
        _estilo(ax)
        ax.xaxis.grid(True, color=GRADE, lw=0.8)
    axes[0].set_ylabel("RPD médio (%)")
    fig.suptitle("Qualidade x esforço: canto inferior esquerdo = melhor" + SUFIXO, fontsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_FIG, "eficiencia_tempo_x_rpd.png"), dpi=200)
    plt.close(fig)

    # (5) diagrama de diferença crítica (Nemenyi)
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    k = len(METODOS)
    ax.set_xlim(0.8, k + 0.2)
    ax.set_ylim(0, 1.12)
    ax.axis('off')
    ax.hlines(0.75, 1, k, color=TXT2, lw=1)
    for r in range(1, k + 1):
        ax.vlines(r, 0.72, 0.78, color=TXT2, lw=1)
        ax.text(r, 0.83, str(r), ha='center', fontsize=8, color=TXT2)
    ax.hlines(0.95, 1, 1 + cd, color=TXT, lw=2)
    ax.text(1 + cd / 2, 0.97, f"CD = {cd:.2f}", ha='center', va='bottom', fontsize=8)
    ordem = pm.sort_values()
    for i, (m, r) in enumerate(ordem.items()):
        y = 0.6 - 0.09 * i
        ax.scatter([r], [0.75], s=40, color=COR[m], zorder=3, edgecolor='white', lw=1.2)
        ax.plot([r, r], [0.75, y], color=COR[m], lw=1)
        lado = 1 if i < k / 2 else -1
        xt = 0.85 if lado == 1 else k + 0.15
        ax.plot([r, xt + (0.1 if lado == 1 else -0.1)], [y, y], color=COR[m], lw=1)
        ax.text(xt, y, f"{ROTULO[m]} ({r:.2f})", ha='left' if lado == -1 else 'right', va='center', fontsize=8)
    ax.set_title(f"Postos médios do RPD nos {len(pm_cen)} cenários (Friedman/Nemenyi; 1 = melhor)" + SUFIXO, fontsize=10, pad=12)
    fig.tight_layout()
    fig.savefig(os.path.join(PASTA_FIG, "diferenca_critica_nemenyi.png"), dpi=200)
    plt.close(fig)


def main():
    df = carregar()
    ok = conferencias(df)
    if not ok:
        p("ATENÇÃO: conferências falharam — verifique replicacoes.csv antes de interpretar.")
    desc = descritiva(df)
    pressupostos(df)
    testes_por_cenario(df)
    taxa_de_acerto(df)
    testes_por_cenario(df, 'tempo_s', 'tempo (s)', 'kruskal_wallis_tempo.csv', 'dunn_holm_tempo.csv')
    fr_rpd, pares_rpd, pm, cd = friedman_global(df)
    fr_t, pares_t, _pm_t, _ = friedman_global(df, 'tempo_s', 'tempo médio (s)')
    pd.concat([fr_rpd, fr_t]).to_csv(os.path.join(PASTA, "friedman_global.csv"), index=False, float_format="%.6g")
    pares_rpd.to_csv(os.path.join(PASTA, "nemenyi_rpd.csv"), index=False, float_format="%.4f")
    pareado_rcl(df)
    if not os.environ.get("ANALISE_SEM_ANTERIORES"):
        comparacao_anteriores(df)
    graficos(df, desc, pm, cd)
    with open(os.path.join(PASTA, "resumo_testes.txt"), 'w', encoding='utf-8') as f:
        f.write("\n".join(saida_txt) + "\n")
    print(f"\nArquivos gravados em {os.path.abspath(PASTA)}")


if __name__ == "__main__":
    main()
