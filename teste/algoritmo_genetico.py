# =============================================================================
# algoritmo_genetico.py
# Meta-heurística ALGORITMO GENÉTICO (AG) para o Flowshop Permutacional com
# setup dependente de família e custo de atraso + antecipação.
#
# Arquivo NOVO. Não altera nenhum arquivo existente: reutiliza a instância
# pré-compilada e o avaliador oficial de heuristicas.py (a mesma função
# objetivo de VND, GRASP, SA, Busca Tabu e B&B) e a construtiva RCL.
#
# Referências do método:
#   - Holland, J. H. (1975). Adaptation in Natural and Artificial Systems.
#   - Goldberg, D. E. (1989). Genetic Algorithms in Search, Optimization and
#     Machine Learning. Addison-Wesley.
#   - Davis, L. (1985). Applying adaptive algorithms to epistatic domains.
#     IJCAI 85 — cruzamento OX (order crossover).
#   - Goldberg, D. E.; Lingle, R. (1985). Alleles, loci and the TSP. ICGA 85
#     — cruzamento PMX (partially mapped crossover).
#   - Reeves, C. R. (1995). A genetic algorithm for flowshop sequencing.
#     Computers & Operations Research 22(1):5-13 — AG para o PFSP com
#     mutação por inserção (shift) e população semeada.
#   - Ruiz, R.; Maroto, C.; Alcaraz, J. (2006). Two new robust genetic
#     algorithms for the flowshop scheduling problem. OMEGA 34:461-476 —
#     população inicial semeada + aleatória e controle de clones.
#
# Desenho adotado (resumo):
#   * Representação: permutação das OPs (cromossomo = sequência).
#   * População inicial (tamanho P): 1 indivíduo = solução inicial fornecida
#     (EDD ou RCL, como nos outros métodos); uma fração `frac_rcl` gerada pela
#     construtiva RCL (alpha_rcl) para dar boa qualidade; o restante são
#     permutações aleatórias para dar diversidade. Sem indivíduos repetidos.
#   * Seleção: torneio binário.
#   * Cruzamento (prob. pc): PMX (padrão, escolhido no piloto) ou OX, gerando 2 filhos.
#   * Mutação (prob. pm por filho): inserção (retira uma OP e a reinsere em
#     outra posição), a vizinhança que melhor funciona no PFSP.
#   * Substituição geracional com elitismo (os `n_elite` melhores passam
#     intactos) e rejeição de clones: um filho idêntico a alguém já presente
#     na nova população é mutado de novo (até 5 tentativas) ou descartado.
#   * Parada: max_geracoes OU max_ger_sem_melhora gerações seguidas sem
#     melhorar o melhor indivíduo OU tempo_limite (opcional).
# =============================================================================
import math
import random
import time

import _compat_gurobi  # noqa: F401  (permite importar heuristicas sem Gurobi)
from heuristicas import _avaliar_indices, construtiva_parcialmente_gulosa
from busca_tabu import _instancia_segura  # mesma proteção contra o cache por id(dados)

_EPS = 1e-6


def parametros_padrao(n):
    """Parâmetros padrão em função do número de OPs (n).

    Escolhidos ANTES do experimento estatístico por um piloto (sementes
    101..105), registrado em resultados_estatisticos/piloto_ag/.
    """
    # Piloto (2 rodadas, 300 execuções): PMX dominou o OX em todas as combinações
    # (RPD médio 0,9-4,8% contra 9,2-9,4%); P=100 e pm=0,3 deu a melhor relação
    # qualidade/tempo (60% no ótimo, RPD 1,29%, ~1,7 s). P=200 deu 70% e 0,90%
    # com o dobro do tempo (~3,6 s).
    return {
        "tam_pop": 100,
        "prob_cruzamento": 0.9,
        "prob_mutacao": 0.3,
        "cruzamento": "pmx",
        "n_elite": 2,
        "frac_rcl": 0.25,
        "alpha_rcl": 0.3,
        "max_geracoes": 200 * n,
        "max_ger_sem_melhora": 50 * n,
    }


# -----------------------------------------------------------------------------
# OPERADORES GENÉTICOS (sobre listas de índices)
# -----------------------------------------------------------------------------
def cruzamento_ox(p1, p2, a, b):
    """Order Crossover (Davis, 1985), versão clássica com 'volta':
    o filho herda p1[a:b] nas mesmas posições; as posições restantes são
    preenchidas, a partir de b (circularmente), com os genes de p2 na ordem em
    que aparecem em p2 a partir de b, pulando os já herdados."""
    n = len(p1)
    filho = [None] * n
    filho[a:b] = p1[a:b]
    usados = set(p1[a:b])
    pos = b % n
    for k in range(n):
        g = p2[(b + k) % n]
        if g in usados:
            continue
        filho[pos] = g
        pos = (pos + 1) % n
    return filho


