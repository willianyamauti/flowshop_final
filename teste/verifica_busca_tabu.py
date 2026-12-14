# =============================================================================
# verifica_busca_tabu.py
# Bateria de verificações da Busca Tabu (arquivo novo, só leitura do resto).
#
#  V1. Avaliação incremental == avaliador oficial (_avaliar_indices) para
#      TODOS os movimentos de sequências aleatórias dos 5 cenários.
#  V2. O conjunto de vizinhos da Busca Tabu é exatamente o conjunto de vizinhos
#      gerado por gerar_vizinhos_insercao/swap/bloco de heuristicas.py
#      (a Busca Tabu só remove duplicatas, não perde nenhum vizinho).
#  V3. Implementação de REFERÊNCIA (ingênua, sem prefixos e sem cortes) da
#      mesma Busca Tabu: com a mesma semente, a trajetória (custo a cada
#      iteração) e a solução final têm de ser idênticas às da versão rápida.
#      Também confere, a cada iteração, a regra tabu + aspiração.
#  V4. Solução final é permutação válida e o custo bate com avaliar_sequencia.
#  V5. Cenário 1 (8 OPs): ótimo por força bruta (8! = 40.320) e verificação de
#      que a Busca Tabu o encontra.
#
# Uso:  python verifica_busca_tabu.py
# =============================================================================
import itertools
import math
import random
import sys
import time

import _compat_gurobi  # noqa: F401
from leitor_dados import carrega_cenario
from heuristicas import (
    _compilar_instancia, _avaliar_indices, avaliar_sequencia,
    gerar_vizinhos_insercao, gerar_vizinhos_swap, gerar_vizinhos_bloco,
    construtiva_edd_setup,
)
import busca_tabu as bt

C_ATRASO, C_ESTOQUE, N_MAQ = 600.0, 180.0, 4
MATRIZ_SETUP = {
    'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0},
    'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5},
    'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0},
}
EPS = 1e-6
falhas = []


def ok(cond, msg):
    print(("  [OK]   " if cond else "  [FALHA] ") + msg)
    if not cond:
        falhas.append(msg)


# -----------------------------------------------------------------------------
def v1_v2():
    print("\nV1/V2 - avaliação incremental e cobertura das vizinhanças")
    rng = random.Random(2026)
    for c in range(1, 6):
        dados = carrega_cenario(f"cenario_{c}.csv")
        inst = _compilar_instancia(dados, MATRIZ_SETUP, N_MAQ)
        ops = inst['ops']
        n = len(ops)
        movs = bt._movimentos(n, ['insercao', 'swap', 'bloco'])
        n_test, max_err = 0, 0.0
        for _ in range(5):
            seq = list(range(n))
            rng.shuffle(seq)
            est, cus = bt._prefixos(seq, inst, C_ATRASO, C_ESTOQUE, N_MAQ)
            ok_pref = abs(cus[-1] - _avaliar_indices(seq, inst, C_ATRASO, C_ESTOQUE, N_MAQ)) < 1e-6
            if not ok_pref:
                falhas.append(f"prefixo cenário {c}")
            for mov in movs:
                viz, p, q = bt._aplicar(seq, mov)
                assert viz[q + 1:] == seq[q + 1:], "sufixo alterado depois de q"
                assert viz[:p] == seq[:p], "prefixo alterado antes de p"
                inc = bt._avaliar_a_partir_de(viz, p, est, cus, inst, C_ATRASO, C_ESTOQUE, N_MAQ, math.inf)
                ref = _avaliar_indices(viz, inst, C_ATRASO, C_ESTOQUE, N_MAQ)
                max_err = max(max_err, abs(inc - ref))
                n_test += 1
            # V2: conjunto de vizinhos
            seq_ops = [ops[i] for i in seq]
            orig = set()
            for g in (gerar_vizinhos_insercao, gerar_vizinhos_swap, gerar_vizinhos_bloco):
                for v, _d in g(seq_ops):
                    if v != seq_ops:
                        orig.add(tuple(v))
            novo = set()
            for mov in movs:
                v, _, _ = bt._aplicar(seq, mov)
                if v != seq:
                    novo.add(tuple(ops[i] for i in v))
        ok(max_err < 1e-6, f"Cenário {c} (n={n}): {n_test} vizinhos, erro máx. incremental = {max_err:.2e}")
        ok(orig == novo, f"Cenário {c}: vizinhos distintos BT = {len(novo)} | originais (sem duplicatas) = {len(orig)} | "
                         f"movimentos BT = {len(movs)} vs. listas originais = "
                         f"{len(gerar_vizinhos_insercao(seq_ops)) + len(gerar_vizinhos_swap(seq_ops)) + len(gerar_vizinhos_bloco(seq_ops))}")


