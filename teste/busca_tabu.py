# =============================================================================
# busca_tabu.py
# Meta-heurística BUSCA TABU (Tabu Search) para o Flowshop Permutacional com
# setup dependente de família e custo de atraso + antecipação.
#
# Arquivo NOVO. Não altera nada em heuristicas.py: apenas reutiliza a
# pré-compilação da instância (_compilar_instancia) e o avaliador oficial
# (_avaliar_indices), garantindo que a Busca Tabu use exatamente a mesma
# função objetivo dos demais métodos (VND, GRASP, SA e B&B).
#
# Referências do método:
#   - Glover, F. (1989). Tabu Search — Part I. ORSA Journal on Computing 1(3).
#   - Glover, F. (1990). Tabu Search — Part II. ORSA Journal on Computing 2(1).
#   - Taillard, É. (1990). Some efficient heuristic methods for the flow shop
#     sequencing problem. EJOR 47(1) — vizinhança de inserção no PFSP.
#   - Taillard, É. (1991). Robust taboo search for the quadratic assignment
#     problem. Parallel Computing 17 — duração tabu sorteada a cada movimento.
#
# Desenho adotado (resumo):
#   * Vizinhanças: Inserção + Swap + Bloco (as mesmas do VND/GRASP/SA).
#   * Estratégia: melhor vizinho admissível (best-improvement) a cada iteração,
#     aceitando PIORAS quando não há melhora (é isso que tira a busca de ótimos
#     locais), com empate resolvido por sorteio.
#   * Atributo tabu: par (OP, posição). Ao executar um movimento, TODA OP que
#     mudou de posição grava (OP, posição antiga) como proibido por `tenure`
#     iterações. Um vizinho é tabu se alguma OP que muda de posição for parar
#     numa posição proibida para ela. Como o atributo é definido pelo
#     resultado (e não pela descrição do movimento), movimentos equivalentes
#     (ex.: inserção i->i+1 e inserção i+1->i, ou um bloco e a inserção
#     correspondente) não conseguem desfazer o passo anterior. Uma primeira
#     versão que marcava só a OP "principal" ciclava (período 2 no cenário 2);
#     isso está registrado em REGISTRO_DE_PASSOS.md.
#   * Duração tabu (tenure) sorteada a cada iteração em [tenure_min,
#     tenure_max] (Taillard, 1991).
#   * Critério de aspiração por objetivo: um movimento tabu é permitido se
#     gerar custo estritamente menor que o melhor custo global já encontrado.
#   * Parada: max_iter iterações OU max_iter_sem_melhora iterações seguidas
#     sem melhorar o melhor global.
#   * Avaliação incremental exata: vizinhos que só mudam a partir da posição p
#     reaproveitam o cronograma já calculado das posições 0..p-1, e a avaliação
#     é interrompida assim que o custo parcial ultrapassa o melhor candidato da
#     iteração (os custos parciais só crescem, então o corte não perde nenhum
#     vizinho melhor). O resultado é idêntico à avaliação completa — isso é
#     verificado em verifica_busca_tabu.py.
# =============================================================================
import math
import random
import time

import _compat_gurobi  # noqa: F401  (permite importar heuristicas sem Gurobi)
import heuristicas
from heuristicas import _compilar_instancia, _avaliar_indices

_EPS = 1e-6


def _instancia_segura(dados, matriz_setup, n_maq):
    """Obtém a instância compilada conferindo se o cache de heuristicas.py não
    devolveu dados de OUTRA lista (a chave do cache usa id(dados), que o Python
    pode reaproveitar quando uma lista de mesmo tamanho é recriada). Se houver
    divergência, limpa o cache e recompila. Não altera heuristicas.py."""
    inst = _compilar_instancia(dados, matriz_setup, n_maq)
    fam_idx = {}
    ok = (inst['ops'] == [x['op'] for x in dados]
          and inst['p_list'] == [tuple(float(v) for v in x['p']) for x in dados]
          and inst['d_list'] == [float(x['d']) for x in dados])
    if ok:  # a família de cada OP também tem de bater (via a mesma tradução índice->família)
        for x, f_idx in zip(dados, inst['fam_list']):
            if fam_idx.setdefault(x['familia'], f_idx) != f_idx:
                ok = False
                break
    if not ok:
        heuristicas._CACHE_INSTANCIAS.clear()
        inst = _compilar_instancia(dados, matriz_setup, n_maq)
    return inst


