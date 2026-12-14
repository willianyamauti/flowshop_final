"""OX e PMX escritos do zero pelo revisor (definicoes de livro) x algoritmo_genetico.py."""
import sys, random; sys.dont_write_bytecode = True; sys.path.insert(0, '/home/claude/projeto/teste')
import algoritmo_genetico as ag

def meu_ox(p1, p2, a, b):
    # segmento [a,b) de p1; demais posicoes, a partir de b (circular), recebem os genes de p2
    # lidos a partir de b (circular), pulando os do segmento
    n = len(p1); seg = p1[a:b]
    resto = [p2[(b+k) % n] for k in range(n) if p2[(b+k) % n] not in seg]
    filho = [None]*n; filho[a:b] = seg
    posicoes = [(b+k) % n for k in range(n - (b-a))]
    for pos, g in zip(posicoes, resto): filho[pos] = g
    return filho

def meu_pmx(p1, p2, a, b):
    # definicao por mapeamento: filho = p2 com o segmento de p1; conflitos fora do segmento
    # resolvidos pela cadeia de mapeamento p1[i] -> p2[i] dentro do segmento
    n = len(p1); filho = p2[:]; filho[a:b] = p1[a:b]
    mapa = {p1[i]: p2[i] for i in range(a, b)}
    for i in list(range(0, a)) + list(range(b, n)):
        g = p2[i]
        while g in mapa: g = mapa[g]
        filho[i] = g
    return filho

rng = random.Random(2026); dif_ox = dif_pmx = 0; N = 50000
for _ in range(N):
    n = rng.randint(2, 25); p1 = list(range(n)); p2 = p1[:]; rng.shuffle(p1); rng.shuffle(p2)
    a = rng.randrange(n); b = rng.randrange(n)
    if a > b: a, b = b, a
    b += 1
    dif_ox += ag.cruzamento_ox(p1, p2, a, b) != meu_ox(p1, p2, a, b)
    dif_pmx += ag.cruzamento_pmx(p1, p2, a, b) != meu_pmx(p1, p2, a, b)
print(f'{N} casos aleatorios (n=2..25): OX divergencias={dif_ox}  PMX divergencias={dif_pmx}')
print('Eiben&Smith OX :', meu_ox([1,2,3,4,5,6,7,8,9],[9,3,7,8,2,6,5,1,4],3,7), ' PMX:', meu_pmx([1,2,3,4,5,6,7,8,9],[9,3,7,8,2,6,5,1,4],3,7))
# mutacao: distribuicao de (i,j) uniforme sobre pares i!=j? -> vizinho e sempre diferente?
r = random.Random(5); iguais = 0; viz = {}
for _ in range(60000):
    x = list(range(6)); y = ag.mutacao_insercao(x, r); iguais += (x == y); viz[tuple(y)] = viz.get(tuple(y), 0)+1
print(f'mutacao: resultado igual ao original {iguais}/60000; vizinhos distintos alcancados={len(viz)} (n=6: 25 distintos esperados); '
      f'freq min/max={min(viz.values())}/{max(viz.values())} (adjacentes tem prob. dobrada: 2 pares (i,j) geram o mesmo vizinho)')