# -----------------------------------------------------------------------------
def busca_tabu_referencia(seq_inicial, dados, max_iter, max_sem, tmin, tmax, seed):
    """Versão ingênua, escrita de forma independente: avalia TODOS os vizinhos
    por completo com o avaliador oficial e aplica as mesmas regras."""
    rng = random.Random(seed)
    inst = _compilar_instancia(dados, MATRIZ_SETUP, N_MAQ)
    o2i = inst['op_to_idx']
    seq = [o2i[o] for o in seq_inicial]
    n = len(seq)
    custo = _avaliar_indices(seq, inst, C_ATRASO, C_ESTOQUE, N_MAQ)
    best, best_seq = custo, seq.copy()
    movs = bt._movimentos(n, ['insercao', 'swap', 'bloco'])
    tabu = {}
    traj = []
    sem = 0
    it = 0
    violacoes = 0
    while it < max_iter:
        it += 1
        cands = []
        for mov in movs:
            viz, _p, _q = bt._aplicar(seq, mov)
            c = _avaliar_indices(viz, inst, C_ATRASO, C_ESTOQUE, N_MAQ)
            # tabu: alguma OP que mudou de posição cai em (OP, posição) proibido
            e_tabu = any(viz[k] != seq[k] and tabu.get((viz[k], k), -1) >= it for k in range(n))
            cands.append((c, e_tabu, viz))
        adm = [x for x in cands if (not x[1]) or x[0] < best - EPS]
        pool = adm if adm else cands
        cmin = min(x[0] for x in pool)
        empate = [x for x in pool if abs(x[0] - cmin) <= EPS]
        c, e_tabu, viz = rng.choice(empate)
        if e_tabu and not (c < best - EPS) and adm:
            violacoes += 1
        expira = it + rng.randint(tmin, tmax)
        for k in range(n):
            if viz[k] != seq[k]:
                tabu[(seq[k], k)] = expira
        seq, custo = viz, c
        traj.append(round(custo, 4))
        if custo < best - EPS:
            best, best_seq, sem = custo, seq.copy(), 0
        else:
            sem += 1
            if sem >= max_sem:
                break
    return best, [inst['ops'][i] for i in best_seq], traj, violacoes


def v3_v4():
    print("\nV3/V4 - Busca Tabu rápida x referência ingênua (mesma semente)")
    for c, max_iter in ((1, 120), (2, 150), (3, 120), (5, 60), (4, 40)):
        dados = carrega_cenario(f"cenario_{c}.csv")
        seq0, _ = construtiva_edd_setup(dados, MATRIZ_SETUP, peso_setup=5.0)
        n = len(seq0)
        par = bt.parametros_padrao(n)
        for seed in (1, 7):
            # versão rápida com gerador próprio e registro da trajetória
            rng = random.Random(seed)
            traj_rapida = []
            # reexecuta capturando a trajetória através do log de cada iteração:
            r = _rapida_com_trajetoria(seq0, dados, max_iter, par, rng, traj_rapida)
            best_ref, seq_ref, traj_ref, viol = busca_tabu_referencia(
                seq0, dados, max_iter, par['max_iter_sem_melhora'],
                par['tenure_min'], par['tenure_max'], seed)
            ok(traj_rapida == traj_ref and abs(r['custo'] - best_ref) < 1e-6 and r['seq'] == seq_ref,
               f"Cenário {c}, semente {seed}: {len(traj_ref)} iterações idênticas | "
               f"melhor rápida R$ {r['custo']:.2f} = referência R$ {best_ref:.2f}")
            ok(viol == 0, f"Cenário {c}, semente {seed}: nenhum movimento tabu escolhido sem aspiração")
            ok(sorted(r['seq']) == sorted(x['op'] for x in dados), "  solução é permutação válida")
            ok(abs(avaliar_sequencia(r['seq'], dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ) - r['custo']) < 1e-6,
               "  custo confere com avaliar_sequencia()")


def _rapida_com_trajetoria(seq0, dados, max_iter, par, rng, traj):
    """Roda a versão rápida guardando o custo corrente ao fim de cada iteração."""
    return bt.busca_tabu_detalhada(
        seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ,
        max_iter=max_iter, max_iter_sem_melhora=par['max_iter_sem_melhora'],
        tenure_min=par['tenure_min'], tenure_max=par['tenure_max'], rng=rng,
        intervalo_log=0,
        ao_fim_da_iteracao=lambda it, c, b: traj.append(round(c, 4)))


def v5():
    print("\nV5 - Cenário 1: força bruta (8! permutações) x Busca Tabu")
    dados = carrega_cenario("cenario_1.csv")
    inst = _compilar_instancia(dados, MATRIZ_SETUP, N_MAQ)
    n = len(dados)
    t0 = time.perf_counter()
    otimo = min(_avaliar_indices(list(p), inst, C_ATRASO, C_ESTOQUE, N_MAQ)
                for p in itertools.permutations(range(n)))
    print(f"  ótimo por enumeração completa = R$ {otimo:.2f} ({time.perf_counter() - t0:.1f}s)")
    acertos = 0
    for seed in range(1, 11):
        random.seed(seed)
        seq0, _ = construtiva_edd_setup(dados, MATRIZ_SETUP, 5.0)
        _s, c, _a, _l = bt.busca_tabu(seq0, dados, MATRIZ_SETUP, C_ATRASO, C_ESTOQUE, N_MAQ)
        acertos += abs(c - otimo) < 1e-6
    ok(abs(otimo - 7920.0) < 1e-6, "ótimo da força bruta coincide com o B&B registrado no log (R$ 7.920,00)")
    ok(acertos == 10, f"Busca Tabu atingiu o ótimo em {acertos}/10 sementes")


if __name__ == "__main__":
    t = time.perf_counter()
    v1_v2()
    v3_v4()
    v5()
    print(f"\nTempo total: {time.perf_counter() - t:.1f}s")
    if falhas:
        print(f"\n{len(falhas)} FALHA(S):")
        for f in falhas:
            print("  -", f)
        sys.exit(1)
    print("\nTODAS AS VERIFICAÇÕES PASSARAM.")