def parametros_padrao(n):
    """Parâmetros padrão da Busca Tabu em função do número de OPs (n).

    Escolhidos antes do experimento estatístico por um piloto pequeno,
    registrado em resultados_estatisticos/piloto/ (piloto_busca_tabu.py).
    """
    tenure_min = max(3, int(round(n / 4)))
    tenure_max = max(tenure_min + 2, int(round(n / 2)))
    return {
        "max_iter": 50 * n,
        "max_iter_sem_melhora": 10 * n,
        "tenure_min": tenure_min,
        "tenure_max": tenure_max,
    }


# -----------------------------------------------------------------------------
# AVALIAÇÃO INCREMENTAL (prefixo reaproveitado)
# -----------------------------------------------------------------------------
def _prefixos(seq_idx, inst, c_atraso, c_estoque, n_maq):
    """Guarda, para cada posição k, o estado ANTES de processar a posição k:
    tempos de término por máquina da OP anterior e custo acumulado."""
    p_list = inst['p_list']
    fam_list = inst['fam_list']
    d_list = inst['d_list']
    s_mat = inst['s_mat']

    n = len(seq_idx)
    estados = [None] * (n + 1)
    custos = [0.0] * (n + 1)
    c_prev = [0.0] * n_maq
    custo = 0.0
    estados[0] = tuple(c_prev)

    for k, idx in enumerate(seq_idx):
        p_curr = p_list[idx]
        if k == 0:
            acc = 0.0
            for m in range(n_maq):
                acc += p_curr[m]
                c_prev[m] = acc
        else:
            s = s_mat[fam_list[seq_idx[k - 1]]][fam_list[idx]]
            c_prev[0] = c_prev[0] + s + p_curr[0]
            for m in range(1, n_maq):
                left = c_prev[m - 1]
                top = c_prev[m] + s
                c_prev[m] = (left if left > top else top) + p_curr[m]
        diff = c_prev[n_maq - 1] - d_list[idx]
        if diff > 0.0:
            custo += c_atraso * diff
        elif diff < 0.0:
            custo -= c_estoque * diff
        estados[k + 1] = tuple(c_prev)
        custos[k + 1] = custo
    return estados, custos


def _avaliar_a_partir_de(viz, p, estados, custos, inst, c_atraso, c_estoque, n_maq, corte):
    """Custo de `viz` sabendo que viz[:p] é igual à sequência corrente.

    Retorna None se o custo parcial ultrapassar `corte` (vizinho descartado).
    A recorrência é a MESMA de heuristicas._avaliar_indices.
    """
    p_list = inst['p_list']
    fam_list = inst['fam_list']
    d_list = inst['d_list']
    s_mat = inst['s_mat']
    ult = n_maq - 1

    c_prev = list(estados[p])
    custo = custos[p]
    for k in range(p, len(viz)):
        idx = viz[k]
        p_curr = p_list[idx]
        if k == 0:
            acc = 0.0
            for m in range(n_maq):
                acc += p_curr[m]
                c_prev[m] = acc
        else:
            s = s_mat[fam_list[viz[k - 1]]][fam_list[idx]]
            c_prev[0] = c_prev[0] + s + p_curr[0]
            for m in range(1, n_maq):
                left = c_prev[m - 1]
                top = c_prev[m] + s
                c_prev[m] = (left if left > top else top) + p_curr[m]
        diff = c_prev[ult] - d_list[idx]
        if diff > 0.0:
            custo += c_atraso * diff
        elif diff < 0.0:
            custo -= c_estoque * diff
        if custo > corte:
            return None
    return custo


