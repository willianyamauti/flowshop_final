"""Recalculo independente dos testes a partir de replicacoes.csv (scipy + implementacoes proprias)."""
import itertools, math, numpy as np, pandas as pd
from scipy import stats
R = '/home/claude/projeto/resultados_estatisticos/'
M = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL']
def analisa(pasta, cens):
    df = pd.read_csv(pasta + 'replicacoes.csv'); dun = pd.read_csv(pasta + 'dunn_holm.csv'); kw = pd.read_csv(pasta + 'kruskal_wallis.csv')
    fis = pd.read_csv(pasta + 'taxa_otimo_fisher_holm.csv'); par = pd.read_csv(pasta + 'pareado_SA_RCL_x_BT_RCL.csv')
    err = {'dunn_z': 0, 'dunn_holm': 0, 'a12': 0, 'kw': 0, 'fisher': 0, 'fisher_holm': 0, 'wilcoxon': 0}
    for c in cens:
        sub = df[df.cenario == c]; g = {m: sub[sub.metodo == m].rpd_pct.values for m in M}
        allv = np.concatenate([g[m] for m in M])
        if np.ptp(allv) == 0: continue
        H, p = stats.kruskal(*g.values()); k = kw[kw.cenario == c].iloc[0]
        err['kw'] += not (abs(H - k.H) < 1e-3 and abs(p - k.p)/p < 1e-3)
        # Dunn proprio: ranks medios, variancia com correcao de empates (Dunn 1964 / Zar)
        N = len(allv); rk = stats.rankdata(allv); _, t = np.unique(allv, return_counts=True)
        var = (N*(N+1)/12 - (t**3 - t).sum()/(12*(N-1)))
        rm = {}; i = 0
        for m in M: rm[m] = rk[i:i+30].mean(); i += 30
        zs, ps = [], []
        for a, b in itertools.combinations(M, 2):
            z = (rm[a]-rm[b]) / math.sqrt(var*(1/30+1/30)); zs.append(z); ps.append(2*stats.norm.sf(abs(z)))
        # Holm proprio (forma alternativa: p_(i)*(m-i+1), acumulado)
        o = np.argsort(ps); adj = np.empty(15); run = 0
        for r, ix in enumerate(o): run = max(run, (15-r)*ps[ix]); adj[ix] = min(1, run)
        d = dun[dun.cenario == c].reset_index(drop=True)
        if len(d):
            err['dunn_z'] += int((np.abs(np.array(zs) - d.z.values) > 1e-3).sum())
            err['dunn_holm'] += int((np.abs(adj - d.p_holm.values) > 1e-6 + 1e-3*adj).sum())
            # A12 via Mann-Whitney: U(x,y) = #(x>y)+0.5#(x=y) => A12_min(x,y) = 1 - U/(mn)
            for (a, b), a12 in zip(itertools.combinations(M, 2), d.A12.values):
                U = stats.mannwhitneyu(g[a], g[b], alternative='two-sided').statistic
                err['a12'] += abs((1 - U/900) - a12) > 1e-6
        # Fisher proprio (hipergeometrica bilateral) + Holm
        s = {m: int(sub[sub.metodo == m].atingiu_otimo.sum()) for m in M}
        f = fis[fis.cenario == c].reset_index(drop=True)
        if len(f):
            pb = []
            for a, b in itertools.combinations(M, 2):
                K = s[a] + s[b]; hg = stats.hypergeom(60, K, 30); obs = hg.pmf(s[a])
                pb.append(min(1, sum(hg.pmf(x) for x in range(max(0, K-30), min(30, K)+1) if hg.pmf(x) <= obs*(1+1e-7))))
            err['fisher'] += int((np.abs(np.array(pb) - f.p_bruto.values) > 1e-6).sum())
            o = np.argsort(pb); adj = np.empty(15); run = 0
            for r, ix in enumerate(o): run = max(run, (15-r)*pb[ix]); adj[ix] = min(1, run)
            err['fisher_holm'] += int((np.abs(adj - f.p_holm.values) > 1e-6).sum())
        # Wilcoxon: scipy (aprox. normal c/ empates) e sinal-exato (todas as diferencas com mesmo sinal)
        a = sub[sub.metodo == 'SA_RCL'].sort_values('semente').rpd_pct.values; b = sub[sub.metodo == 'BT_RCL'].sort_values('semente').rpd_pct.values
        dd = a - b; nz = (np.abs(dd) > 1e-9).sum()
        if nz:
            w = stats.wilcoxon(a, b); pr = par[par.cenario == c].iloc[0]
            err['wilcoxon'] += abs(w.pvalue - pr.p) > 1e-6
            if (dd >= -1e-9).all():
                print(f'  {pasta[-16:]} C{c} Wilcoxon: scipy p={w.pvalue:.3g} | p exato (todas as {nz} dif. favoraveis a BT) = 2/2^{nz} = {2/2**nz:.3g}')
    print(pasta, 'erros (0 = confere):', err)
analisa(R, [1, 2, 3, 4, 5]); analisa(R + 'orcamento_igual/', [3, 4, 5])
# qui-quadrado: assintotico x permutacao propria (outra semente)
df = pd.read_csv(R + 'replicacoes.csv'); tg = pd.read_csv(R + 'taxa_otimo_global.csv')
rng = np.random.default_rng(777)
for c in [2, 3, 4, 5]:
    s = np.array([df[(df.cenario == c) & (df.metodo == m)].atingiu_otimo.sum() for m in M]); tab = np.vstack([s, 30 - s])
    chi, pa, _, _ = stats.chi2_contingency(tab, correction=False)
    v = np.r_[np.ones(s.sum()), np.zeros(180 - s.sum())]; cnt = 0
    for _ in range(5000):
        rng.shuffle(v); ss = v.reshape(6, 30).sum(1); cnt += stats.chi2_contingency(np.vstack([ss, 30-ss]), correction=False)[0] >= chi - 1e-9
    print(f'C{c}: qui2 meu={chi:.3f} csv={tg[tg.cenario==c].qui2.iloc[0]:.3f} | p assint={pa:.2e} | p perm(5000, semente propria)={(cnt+1)/5001:.2e}')
# Friedman + Iman-Davenport + Nemenyi proprios
for resp in ['rpd_pct', 'tempo_s']:
    tab = df.groupby(['cenario', 'metodo'])[resp].mean().unstack()[M].values; N, k = tab.shape
    rk = np.vstack([stats.rankdata(r) for r in tab]); Rj = rk.mean(0)
    chi_nc = 12*N/(k*(k+1)) * ((Rj - (k+1)/2)**2).sum()
    tie = sum(((np.unique(r, return_counts=True)[1]**3) - np.unique(r, return_counts=True)[1]).sum() for r in tab)
    chi = chi_nc / (1 - tie/(N*(k**3-k)))
    ff = (N-1)*chi/(N*(k-1)-chi); q = stats.studentized_range.ppf(0.95, k, np.inf)/math.sqrt(2)
    print(f'Friedman {resp}: postos={np.round(Rj,2)} chi2={chi:.3f} p={stats.chi2.sf(chi,k-1):.4g} F_ID={ff:.3f} p={stats.f.sf(ff,k-1,(k-1)*(N-1)):.3g} q={q:.3f} CD={q*math.sqrt(k*(k+1)/(6*N)):.3f}')
