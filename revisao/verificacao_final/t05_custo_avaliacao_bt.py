"""Quanto 'vale' uma avaliacao contada pela BT? (avaliacoes com corte/prefixo sao parciais)"""
import sys, random; sys.dont_write_bytecode = True; sys.path.insert(0, '/home/claude/projeto/teste')
import busca_tabu as bt
from leitor_dados import carrega_cenario
from heuristicas import construtiva_edd_setup
S = {'F1': {'F1': 0.0, 'F2': 2.0, 'F3': 3.0}, 'F2': {'F1': 3.5, 'F2': 0.0, 'F3': 1.5}, 'F3': {'F1': 4.0, 'F2': 2.5, 'F3': 0.0}}
orig = bt._avaliar_a_partir_de; cont = {'pos': 0, 'n': 0}
def wrap(viz, p, *a):
    r = orig(viz, p, *a); cont['n'] += 1
    # posicoes efetivamente simuladas: ate o fim ou ate o corte
    c = a[-1]; est, cus, inst, ca, ce, nm = a[0], a[1], a[2], a[3], a[4], a[5]
    k = p; custo = cus[p]
    cont['pos'] += (len(viz) - p) if r is not None else max(1, len(viz) - p)  # limite superior se cortado
    return r
for c in [3, 4, 5]:
    dados = carrega_cenario(f'cenario_{c}.csv'); n = len(dados); random.seed(1)
    s0, _ = construtiva_edd_setup(dados, S, 5.0)
    cont.update(pos=0, n=0); bt._avaliar_a_partir_de = wrap
    r = bt.busca_tabu_detalhada(s0, dados, S, 600.0, 180.0, 4, intervalo_log=0)
    bt._avaliar_a_partir_de = orig
    print(f'C{c}: avaliacoes contadas={r["avaliacoes"]}; posicoes simuladas (limite sup.)={cont["pos"]} = {cont["pos"]/n:.0f} avaliacoes completas equivalentes ({100*cont["pos"]/n/r["avaliacoes"]:.0f}% do contado)')
