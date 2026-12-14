"""Experimento leve: variabilidade entre sementes e efeito do orcamento do SA (cenario 3, otimo 42570)."""
import random, time, statistics as st
from comum import *
H, L = importar_projeto()
dados = L.carrega_cenario('cenario_3.csv'); OT = 42570.0
s_edd, _ = H.construtiva_edd_setup(dados, SETUP, 5.0)
def roda_sa(L_):
    r = []
    for sd in range(10):
        random.seed(sd); t = time.time()
        _, c, it, _ = H.simulated_annealing(s_edd, dados, SETUP, CA, CE, 4, iter_por_temp=L_)
        r.append((c, it, time.time()-t))
    cs = [x[0] for x in r]
    print(f'SA EDD L={L_:5d}: aval={r[0][1]:7d} custo medio={st.mean(cs):9.1f} dp={st.stdev(cs):7.1f} min={min(cs):.0f} max={max(cs):.0f} '
          f'otimos={sum(abs(c-OT)<1e-6 for c in cs)}/10 tempo medio={st.mean(x[2] for x in r):.2f}s')
roda_sa(50)     # configuracao do projeto (6.750 avaliacoes)
roda_sa(1500)   # ~202.500 avaliacoes (mesma ordem do GRASP a=0.3 no cenario 3: 214.930)
r = []
for sd in range(5):
    random.seed(100+sd); sr, _ = H.construtiva_parcialmente_gulosa(dados, SETUP, CA, CE, 4, 0.3)
    _, c, it, log = H.grasp(dados, SETUP, CA, CE, 4, alpha=0.3, max_iter=30, seq_inicial=sr)
    r.append(c)
print(f'GRASP a=0.3 (30 it., 5 sementes): custos={r} otimos={sum(abs(c-OT)<1e-6 for c in r)}/5')
