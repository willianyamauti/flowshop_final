import sys, random, csv, time
sys.dont_write_bytecode = True; sys.path.insert(0, '/home/claude/projeto/teste')
import experimento_estatistico as ee, experimento_orcamento_igual as eo
R = '/home/claude/projeto/resultados_estatisticos/'
rows = list(csv.DictReader(open(R+'replicacoes.csv')))
leves = [r for r in rows if not (r['metodo'].startswith('GRASP') and r['cenario'] in '45')]
rng = random.Random(4242); amostra = rng.sample(leves, 6)
amostra.append(next(r for r in rows if r['metodo']=='GRASP_a0.3' and r['cenario']=='5' and r['semente']=='17'))
for r in amostra:
    t = time.time(); x = ee.executar_uma((int(r['cenario']), r['metodo'], int(r['semente'])))
    print(f"C{r['cenario']} {r['metodo']:10s} s{r['semente']:>2s}: CSV={r['custo_final']} ini={r['custo_inicial']} | rerun={x['custo_final']} ini={x['custo_inicial']} "
          f"aval {r['avaliacoes']}/{x['avaliacoes']} | seq igual={x['sequencia']==r['sequencia']} | t_csv={r['tempo_s']} t_agora={time.time()-t:.2f}")
rows2 = list(csv.DictReader(open(R+'orcamento_igual/replicacoes.csv')))
cal = {int(c['cenario']): {k: (float(v) if '.' in v else int(v)) for k, v in c.items()} for c in csv.DictReader(open(R+'orcamento_igual/calibracao.csv'))}
for r in random.Random(7).sample([r for r in rows2 if r['metodo'] in ('SA_EDD','SA_RCL','GRASP_a0.3')], 3):
    x = eo.executar((int(r['cenario']), r['metodo'], int(r['semente']), cal[int(r['cenario'])]))
    print(f"[orc.igual] C{r['cenario']} {r['metodo']:10s} s{r['semente']:>2s}: CSV={r['custo_final']} rerun={x['custo_final']} aval {r['avaliacoes']}/{x['avaliacoes']} seq igual={x['sequencia']==r['sequencia']}")
