import itertools, math, numpy as np, pandas as pd
from scipy import stats
R = '/home/claude/projeto/resultados_estatisticos/'
M8 = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL', 'AG_EDD', 'AG_RCL']
def holm(p):
    p = np.asarray(p); o = np.argsort(p); a = np.empty(len(p)); run = 0
    for r, i in enumerate(o): run = max(run, (len(p)-r)*p[i]); a[i] = min(1, run)
    return a
def dunn(g, M):
    allv = np.concatenate([g[m] for m in M]); N = len(allv); rk = stats.rankdata(allv); _, t = np.unique(allv, return_counts=True)
    var = N*(N+1)/12 - (t**3-t).sum()/(12*(N-1)); rm = {}; i = 0
    for m in M: rm[m] = rk[i:i+len(g[m])].mean(); i += len(g[m])
    rows = []
    for a, b in itertools.combinations(M, 2):
        z = (rm[a]-rm[b])/math.sqrt(var*(1/len(g[a])+1/len(g[b]))); rows.append((a, b, z, 2*stats.norm.sf(abs(z))))
    d = pd.DataFrame(rows, columns=['A', 'B', 'z', 'p']); d['ph'] = holm(d.p); return d
def wil_exato_flip(x, y):
    """p exato por enumeracao de todas as trocas de sinal (Monte Carlo se m>20) - independente"""
    d = np.asarray(x) - np.asarray(y); d = d[np.abs(d) > 1e-12]; m = len(d)
    if m == 0: return np.nan
    r = stats.rankdata(np.abs(d)); wobs = r[d > 0].sum(); mu = r.sum()/2
    if m <= 20:
        tot = 0; ext = 0
        for s in itertools.product([0, 1], repeat=m):
            w = r[np.array(s, bool)].sum(); tot += 1; ext += abs(w-mu) >= abs(wobs-mu)-1e-9
        return ext/tot
    rng = np.random.default_rng(1); S = rng.integers(0, 2, (400000, m)).astype(bool)
    w = (S*r).sum(1); return ((np.abs(w-mu) >= abs(wobs-mu)-1e-9).sum()+1)/(400001)
for nome, pasta, cens in [('principal', R+'com_ag/', [1,2,3,4,5]), ('orcamento', R+'orcamento_igual/com_ag/', [3,4,5])]:
    df = pd.read_csv(pasta+'replicacoes.csv'); D = pd.read_csv(pasta+'dunn_holm.csv'); K = pd.read_csv(pasta+'kruskal_wallis.csv')
    F = pd.read_csv(pasta+'taxa_otimo_fisher_holm.csv'); W = pd.read_csv(pasta+'pareado_AG_RCL.csv')
    e = dict(kw=0, dunn=0, fisher=0, wil=0, wil_mc_vs_csv=[])
    for c in cens:
        sub = df[df.cenario == c]; g = {m: sub[sub.metodo == m].rpd_pct.values for m in M8}
        if np.ptp(np.concatenate(list(g.values()))) == 0: continue
        H, p = stats.kruskal(*g.values()); k = K[K.cenario == c].iloc[0]; e['kw'] += not (abs(H-k.H) < 1e-3)
        d = dunn(g, M8); dd = D[D.cenario == c].reset_index(drop=True)
        if len(dd): e['dunn'] += int((np.abs(d.ph.values - dd.p_holm.values) > 1e-6 + 1e-3*d.ph.values).sum())
        s = {m: int(sub[sub.metodo == m].atingiu_otimo.sum()) for m in M8}; pb = [stats.fisher_exact([[s[a], 30-s[a]], [s[b], 30-s[b]]])[1] for a, b in itertools.combinations(M8, 2)]
        ff = F[F.cenario == c].reset_index(drop=True)
        if len(ff): e['fisher'] += int((np.abs(holm(pb) - ff.p_holm.values) > 1e-6).sum())
        for outro in ['BT_RCL', 'SA_RCL']:
            a = sub[sub.metodo == 'AG_RCL'].sort_values('semente').rpd_pct.values; b = sub[sub.metodo == outro].sort_values('semente').rpd_pct.values
            pw = wil_exato_flip(a, b); row = W[(W.cenario == c) & (W.comparacao == f'AG_RCL x {outro}')].iloc[0]
            if not (np.isnan(pw) and np.isnan(row.p_exato)): e['wil_mc_vs_csv'].append((c, outro, round(pw, 6), round(row.p_exato, 6)))
    print(nome, {k: v for k, v in e.items() if k != 'wil_mc_vs_csv'}); print('  Wilcoxon (meu p exato/MC, p do CSV):', e['wil_mc_vs_csv'])
