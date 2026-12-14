import re, glob, os
from comum import *
H, L = importar_projeto()
logs = {}
for f in glob.glob(str(PROJ/'resultados/cenario_*/log_*.txt')):
    t = open(f, encoding='utf-8').read(); n = int(re.search(r'cenario_(\d)', f).group(1))
    g = lambda r: float(re.search(r, t).group(1))
    logs[(n, os.path.basename(f).split(f'cenario{n}_')[1][:-4])] = dict(ci=g(r'Custo Inicial: R\$ ([\d.]+)'), cf=g(r'Custo Final: R\$ ([\d.]+)'),
        red=g(r'Redução %: ([\d.]+)'), t=g(r'Tempo Execução: ([\d.]+)'), it=int(g(r'Iterações: (\d+)')), seq=re.search(r'Sequência: (.*)', t).group(1).split(' -> '))
OT = {n: logs[(n, 'edd_bnb_exato')]['cf'] for n in range(1, 6)}
cfgs = ['edd_bnb_exato', 'rcl_a0.3_grasp_a0.3_it100', 'rcl_a0.7_grasp_a0.7_it100', 'edd_simulated_annealing', 'rcl_a0.3_simulated_annealing']
print(f'{"config":32s} {"custo_med":>10s} {"RPDmed":>7s} {"RPDmax":>7s} {"otimos":>6s} {"t_med":>8s} {"t_tot":>9s} {"nos/aval tot":>12s}')
for c in cfgs:
    cs = [logs[(n, c)]['cf'] for n in range(1, 6)]; rp = [100*(logs[(n, c)]['cf']-OT[n])/OT[n] for n in range(1, 6)]
    ts = [logs[(n, c)]['t'] for n in range(1, 6)]
    print(f'{c:32s} {sum(cs)/5:10.2f} {sum(rp)/5:7.2f} {max(rp):7.2f} {sum(r < 1e-9 for r in rp):6d} {sum(ts)/5:8.2f} {sum(ts):9.2f} {sum(logs[(n,c)]["it"] for n in range(1,6)):12d}')
print('\nReducao % dos logs vs (ci-cf)/ci:', all(abs(100*(v['ci']-v['cf'])/v['ci']-v['red']) < 0.006 for v in logs.values()))
print('\nRazao tempo B&B / GRASP(a=0.3) por cenario:', [round(logs[(n, cfgs[0])]['t']/logs[(n, cfgs[1])]['t'], 3) for n in range(1, 6)])
print('Razao total:', round(sum(logs[(n, cfgs[0])]['t'] for n in range(1, 6))/sum(logs[(n, cfgs[1])]['t'] for n in range(1, 6)), 2))
print('Nos/s do B&B por cenario:', [round(logs[(n, cfgs[0])]['it']/logs[(n, cfgs[0])]['t']) for n in range(1, 6)])
print('Reducao do warm start VND (EDD->VND) C4: ', round(100*(151110-45090)/151110, 2), '%')
print('Avaliacoes GRASP a=0.3 / SA por cenario:', [round(logs[(n, cfgs[1])]['it']/6750, 1) for n in range(1, 6)])
print('\nSequencias finais do SA sao otimos locais do VND?')
for n in [3, 4, 5]:
    dados = L.carrega_cenario(f'cenario_{n}.csv')
    for c in cfgs[3:]:
        s = logs[(n, c)]['seq']; _, cv, _, _ = H.vnd(s, dados, SETUP, CA, CE, 4)
        print(f'  C{n} {c:30s} SA={logs[(n,c)]["cf"]:.0f} -> VND={cv:.0f}' + ('  (NAO era otimo local)' if cv < logs[(n,c)]['cf']-1e-6 else '  (ja era otimo local)'))
