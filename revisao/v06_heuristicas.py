import re, glob, os, math, random, itertools
from comum import *
H, L = importar_projeto()
print('== RCL: custo inicial dos logs reconstruido a partir das linhas "Escolhida"')
for f in sorted(glob.glob(str(PROJ/'resultados/cenario_*/log_*rcl*.txt'))):
    t = open(f, encoding='utf-8').read(); n = int(re.search(r'cenario_(\d)', f).group(1))
    seq = re.findall(r'Escolhida: (OP\d+)', t); ci = float(re.search(r'Custo Inicial: R\$ ([\d.]+)', t).group(1))
    # verifica tambem a formula do limite RCL em cada passo
    ok_lim = all(abs(float(a)+float(al)*(float(b)-float(a))-float(c)) < 0.01
                 for a, b, c in re.findall(r'C_min=R\$([\d.]+), C_max=R\$([\d.]+), Limite RCL=R\$([\d.]+)', t)
                 for al in [re.search(r'alpha=([\d.]+)', t).group(1)])
    print(f'{os.path.basename(f):48s} log={ci:10.2f} recalculado={simular(seq, ler_csv(n))[0]:10.2f} limite_RCL_ok={ok_lim}')

print('\n== Vizinhancas: tamanho, duplicatas e movimentos nulos (n=8)')
seq = [f'J{i}' for i in range(8)]
for nome, fn in H.OBTER_VIZINHOS.items():
    viz = [tuple(v) for v, _ in fn(seq)]
    print(f'{nome:9s}: gerados={len(viz)} distintos={len(set(viz))} iguais_a_atual={sum(v == tuple(seq) for v in viz)}')
ins = {tuple(v) for v, _ in H.gerar_vizinhos_insercao(seq)}
blo = {tuple(v) for v, _ in H.gerar_vizinhos_bloco(seq)}
swp = {tuple(v) for v, _ in H.gerar_vizinhos_swap(seq)}
print(f'bloco ∩ insercao = {len(blo & ins)} de {len(blo)} ; swap ∩ insercao = {len(swp & ins)} de {len(swp)}')

print('\n== VND termina em otimo local das 3 vizinhancas? (cenarios 1-3, 5 partidas aleatorias cada)')
random.seed(7)
for n in [1, 2, 3]:
    dados = L.carrega_cenario(f'cenario_{n}.csv'); ok = True
    for _ in range(5):
        s0 = [x['op'] for x in dados]; random.shuffle(s0)
        s, c, _, _ = H.vnd(s0, dados, SETUP, CA, CE, 4)
        for fn in H.OBTER_VIZINHOS.values():
            if min(simular(v, ler_csv(n))[0] for v, _ in fn(s)) < c - 1e-6: ok = False
    print(f'cenario {n}: otimo local em insercao+swap+bloco = {ok}')

print('\n== SA: numero de ciclos/iteracoes')
for T0 in [500, 999, 1000, 1690.7, 6097.4, 26092.4]:
    Tf = max(1.0, T0*0.001); T = T0; c = 0
    while T > Tf: c += 1; T *= 0.95
    print(f'T0={T0:9.1f} Tf={Tf:7.3f} ciclos={c} iteracoes={c*50}')
print('formula: ceil(ln(1000)/ln(1/0.95)) =', math.ceil(math.log(1000)/math.log(1/0.95)), '-> x50 =', 50*math.ceil(math.log(1000)/math.log(1/0.95)))

print('\n== SA: taxa real de aceitacao de pioras na temperatura T0 calibrada (cenario 4, EDD)')
dados = L.carrega_cenario('cenario_4.csv'); inst = H._compilar_instancia(dados, SETUP, 4)
s, _ = H.construtiva_edd_setup(dados, SETUP, 5.0); si = [inst['op_to_idx'][o] for o in s]; c0 = H._avaliar_indices(si, inst, CA, CE, 4)
random.seed(11); taxas = []; nulos = 0; tot = 0
for rep in range(20):
    T0 = H._calibrar_temperatura_inicial(si, c0, inst, CA, CE, 4, ['insercao', 'swap', 'bloco'])
    ac = []; 
    for _ in range(300):
        v, _ = H._gerar_vizinho_aleatorio_idx(si, ['insercao', 'swap', 'bloco']); d = H._avaliar_indices(v, inst, CA, CE, 4) - c0
        tot += 1; nulos += (v == si)
        if d > 1e-6: ac.append(math.exp(-d/T0))
    taxas.append(sum(ac)/len(ac))
print(f'aceitacao media esperada de pioras em T0: {100*sum(taxas)/len(taxas):.1f}% (min {100*min(taxas):.1f}%, max {100*max(taxas):.1f}%) alvo=45%')
print(f'movimentos nulos (vizinho identico) gerados: {nulos}/{tot} = {100*nulos/tot:.1f}% (contados como "piora aceita" no codigo)')

print('\n== Reprodutibilidade: GRASP/SA sem semente (2 execucoes seguidas, cenario 2, SA)')
dados = L.carrega_cenario('cenario_2.csv')
s, _ = H.construtiva_edd_setup(dados, SETUP, 5.0)
r = [H.simulated_annealing(s, dados, SETUP, CA, CE, 4)[1:3] for _ in range(2)]
print('SA cenario 2, duas execucoes:', r)
r = [H.construtiva_parcialmente_gulosa(dados, SETUP, CA, CE, 4, 0.3)[0] for _ in range(3)]
print('RCL a=0.3, tres construcoes distintas?', len({tuple(x) for x in r}) > 1)
