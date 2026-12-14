# =============================================================================
# verifica_algoritmo_genetico.py
# Bateria de verificações do Algoritmo Genético (arquivo novo).
#
#  G1. Operadores contra exemplos de livro-texto calculados à mão
#      (Eiben & Smith, Introduction to Evolutionary Computing, cap. 4):
#      OX e PMX com p1 = 1..9, p2 = 9 3 7 8 2 6 5 1 4, segmento 4-7.
#  G2. Propriedades dos operadores em 20.000 testes aleatórios: filhos são
#      permutações; OX preserva o segmento de p1 e a ordem relativa de p2 no
#      resto; PMX preserva o segmento de p1 e copia de p2 toda posição fora do
#      segmento cujo gene não está no segmento; mutação de inserção move
#      exatamente uma OP.
#  G3. Execução nos 5 cenários: solução é permutação, custo confere com
#      avaliar_sequencia, melhor custo nunca piora entre gerações (elitismo),
#      população sem clones em todas as gerações.
#  G4. Reprodutibilidade: mesma semente -> mesma solução e mesmas avaliações.
#  G5. Cenário 1: ótimo por força bruta (8!) e acerto do AG em 10 sementes.
#  G6. tempo_limite respeitado (excesso <= 1 geração).
#
# Uso:  python verifica_algoritmo_genetico.py
# =============================================================================
import itertools
import random
import sys
import time

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import (_compilar_instancia, _avaliar_indices, avaliar_sequencia,
                         construtiva_edd_setup)
import algoritmo_genetico as ag

C_ATRASO, C_ESTOQUE, N_MAQ = 600.0, 180.0, 4
MS = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0},
      'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
      'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
falhas = []


def ok(cond, msg):
    print(("  [OK]    " if cond else "  [FALHA] ") + msg)
    if not cond:
        falhas.append(msg)


def g1():
    print("\nG1 - exemplos de livro-texto (Eiben & Smith)")
    p1 = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    p2 = [9, 3, 7, 8, 2, 6, 5, 1, 4]
    ox = ag.cruzamento_ox(p1, p2, 3, 7)
    ok(ox == [3, 8, 2, 4, 5, 6, 7, 1, 9], f"OX  -> {ox} (esperado [3, 8, 2, 4, 5, 6, 7, 1, 9])")
    pmx = ag.cruzamento_pmx(p1, p2, 3, 7)
    ok(pmx == [9, 3, 2, 4, 5, 6, 7, 1, 8], f"PMX -> {pmx} (esperado [9, 3, 2, 4, 5, 6, 7, 1, 8])")


def g2():
    print("\nG2 - propriedades em 20.000 testes aleatórios")
    rng = random.Random(7)
    erros = {'perm': 0, 'ox_seg': 0, 'ox_ordem': 0, 'pmx_seg': 0, 'pmx_copia': 0, 'mut': 0}
    for _ in range(20000):
        n = rng.randint(2, 25)
        p1 = list(range(n)); rng.shuffle(p1)
        p2 = list(range(n)); rng.shuffle(p2)
        a = rng.randrange(n); b = rng.randrange(n)
        if a > b:
            a, b = b, a
        b += 1
        fo = ag.cruzamento_ox(p1, p2, a, b)
        fp = ag.cruzamento_pmx(p1, p2, a, b)
        for f in (fo, fp):
            if sorted(f) != list(range(n)):
                erros['perm'] += 1
        if fo[a:b] != p1[a:b]:
            erros['ox_seg'] += 1
        seg = set(p1[a:b])
        resto_filho = [fo[(b + k) % n] for k in range(n - (b - a))]
        resto_p2 = [g for g in (p2[(b + k) % n] for k in range(n)) if g not in seg]
        if resto_filho != resto_p2:
            erros['ox_ordem'] += 1
        if fp[a:b] != p1[a:b]:
            erros['pmx_seg'] += 1
        for i in list(range(0, a)) + list(range(b, n)):
            if p2[i] not in seg and fp[i] != p2[i]:
                erros['pmx_copia'] += 1
                break
        m = ag.mutacao_insercao(p1, rng)
        # exatamente uma OP muda de lugar: removê-la de ambas deixa listas iguais
        if sorted(m) != list(range(n)) or m == p1:
            erros['mut'] += 1
        else:
            if not any([x for x in m if x != g] == [x for x in p1 if x != g] for g in p1):
                erros['mut'] += 1
    for k, v in erros.items():
        ok(v == 0, f"{k}: {v} erros")


