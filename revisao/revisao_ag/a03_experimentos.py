import sys, random, time, pandas as pd, numpy as np; sys.dont_write_bytecode = True; sys.path.insert(0, '/home/claude/projeto/teste')
import experimento_estatistico_ag as ea
R = '/home/claude/projeto/resultados_estatisticos/'
ag = pd.read_csv(R + 'com_ag/replicacoes_ag.csv'); print('AG principal:', len(ag), ag.groupby(['cenario', 'metodo']).size().unique(), 'parada:', ag.parada_ag.value_counts().to_dict())
# combinados: linhas antigas identicas?
for antigo, comb, agf in [(R+'replicacoes.csv', R+'com_ag/replicacoes.csv', R+'com_ag/replicacoes_ag.csv'),
                          (R+'orcamento_igual/replicacoes.csv', R+'orcamento_igual/com_ag/replicacoes.csv', R+'orcamento_igual/com_ag/replicacoes_ag.csv')]:
    a = pd.read_csv(antigo); c = pd.read_csv(comb); g = pd.read_csv(agf)
    parte = c.iloc[:len(a)][a.columns]
    igual = parte.astype(str).equals(a.astype(str))
    print(f'{comb[len(R):]}: {len(a)} antigas + {len(g)} AG = {len(c)}; linhas antigas identicas: {igual}; parte AG identica: {c.iloc[len(a):][g.columns].reset_index(drop=True).astype(str).equals(g.astype(str))}')
# mesma solucao inicial RCL
old = pd.read_csv(R + 'replicacoes.csv')
m = ag[ag.metodo == 'AG_RCL'].merge(old[old.metodo == 'SA_RCL'], on=['cenario', 'semente'])
print('AG_RCL custo_inicial == SA_RCL custo_inicial:', (m.custo_inicial_x == m.custo_inicial_y).mean(), f'({len(m)} pares)')
# reproducao
rng = random.Random(31); leves = ag[ag.tempo_s < 3]
for _, r in leves.sample(5, random_state=7).iterrows():
    x = ea.executar((int(r.cenario), r.metodo, int(r.semente), None))
    print(f"C{r.cenario} {r.metodo} s{r.semente}: CSV {r.custo_final} aval {r.avaliacoes} ger {r.geracoes_ag} | rerun {x['custo_final']} aval {x['avaliacoes']} ger {x['geracoes_ag']} | seq igual {x['sequencia']==r.sequencia}")
og = pd.read_csv(R + 'orcamento_igual/com_ag/replicacoes_ag.csv'); cal = pd.read_csv(R + 'orcamento_igual/calibracao.csv').set_index('cenario')
print('orcamento AG:', len(og), og.parada_ag.value_counts().to_dict())
og['T'] = og.cenario.map(cal.T_bt_s); og['excesso_pct'] = 100*(og.tempo_s/og['T']-1)
print(og.groupby(['cenario','metodo']).agg(T=('T','first'), t_med=('tempo_s','median'), t_max=('tempo_s','max'), exc_med=('excesso_pct','median'), ger_med=('geracoes_ag','median'), ot=('atingiu_otimo','sum')).round(3).to_string())
for _, r in og.sample(3, random_state=3).iterrows():
    outs = [ea.executar((int(r.cenario), r.metodo, int(r.semente), float(cal.loc[r.cenario, 'T_bt_s']))) for _ in range(2)]
    print(f"[orc] C{r.cenario} {r.metodo} s{r.semente}: CSV {r.custo_final} ger {r.geracoes_ag} | rerun1 {outs[0]['custo_final']} ger {outs[0]['geracoes_ag']} | rerun2 {outs[1]['custo_final']} ger {outs[1]['geracoes_ag']}")
