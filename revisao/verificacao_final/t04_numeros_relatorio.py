import numpy as np, pandas as pd, glob, re, os
R = '/home/claude/projeto/resultados_estatisticos/'
M = ['GRASP_a0.3', 'GRASP_a0.7', 'SA_EDD', 'SA_RCL', 'BT_EDD', 'BT_RCL']
df = pd.read_csv(R+'replicacoes.csv')
g = df.groupby(['metodo', 'cenario'])
print('== Tabela §5 (RPD medio · % otimo · tempo MEDIANO)')
for m in M:
    print(f'{m:11s}', ' | '.join(f"{g.get_group((m,c)).rpd_pct.mean():.2f}% {100*g.get_group((m,c)).atingiu_otimo.mean():.0f}% {g.get_group((m,c)).tempo_s.median():.3f}" for c in range(1,6)))
print('\n== Global')
for m in M:
    x = df[df.metodo == m]
    print(f'{m:11s} RPD={x.rpd_pct.mean():.3f} otimo={x.atingiu_otimo.sum()}/150 t_med={x.tempo_s.mean():.3f} aval_mediana={x.avaliacoes.median():.0f}')
bt = df[df.metodo.str.startswith('BT')]
print('\nBT iter_melhor mediana por cenario:', bt.groupby('cenario').iter_melhor_bt.median().to_dict(), '| iteracoes totais min/max:', bt.iteracoes_bt.min(), bt.iteracoes_bt.max(),
      '| mediana por cenario:', bt.groupby('cenario').iteracoes_bt.median().to_dict())
print('BT tempo mediano min/max por celula:', round(bt.groupby(['metodo','cenario']).tempo_s.median().min(),3), round(bt.groupby(['metodo','cenario']).tempo_s.median().max(),3))
med = df.groupby(['metodo','cenario']).tempo_s.median()
for c in [3,4,5]:
    print(f'C{c}: GRASP0.3/BT_EDD={med[("GRASP_a0.3",c)]/med[("BT_EDD",c)]:.1f}x  GRASP0.3/BT_RCL={med[("GRASP_a0.3",c)]/med[("BT_RCL",c)]:.1f}x')
av = df.groupby(['metodo','cenario']).avaliacoes.median()
r = {(m,c): av[(m,c)]/6750 for m in ['GRASP_a0.3','GRASP_a0.7'] for c in range(1,6)}
print('GRASP aval mediana/6750 por (metodo,cenario):', {k: round(v,1) for k,v in r.items()}, 'min', round(min(r.values()),2), 'max', round(max(r.values()),1))
print('GRASP aval medianas (min,max):', av.loc[['GRASP_a0.3','GRASP_a0.7']].min(), av.loc[['GRASP_a0.3','GRASP_a0.7']].max())
print('Aval minima/maxima individual GRASP:', df[df.metodo.str.startswith('GRASP')].avaliacoes.min(), df[df.metodo.str.startswith('GRASP')].avaliacoes.max())
print('\n== Tempo: A12 BT x GRASP e SA x BT no C1')
dt = pd.read_csv(R+'dunn_holm_tempo.csv')
print(dt[(dt.A.str.startswith('GRASP')) & (dt.B.str.startswith('BT'))][['cenario','A','B','p_holm','A12']].to_string())
print(dt[(dt.cenario==1) & (dt.A.str.startswith('SA')) & (dt.B.str.startswith('BT'))][['cenario','A','B','p_holm','A12','conclusao']].to_string())
print(pd.read_csv(R+'kruskal_wallis_tempo.csv').to_string())
d = pd.read_csv(R+'dunn_holm.csv')
print('\n== Dunn RPD: p_holm max por grupo de pares')
for c in [2,3,4,5]:
    x = d[d.cenario==c]
    sa_edd = x[((x.A=='SA_EDD')&x.B.str.startswith('BT'))|(x.A.str.startswith('GRASP')&(x.B=='SA_EDD'))]
    sa_rcl = x[((x.A=='SA_RCL')&x.B.str.startswith('BT'))|(x.A.str.startswith('GRASP')&(x.B=='SA_RCL'))]
    a12 = lambda y: sorted(set(np.round(np.where(y.A.str.startswith('SA'), 1-y.A12, y.A12),2)))
    others = x[~x.index.isin(sa_edd.index.union(sa_rcl.index))]
    print(f'C{c}: SA_EDD p_holm max={sa_edd.p_holm.max():.2g} A12={a12(sa_edd)} | SA_RCL p_holm max={sa_rcl.p_holm.max():.2g} A12={a12(sa_rcl)} | outros p_holm min={others.p_holm.min():.3g}  n_sig={int((x.p_holm<0.05).sum())}')
print('\n== Orcamento igual')
o = pd.read_csv(R+'orcamento_igual/replicacoes.csv'); go = o.groupby(['metodo','cenario'])
for m in M:
    print(f'{m:11s}', ' | '.join(f"C{c}: {go.get_group((m,c)).rpd_pct.mean():.2f}% {100*go.get_group((m,c)).atingiu_otimo.mean():.0f}% t_med={go.get_group((m,c)).tempo_s.median():.2f}" for c in [3,4,5]),
          f"| global {o[o.metodo==m].atingiu_otimo.sum()}/90")
print(pd.read_csv(R+'orcamento_igual/kruskal_wallis.csv').to_string())
do = pd.read_csv(R+'orcamento_igual/dunn_holm.csv'); 
print(do[do.p_holm<0.05][['cenario','A','B','p_holm','A12','conclusao']].to_string())
fo = pd.read_csv(R+'orcamento_igual/taxa_otimo_fisher_holm.csv')
print('Fisher-Holm significativos (orc. igual):'); print(fo[fo.p_holm<0.05].to_string())
print(pd.read_csv(R+'orcamento_igual/pareado_SA_RCL_x_BT_RCL.csv').to_string())
print('\n== §8 comparacao anteriores'); print(pd.read_csv(R+'comparacao_resultados_anteriores.csv')[['cenario','metodo','custo_execucao_unica','custo_medio_30','taxa_otimo_30_pct','pct_replicacoes_melhores','pct_replicacoes_iguais','pct_replicacoes_piores']].round(1).to_string())
print('\n== piloto v2')
p = pd.read_csv(R+'piloto/piloto_v2_atributo_final.csv')
print(p.groupby('config').agg(n=('rpd','size'), rpd=('rpd','mean'), ot=('rpd', lambda x: 100*(x<1e-9).mean()), t=('tempo','mean'), cens=('cenario', lambda x: sorted(set(x)))).round(3).to_string())
p1 = pd.read_csv(R+'piloto/piloto_v1_atributo_so_op_principal.csv')
print('piloto v1:', p1.groupby('config').agg(n=('rpd','size'), ot=('rpd', lambda x: 100*(x<1e-9).mean()), cens=('cenario', lambda x: sorted(set(x)))).round(1).to_string())
