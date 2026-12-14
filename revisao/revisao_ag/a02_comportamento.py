import sys, random, time; sys.dont_write_bytecode = True; sys.path.insert(0, '/home/claude/projeto/teste')
import algoritmo_genetico as ag, heuristicas as H
from leitor_dados import carrega_cenario
from heuristicas import construtiva_edd_setup, construtiva_parcialmente_gulosa
MS = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0}, 'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5}, 'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
orig = ag._avaliar_indices
for c in [3, 4]:
    dados = carrega_cenario(f'cenario_{c}.csv'); random.seed(1)
    s0, _ = construtiva_edd_setup(dados, MS, 5.0)
    avaliados = []; tam = []; pops = [None]
    def cont(ind, *a):
        avaliados.append(tuple(ind)); return orig(ind, *a)
    reav = [0, 0]  # filhos identicos a alguem da populacao ANTERIOR; total de filhos
    def cb(g, best, pop, custos):
        tam.append(len(pop))
        if pops[0] is not None:
            ant = pops[0]; novos = [tuple(x) for x in pop[2:]]
            reav[0] += sum(x in ant for x in novos); reav[1] += len(novos)
        pops[0] = {tuple(x) for x in pop}
        ok = all(abs(orig(x, *argsv[0]) - cc) < 1e-6 for x, cc in zip(pop[:3], custos[:3]))
        if not ok: print('custo guardado errado!')
    inst = ag._instancia_segura(dados, MS, 4); argsv = [(inst, 600.0, 180.0, 4)]
    ag._avaliar_indices = cont
    max_g = 150
    r = ag.algoritmo_genetico_detalhado(s0, dados, MS, 600.0, 180.0, 4, max_geracoes=max_g, intervalo_log=0, ao_fim_da_geracao=cb)
    ag._avaliar_indices = orig
    P = 100
    print(f'C{c}: geracoes={r["geracoes"]} pop min/max={min(tam)}/{max(tam)} | avaliacoes retornadas={r["avaliacoes"]} '
          f'contadas pelo wrapper={len(avaliados)-1} (1 = reconferencia final) | formula P+g*(P-2)={P + r["geracoes"]*(P-2)} | '
          f'clones descartados={r["clones_descartados"]} | filhos identicos a individuo da geracao anterior (reavaliados): {reav[0]}/{reav[1]} = {100*reav[0]/reav[1]:.1f}%')
# rng explicito x gerador global: populacao RCL usa random global
dados = carrega_cenario('cenario_3.csv'); s0, _ = construtiva_edd_setup(dados, MS, 5.0); res = []
for k in range(2):
    random.seed(1000 + k)   # gerador global diferente, rng explicito igual
    r = ag.algoritmo_genetico_detalhado(s0, dados, MS, 600.0, 180.0, 4, max_geracoes=30, rng=random.Random(42), intervalo_log=0)
    res.append((r['custo'], r['avaliacoes'], tuple(r['seq'])))
print('rng=Random(42) com estado global diferente -> resultados iguais?', res[0] == res[1])
# populacao com n pequeno (n=3 -> 3! = 6 permutacoes)
d3 = [dict(op=f'OP{i}', familia='F1', p=[1.0]*4, d=5.0+i) for i in range(3)]
H._CACHE_INSTANCIAS.clear(); random.seed(3)
r = ag.algoritmo_genetico_detalhado(['OP0','OP1','OP2'], d3, MS, 600.0, 180.0, 4, max_geracoes=5, intervalo_log=0,
                                    ao_fim_da_geracao=lambda g, b, pop, cs: print(f'  n=3 ger {g}: pop={len(pop)}'))
# tempo da populacao inicial (25 RCL) no C4
dados = carrega_cenario('cenario_4.csv'); random.seed(1); t = time.perf_counter()
for _ in range(25): construtiva_parcialmente_gulosa(dados, MS, 600.0, 180.0, 4, 0.3)
print(f'C4: 25 construcoes RCL = {time.perf_counter()-t:.3f}s')