def g3_g4():
    print("\nG3/G4 - execução nos 5 cenários, elitismo, clones e reprodutibilidade")
    for c in range(1, 6):
        dados = carrega_cenario(f"cenario_{c}.csv")
        random.seed(3)
        s0, _ = construtiva_edd_setup(dados, MS, 5.0)
        hist, clones_pop = [], [0]

        def cb(g, mc, pop, cus):
            hist.append(mc)
            if len({tuple(x) for x in pop}) != len(pop):
                clones_pop[0] += 1
            inst = _compilar_instancia(dados, MS, N_MAQ)
            if g % 25 == 0:  # amostra: custos guardados = custos recalculados
                for x, cx in zip(pop, cus):
                    if abs(_avaliar_indices(x, inst, C_ATRASO, C_ESTOQUE, N_MAQ) - cx) > 1e-6:
                        clones_pop[0] += 1000
        r = ag.algoritmo_genetico_detalhado(s0, dados, MS, C_ATRASO, C_ESTOQUE, N_MAQ,
                                            intervalo_log=0, ao_fim_da_geracao=cb)
        mono = all(hist[i + 1] <= hist[i] + 1e-9 for i in range(len(hist) - 1))
        ok(sorted(r['seq']) == sorted(x['op'] for x in dados) and
           abs(avaliar_sequencia(r['seq'], dados, MS, C_ATRASO, C_ESTOQUE, N_MAQ) - r['custo']) < 1e-6,
           f"Cenário {c}: permutação válida e custo confere (R$ {r['custo']:,.2f}; {r['geracoes']} gerações; {r['parada']})")
        ok(mono, f"Cenário {c}: melhor custo nunca piora entre gerações")
        ok(clones_pop[0] == 0, f"Cenário {c}: população sem clones e custos guardados corretos")
        random.seed(3)
        s0b, _ = construtiva_edd_setup(dados, MS, 5.0)
        r2 = ag.algoritmo_genetico_detalhado(s0b, dados, MS, C_ATRASO, C_ESTOQUE, N_MAQ, intervalo_log=0)
        ok(r2['seq'] == r['seq'] and r2['avaliacoes'] == r['avaliacoes'],
           f"Cenário {c}: reprodutível com a mesma semente")


def g5():
    print("\nG5 - Cenário 1: força bruta x AG")
    dados = carrega_cenario("cenario_1.csv")
    inst = _compilar_instancia(dados, MS, N_MAQ)
    otimo = min(_avaliar_indices(list(p), inst, C_ATRASO, C_ESTOQUE, N_MAQ)
                for p in itertools.permutations(range(len(dados))))
    ac = 0
    for s in range(1, 11):
        random.seed(s)
        s0, _ = construtiva_edd_setup(dados, MS, 5.0)
        _q, c, _a, _l = ag.algoritmo_genetico(s0, dados, MS, C_ATRASO, C_ESTOQUE, N_MAQ)
        ac += abs(c - otimo) < 1e-6
    ok(abs(otimo - 7920.0) < 1e-6, f"ótimo por enumeração = R$ {otimo:,.2f} (igual ao B&B)")
    ok(ac == 10, f"AG atingiu o ótimo em {ac}/10 sementes")


def g6():
    print("\nG6 - limite de tempo")
    dados = carrega_cenario("cenario_4.csv")
    for lim in (0.2, 0.5):
        random.seed(1)
        s0, _ = construtiva_edd_setup(dados, MS, 5.0)
        t = time.perf_counter()
        r = ag.algoritmo_genetico_detalhado(s0, dados, MS, C_ATRASO, C_ESTOQUE, N_MAQ,
                                            tempo_limite=lim, max_ger_sem_melhora=10 ** 9,
                                            intervalo_log=0)
        dt = time.perf_counter() - t
        ok(r['parada'] == 'tempo_limite' and dt < lim + 0.05,
           f"limite {lim}s: parou por tempo em {dt:.3f}s ({r['geracoes']} gerações)")


if __name__ == "__main__":
    t0 = time.perf_counter()
    g1(); g2(); g3_g4(); g5(); g6()
    print(f"\nTempo total: {time.perf_counter() - t0:.1f}s")
    if falhas:
        print(f"\n{len(falhas)} FALHA(S):")
        for f in falhas:
            print("  -", f)
        sys.exit(1)
    print("\nTODAS AS VERIFICAÇÕES PASSARAM.")