# Item 5: decisoes do tempo igual com 6 x 8 metodos
D6 = pd.read_csv(R+'orcamento_igual/dunn_holm.csv'); D8 = pd.read_csv(R+'orcamento_igual/com_ag/dunn_holm.csv')
m = D6.merge(D8, on=['cenario', 'A', 'B'], suffixes=('_6', '_8'))
perdidas = m[(m.p_holm_6 < .05) & (m.p_holm_8 >= .05)]; ganhas = m[(m.p_holm_6 >= .05) & (m.p_holm_8 < .05)]
print(f'\nDunn-Holm tempo igual: significativos com 6 metodos={int((m.p_holm_6<.05).sum())}, mesmos pares com 8={int((m.p_holm_8<.05).sum())}; perdidas={len(perdidas)}, ganhas={len(ganhas)}')
print(perdidas[['cenario', 'A', 'B', 'p_holm_6', 'p_holm_8', 'p_bruto_6', 'p_bruto_8']].round(4).to_string())
# decompor: quanto e efeito da multiplicidade (Holm 28) x mudanca de postos
df = pd.read_csv(R+'orcamento_igual/com_ag/replicacoes.csv')
for _, r in perdidas.iterrows():
    sub = df[df.cenario == r.cenario]; M6 = [x for x in M8 if not x.startswith('AG')]
    g = {mm: sub[sub.metodo == mm].rpd_pct.values for mm in M8}
    d6 = dunn(g, M6); p6 = d6[(d6.A == r.A) & (d6.B == r.B)].p.iloc[0]
    # p bruto com postos de 6 metodos, corrigido Holm como se fossem 28 pares (usa p brutos do 8 p/ demais)
    d8 = dunn(g, M8); pb8 = d8.p.values.copy(); idx = d8[(d8.A == r.A) & (d8.B == r.B)].index[0]
    pb_mix = pb8.copy(); pb_mix[idx] = p6
    print(f'  C{r.cenario} {r.A} x {r.B}: p_bruto 6m={p6:.4g} 8m={pb8[idx]:.4g} | Holm(15)={r.p_holm_6:.4f} Holm(28,postos 8)={r.p_holm_8:.4f} | so postos de 6 c/ Holm 28 ~ {holm(pb_mix)[idx]:.4f}')
# Fisher (nao depende de postos) tambem?
F6 = pd.read_csv(R+'orcamento_igual/taxa_otimo_fisher_holm.csv'); F8 = pd.read_csv(R+'orcamento_igual/com_ag/taxa_otimo_fisher_holm.csv')
mf = F6.merge(F8, on=['cenario', 'A', 'B'], suffixes=('_6', '_8'))
print(f'Fisher-Holm tempo igual: sig 6m={int((mf.p_holm_6<.05).sum())}, 8m={int((mf.p_holm_8<.05).sum())}, perdidas={int(((mf.p_holm_6<.05)&(mf.p_holm_8>=.05)).sum())}')
print(mf[(mf.p_holm_6<.05)&(mf.p_holm_8>=.05)][['cenario','A','B','p_holm_6','p_holm_8']].round(4).to_string())
# principal: decisoes perdidas?
P6 = pd.read_csv(R+'dunn_holm.csv'); P8 = pd.read_csv(R+'com_ag/dunn_holm.csv'); mp = P6.merge(P8, on=['cenario','A','B'], suffixes=('_6','_8'))
print(f'Principal Dunn: sig 6m={int((mp.p_holm_6<.05).sum())}, mesmos pares 8m={int((mp.p_holm_8<.05).sum())}')