# -----------------------------------------------------------------------------
# GERAÇÃO DOS MOVIMENTOS (sem duplicatas óbvias)
# -----------------------------------------------------------------------------
def _movimentos(n, estruturas):
    """Lista de movimentos (tipo, i, j). Calculada uma vez por instância.

    - insercao (i, j): retira a OP da posição i e a coloca na posição j.
      O caso j == i-1 é omitido porque é idêntico à inserção (i-1 -> i).
    - swap (i, j), i < j: troca as OPs das posições i e j. O caso adjacente
      (j == i+1) é omitido quando a inserção também está ativa (é o mesmo vizinho).
    - bloco (i, j): retira o par de OPs das posições i, i+1 e o reinsere
      começando na posição j da sequência restante (j != i).
    """
    movs = []
    if 'insercao' in estruturas:
        for i in range(n):
            for j in range(n):
                if j != i and j != i - 1:
                    movs.append(('insercao', i, j))
    if 'swap' in estruturas:
        for i in range(n):
            for j in range(i + 1, n):
                if j == i + 1 and 'insercao' in estruturas:
                    continue
                movs.append(('swap', i, j))
    if 'bloco' in estruturas and n > 2:
        for i in range(n - 1):
            for j in range(n - 1):
                if j != i:
                    movs.append(('bloco', i, j))
    return movs


def _aplicar(seq, mov):
    """Aplica o movimento e devolve (vizinho, p, q), em que p e q são a primeira
    e a última posição que PODEM ter mudado (todas as outras são iguais)."""
    tipo, i, j = mov
    viz = seq.copy()
    if tipo == 'insercao':
        elem = viz.pop(i)
        viz.insert(j, elem)
        return viz, (i if i < j else j), (j if i < j else i)
    if tipo == 'swap':
        viz[i], viz[j] = viz[j], viz[i]
        return viz, i, j
    # bloco de tamanho 2
    bloco = viz[i:i + 2]
    rest = viz[:i] + viz[i + 2:]
    viz = rest[:j] + bloco + rest[j:]
    return viz, (i if i < j else j), (j if i < j else i) + 1


def _e_tabu(seq, viz, p, q, tabu, it):
    """Vizinho é tabu se alguma OP que muda de posição cai numa posição
    proibida para ela."""
    for k in range(p, q + 1):
        op = viz[k]
        if op != seq[k] and tabu[op][k] >= it:
            return True
    return False


def _descrever(mov, seq, ops):
    tipo, i, j = mov
    if tipo == 'insercao':
        return f"Inserção: {ops[seq[i]]} pos {i} -> {j}"
    if tipo == 'swap':
        return f"Swap: {ops[seq[i]]}(pos {i}) <-> {ops[seq[j]]}(pos {j})"
    return f"Bloco({ops[seq[i]]}-{ops[seq[i + 1]]}): pos {i} -> {j}"