def cruzamento_pmx(p1, p2, a, b):
    """Partially Mapped Crossover (Goldberg & Lingle, 1985): o filho herda
    p1[a:b]; os genes de p2[a:b] que não entraram são colocados seguindo o
    mapeamento p1<->p2; o restante vem de p2 nas mesmas posições."""
    n = len(p1)
    filho = [None] * n
    filho[a:b] = p1[a:b]
    pos_em_p2 = {g: i for i, g in enumerate(p2)}
    segmento = set(p1[a:b])
    for i in range(a, b):
        g = p2[i]
        if g in segmento:
            continue
        j = i
        while a <= j < b:          # segue o mapeamento até sair do segmento
            j = pos_em_p2[p1[j]]
        filho[j] = g
    for i in range(n):
        if filho[i] is None:
            filho[i] = p2[i]
    return filho


def mutacao_insercao(ind, rng):
    n = len(ind)
    if n < 2:
        return ind[:]
    i = rng.randrange(n)
    j = rng.randrange(n - 1)
    if j >= i:
        j += 1
    novo = ind[:]
    g = novo.pop(i)
    novo.insert(j, g)
    return novo


def _torneio(pop, custos, rng):
    i = rng.randrange(len(pop))
    j = rng.randrange(len(pop))
    return pop[i] if custos[i] <= custos[j] else pop[j]


# -----------------------------------------------------------------------------
# NÚCLEO
# -----------------------------------------------------------------------------
def algoritmo_genetico_detalhado(seq_inicial, dados, matriz_setup, c_atraso, c_estoque,
                                 n_maq=4, tam_pop=None, prob_cruzamento=None,
                                 prob_mutacao=None, cruzamento=None, n_elite=None,
                                 frac_rcl=None, alpha_rcl=None, max_geracoes=None,
                                 max_ger_sem_melhora=None, tempo_limite=None, rng=None,
                                 intervalo_log=50, ao_fim_da_geracao=None):
    """Executa o AG e devolve um dicionário com solução e estatísticas.

    ao_fim_da_geracao: função opcional f(geracao, melhor_custo, populacao,
    custos) chamada ao fim de cada geração (usada nas verificações).
    tempo_limite: segundos, contados a partir da chamada (inclui a geração da
    população inicial); conferido ao início de cada geração.
    Observações (revisão independente): (i) os indivíduos RCL da população
    inicial usam o gerador global `random` mesmo se `rng` for outro gerador;
    nos experimentos o gerador global é semeado, então isso não afeta a
    reprodutibilidade; (ii) cerca de 1/6 das avaliações repete indivíduos da
    geração anterior (sem cache de custos) — um cache aceleraria o AG sem
    mudar a busca.
    """
    t_inicio = time.perf_counter()
    if rng is None:
        rng = random  # mesmo gerador global dos outros métodos
    n = len(seq_inicial)
    par = parametros_padrao(n)
    tam_pop = par['tam_pop'] if tam_pop is None else tam_pop
    prob_cruzamento = par['prob_cruzamento'] if prob_cruzamento is None else prob_cruzamento
    prob_mutacao = par['prob_mutacao'] if prob_mutacao is None else prob_mutacao
    cruzamento = par['cruzamento'] if cruzamento is None else cruzamento
    n_elite = par['n_elite'] if n_elite is None else n_elite
    frac_rcl = par['frac_rcl'] if frac_rcl is None else frac_rcl
    alpha_rcl = par['alpha_rcl'] if alpha_rcl is None else alpha_rcl
    max_geracoes = par['max_geracoes'] if max_geracoes is None else max_geracoes
    max_ger_sem_melhora = par['max_ger_sem_melhora'] if max_ger_sem_melhora is None else max_ger_sem_melhora
    if cruzamento not in ('ox', 'pmx'):
        raise ValueError("cruzamento deve ser 'ox' ou 'pmx'")
    oper_cx = cruzamento_ox if cruzamento == 'ox' else cruzamento_pmx

    inst = _instancia_segura(dados, matriz_setup, n_maq)
    ops = inst['ops']
    o2i = inst['op_to_idx']

    def avaliar(ind):
        return _avaliar_indices(ind, inst, c_atraso, c_estoque, n_maq)

    avaliacoes = 0
    # ---------------- população inicial ----------------
    semente = [o2i[o] for o in seq_inicial]
    pop, vistos = [semente], {tuple(semente)}
    n_rcl = int(round(frac_rcl * (tam_pop - 1)))
    tentativas = 0
    while len(pop) < 1 + n_rcl and tentativas < 5 * tam_pop and n >= 2:
        tentativas += 1
        s, _ = construtiva_parcialmente_gulosa(dados, matriz_setup, c_atraso, c_estoque, n_maq, alpha_rcl)
        ind = [o2i[o] for o in s]
        if tuple(ind) not in vistos:
            vistos.add(tuple(ind))
            pop.append(ind)
    tentativas = 0
    max_distintos = math.factorial(n) if n <= 10 else float('inf')
    while len(pop) < min(tam_pop, max_distintos) and tentativas < 50 * tam_pop:
        tentativas += 1
        ind = list(range(n))
        rng.shuffle(ind)
        if tuple(ind) not in vistos:
            vistos.add(tuple(ind))
            pop.append(ind)
    custos = [avaliar(ind) for ind in pop]
    avaliacoes += len(pop)

    ib = min(range(len(pop)), key=custos.__getitem__)
    melhor, melhor_custo = pop[ib][:], custos[ib]
    custo_inicial = custos[0]
    log = [
        f"\n=== META-HEURÍSTICA: ALGORITMO GENÉTICO (P={tam_pop}, pc={prob_cruzamento}, "
        f"pm={prob_mutacao}, cruzamento={cruzamento.upper()}, elite={n_elite}, "
        f"max_ger={max_geracoes}, max_sem_melhora={max_ger_sem_melhora}) ===",
        f"Custo Inicial (indivíduo semente): R$ {custo_inicial:.2f}",
        f"Melhor da população inicial: R$ {melhor_custo:.2f} | população com {len(pop)} indivíduos distintos\n",
    ]

    ger = 0
    ger_sem_melhora = 0
    ger_melhor = 0
    clones_descartados = 0
    parada = 'max_geracoes'
    while ger < max_geracoes and n >= 2:
        if tempo_limite is not None and time.perf_counter() - t_inicio >= tempo_limite:
            parada = 'tempo_limite'
            break
        ger += 1
        ordem = sorted(range(len(pop)), key=custos.__getitem__)
        nova = [pop[i] for i in ordem[:n_elite]]
        novos_custos = [custos[i] for i in ordem[:n_elite]]
        vistos = {tuple(x) for x in nova}
        tentativas = 0
        while len(nova) < len(pop) and tentativas < 20 * len(pop):
            tentativas += 1
            p1 = _torneio(pop, custos, rng)
            p2 = _torneio(pop, custos, rng)
            if rng.random() < prob_cruzamento:
                a = rng.randrange(n)
                b = rng.randrange(n)
                if a > b:
                    a, b = b, a
                b += 1
                filhos = [oper_cx(p1, p2, a, b), oper_cx(p2, p1, a, b)]
            else:
                filhos = [p1[:], p2[:]]
            for f in filhos:
                if len(nova) >= len(pop):
                    break
                if rng.random() < prob_mutacao:
                    f = mutacao_insercao(f, rng)
                k = 0
                while tuple(f) in vistos and k < 5:  # rejeição de clones
                    f = mutacao_insercao(f, rng)
                    k += 1
                if tuple(f) in vistos:
                    clones_descartados += 1
                    continue
                vistos.add(tuple(f))
                nova.append(f)
                novos_custos.append(avaliar(f))
                avaliacoes += 1
        pop, custos = nova, novos_custos
        ib = min(range(len(pop)), key=custos.__getitem__)
        if custos[ib] < melhor_custo - _EPS:
            ganho = melhor_custo - custos[ib]
            melhor, melhor_custo = pop[ib][:], custos[ib]
            ger_melhor = ger
            ger_sem_melhora = 0
            log.append(f"  [Geração {ger:04d}] NOVO MELHOR: R$ {melhor_custo:.2f} (-R$ {ganho:.2f})")
        else:
            ger_sem_melhora += 1
        if ao_fim_da_geracao is not None:
            ao_fim_da_geracao(ger, melhor_custo, pop, custos)
        if intervalo_log and ger % intervalo_log == 0:
            media = sum(custos) / len(custos)
            log.append(f"  [Geração {ger:04d}] Melhor: R$ {melhor_custo:.2f} | média da população: "
                       f"R$ {media:.2f} | {ger_sem_melhora} ger. sem melhora")
        if ger_sem_melhora >= max_ger_sem_melhora:
            parada = 'max_ger_sem_melhora'
            break

    custo_conf = avaliar(melhor)
    if abs(custo_conf - melhor_custo) > 1e-4:
        raise AssertionError(f"Inconsistência no custo do AG: {melhor_custo} vs {custo_conf}")
    log.append(f"\nFim do Algoritmo Genético ({parada}): Melhor custo = R$ {melhor_custo:.2f} | "
               f"{ger} gerações | melhor na geração {ger_melhor} | clones descartados: "
               f"{clones_descartados} | avaliações: {avaliacoes}")
    return {
        'seq': [ops[i] for i in melhor], 'custo': custo_conf, 'custo_inicial': custo_inicial,
        'avaliacoes': avaliacoes, 'geracoes': ger, 'ger_melhor': ger_melhor,
        'clones_descartados': clones_descartados, 'log': log, 'parada': parada,
    }


def algoritmo_genetico(seq_inicial, dados, matriz_setup, c_atraso, c_estoque, n_maq=4, **kw):
    """Mesmo formato de retorno dos outros métodos do projeto:
    (sequência final, custo final, nº de avaliações, log)."""
    r = algoritmo_genetico_detalhado(seq_inicial, dados, matriz_setup, c_atraso, c_estoque, n_maq, **kw)
    return r['seq'], r['custo'], r['avaliacoes'], r['log']