# -----------------------------------------------------------------------------
# NÚCLEO DA BUSCA TABU
# -----------------------------------------------------------------------------
def busca_tabu_detalhada(seq_inicial, dados, matriz_setup, c_atraso, c_estoque,
                         n_maq=4, max_iter=None, max_iter_sem_melhora=None,
                         tenure_min=None, tenure_max=None, estruturas=None,
                         rng=None, intervalo_log=50, ao_fim_da_iteracao=None,
                         tempo_limite=None):
    """Executa a Busca Tabu e devolve um dicionário com solução e estatísticas.

    ao_fim_da_iteracao: função opcional f(iteracao, custo_atual, melhor_custo)
    chamada ao fim de cada iteração (usada nas verificações e no gráfico de
    convergência; não altera a busca).
    tempo_limite: limite opcional de tempo em segundos, contado a partir da
    chamada; conferido ao início de cada iteração (parada 'tempo_limite').
    """
    t_inicio = time.perf_counter()
    if estruturas is None or len(estruturas) == 0:
        estruturas = ['insercao', 'swap', 'bloco']
    if rng is None:
        rng = random  # mesmo gerador global usado por GRASP e SA

    inst = _instancia_segura(dados, matriz_setup, n_maq)
    ops = inst['ops']
    op_to_idx = inst['op_to_idx']
    n = len(seq_inicial)

    padrao = parametros_padrao(n)
    max_iter = padrao['max_iter'] if max_iter is None else max_iter
    max_iter_sem_melhora = (padrao['max_iter_sem_melhora']
                            if max_iter_sem_melhora is None else max_iter_sem_melhora)
    tenure_min = padrao['tenure_min'] if tenure_min is None else tenure_min
    tenure_max = padrao['tenure_max'] if tenure_max is None else tenure_max
    if tenure_max < tenure_min:
        raise ValueError("tenure_max deve ser >= tenure_min")

    seq_atual = [op_to_idx[o] for o in seq_inicial]
    custo_atual = _avaliar_indices(seq_atual, inst, c_atraso, c_estoque, n_maq)
    custo_inicial = custo_atual
    melhor_seq = seq_atual.copy()
    melhor_custo = custo_atual

    log = [
        f"\n=== META-HEURÍSTICA: BUSCA TABU (max_iter={max_iter}, "
        f"max_sem_melhora={max_iter_sem_melhora}, tenure~U[{tenure_min},{tenure_max}], "
        f"vizinhanças={'+'.join(estruturas)}) ===",
        f"Custo Inicial: R$ {custo_atual:.2f}\n",
    ]

    if n < 2:
        log.append("Sequência com menos de 2 OPs: nada a otimizar.")
        return {
            'seq': [ops[i] for i in melhor_seq], 'custo': melhor_custo,
            'custo_inicial': custo_inicial, 'avaliacoes': 0, 'iteracoes': 0,
            'iter_melhor': 0, 'movs_tabu_aspirados': 0, 'iteracoes_piora': 0, 'iteracoes_todos_tabu': 0,
            'log': log, 'parada': 'n<2',
        }

    movimentos = _movimentos(n, estruturas)
    # tabu[op][pos] = última iteração (inclusive) em que (op, pos) é proibido
    tabu = [[-1] * n for _ in range(len(ops))]

    avaliacoes = 0
    it = 0
    it_sem_melhora = 0
    iter_melhor = 0
    aspirados = 0
    pioras = 0
    todos_tabu = 0
    parada = 'max_iter'

    while it < max_iter:
        if tempo_limite is not None and time.perf_counter() - t_inicio >= tempo_limite:
            parada = 'tempo_limite'
            break
        it += 1
        estados, custos = _prefixos(seq_atual, inst, c_atraso, c_estoque, n_maq)

        melhor_adm_custo = math.inf     # melhor vizinho admissível desta iteração
        melhores_adm = []               # empates (para sorteio)
        melhor_tabu_custo = math.inf    # reserva caso TODOS sejam tabu
        melhores_tabu = []

        for mov in movimentos:
            viz, p, q = _aplicar(seq_atual, mov)
            # Corte exato: enquanto não houver vizinho admissível, avalia tudo;
            # depois, só interessam vizinhos com custo <= melhor admissível
            # (um tabu aspirado também precisa ser <= melhor admissível).
            corte = melhor_adm_custo if melhores_adm else math.inf
            avaliacoes += 1
            c = _avaliar_a_partir_de(viz, p, estados, custos, inst, c_atraso, c_estoque, n_maq, corte + _EPS)
            if c is None:
                continue

            e_tabu = _e_tabu(seq_atual, viz, p, q, tabu, it)
            aspirou = False
            if e_tabu and c < melhor_custo - _EPS:
                e_tabu = False  # critério de aspiração por objetivo
                aspirou = True

            if not e_tabu:
                if c < melhor_adm_custo - _EPS:
                    melhor_adm_custo = c
                    melhores_adm = [(mov, viz, p, q, aspirou)]
                elif abs(c - melhor_adm_custo) <= _EPS:
                    melhores_adm.append((mov, viz, p, q, aspirou))
            elif not melhores_adm:
                # reserva para o caso (raro) de todos os vizinhos serem tabu
                if c < melhor_tabu_custo - _EPS:
                    melhor_tabu_custo = c
                    melhores_tabu = [(mov, viz, p, q, False)]
                elif abs(c - melhor_tabu_custo) <= _EPS:
                    melhores_tabu.append((mov, viz, p, q, False))

        if melhores_adm:
            escolhido = rng.choice(melhores_adm)
            custo_novo = melhor_adm_custo
        elif melhores_tabu:
            # todos os vizinhos são tabu e nenhum aspira: toma o menos ruim
            escolhido = rng.choice(melhores_tabu)
            custo_novo = melhor_tabu_custo
            todos_tabu += 1
        else:  # não deveria ocorrer
            parada = 'sem_vizinhos'
            break

        mov, viz, p, q, e_aspirado = escolhido
        if e_aspirado:
            aspirados += 1
        if custo_novo > custo_atual + _EPS:
            pioras += 1

        desc = _descrever(mov, seq_atual, ops)
        # atualiza a lista tabu: toda OP que saiu de sua posição não pode
        # voltar a ela durante `tenure` iterações (um sorteio por iteração)
        expira = it + rng.randint(tenure_min, tenure_max)
        for k in range(p, q + 1):
            if viz[k] != seq_atual[k]:
                tabu[seq_atual[k]][k] = expira

        seq_atual = viz
        custo_atual = custo_novo
        if ao_fim_da_iteracao is not None:
            ao_fim_da_iteracao(it, custo_atual, min(melhor_custo, custo_atual))

        if custo_atual < melhor_custo - _EPS:
            ganho = melhor_custo - custo_atual
            melhor_custo = custo_atual
            melhor_seq = seq_atual.copy()
            iter_melhor = it
            it_sem_melhora = 0
            log.append(
                f"  [Iteração {it:04d}] NOVO MELHOR ({desc}"
                f"{' | ASPIRAÇÃO' if e_aspirado else ''}): R$ {melhor_custo:.2f} (-R$ {ganho:.2f})"
            )
        else:
            it_sem_melhora += 1
            if intervalo_log and it % intervalo_log == 0:
                log.append(
                    f"  [Iteração {it:04d}] Atual: R$ {custo_atual:.2f} ({desc}) | "
                    f"Melhor global: R$ {melhor_custo:.2f} | {it_sem_melhora} it. sem melhora"
                )
            if it_sem_melhora >= max_iter_sem_melhora:
                parada = 'max_iter_sem_melhora'
                break

    # conferência: o custo retornado é recalculado pelo avaliador oficial
    custo_conferido = _avaliar_indices(melhor_seq, inst, c_atraso, c_estoque, n_maq)
    if abs(custo_conferido - melhor_custo) > 1e-4:
        raise AssertionError(
            f"Inconsistência na avaliação incremental: {melhor_custo} vs {custo_conferido}"
        )

    log.append(
        f"\nFim da Busca Tabu ({parada}): Melhor custo = R$ {melhor_custo:.2f} | "
        f"{it} iterações | melhor na iteração {iter_melhor} | "
        f"movimentos de piora aceitos: {pioras} | aspirações: {aspirados} | "
        f"iterações com todos os vizinhos tabu: {todos_tabu} | vizinhos avaliados: {avaliacoes}"
    )
    return {
        'seq': [ops[i] for i in melhor_seq],
        'custo': custo_conferido,
        'custo_inicial': custo_inicial,
        'avaliacoes': avaliacoes,
        'iteracoes': it,
        'iter_melhor': iter_melhor,
        'movs_tabu_aspirados': aspirados,
        'iteracoes_piora': pioras,
        'iteracoes_todos_tabu': todos_tabu,
        'log': log,
        'parada': parada,
    }


def busca_tabu(seq_inicial, dados, matriz_setup, c_atraso, c_estoque, n_maq=4,
               max_iter=None, max_iter_sem_melhora=None, tenure_min=None,
               tenure_max=None, estruturas=None, rng=None):
    """Mesma assinatura de retorno dos outros métodos do projeto:
    (sequência final, custo final, nº de avaliações, log)."""
    r = busca_tabu_detalhada(
        seq_inicial, dados, matriz_setup, c_atraso, c_estoque, n_maq=n_maq,
        max_iter=max_iter, max_iter_sem_melhora=max_iter_sem_melhora,
        tenure_min=tenure_min, tenure_max=tenure_max, estruturas=estruturas, rng=rng,
    )
    return r['seq'], r['custo'], r['avaliacoes'], r['log']
