"""Testa diretamente a admissibilidade de LB_indiv e LB_cap (reimplementados linha a linha
do codigo, heuristicas.py L895-929) contra o custo minimo real de completar o prefixo."""
import random, math, itertools
from comum import *
from v02_bnb import gera, forca_bruta, para_dados
H, L = importar_projeto()

def estado(prefixo, ops, setup):
    prevC=None; prevf=None; acc=0.0
    for j in prefixo:
        o=ops[j]; s=0.0 if prevf is None else setup[prevf][o['fam']]; C=[0.0]*4
        for m in range(4):
            a=0.0 if prevf is None else prevC[m]+s; b=0.0 if m==0 else C[m-1]; C[m]=max(a,b)+o['p'][m]
        Lt=C[3]-o['d']; acc+=CA*max(0,Lt)+CE*max(0,-Lt); prevC, prevf=C, o['fam']
    return prevC, prevf, acc

def lbs(prefixo, ops, setup):
    """Copia fiel da logica do codigo (lb_indiv e lb_cap)."""
    C, f, acc = estado(prefixo, ops, setup)
    c = C if C else [0.0]*4
    ordem = sorted([j for j in ops if j not in prefixo], key=lambda j: ops[j]['d'])
    lbi=0.0; p3=[]; dd=[]
    for j in ordem:
        pj=ops[j]['p']; dj=ops[j]['d']; p3.append(pj[3]); dd.append(dj)
        if f is None:
            e0=pj[0]; e1=e0+pj[1]; e2=e1+pj[2]; e3=e2+pj[3]
        else:
            s=setup[f][ops[j]['fam']]
            e0=c[0]+s+pj[0]; e1=max(e0,c[1]+s)+pj[1]; e2=max(e1,c[2]+s)+pj[2]; e3=max(e2,c[3]+s)+pj[3]
        if e3>dj: lbi+=CA*(e3-dj)
    p3.sort(); t=c[3]; lbc=0.0
    for pm,dj in zip(p3,dd):
        t+=pm
        if t>dj: lbc+=CA*(t-dj)
    return acc, lbi, lbc

def resto_otimo(prefixo, ops, setup):
    C, f, acc = estado(prefixo, ops, setup)
    resto=[j for j in ops if j not in prefixo]; best=math.inf
    for perm in itertools.permutations(resto):
        best=min(best, simular(list(prefixo)+list(perm), ops, setup)[0]-acc)
    return best

def testa(setup, rotulo, ninst=25, n=7, seed=1):
    rng=random.Random(seed); viol_i=viol_c=tot=0; pior_i=0
    for _ in range(ninst):
        ops=gera(n, rng, setup); ids=list(ops)
        for k in range(0, n-1):
            for _ in range(3):
                pref=rng.sample(ids, k)
                acc, lbi, lbc = lbs(pref, ops, setup); r=resto_otimo(pref, ops, setup); tot+=1
                if lbi > r+1e-6: viol_i+=1; pior_i=max(pior_i, lbi-r)
                if lbc > r+1e-6: viol_c+=1
    print(f'[{rotulo}] nos testados={tot} | violacoes LB_indiv={viol_i} (maior excesso R$ {pior_i:.2f}) | violacoes LB_cap={viol_c}')

if __name__=='__main__':
    # desigualdade triangular na matriz original
    F=['F1','F2','F3']; viol=[(a,b,c) for a in F for b in F for c in F if SETUP[a][c] > SETUP[a][b]+SETUP[b][c]+1e-9]
    print('Violacoes da desigualdade triangular s(a,c) <= s(a,b)+s(b,c) na matriz do projeto:', viol)
    folga=min(SETUP[a][b]+SETUP[b][c]-SETUP[a][c] for a in F for b in F for c in F if len({a,b,c})==3)
    print('Folga minima (a,b,c distintos):', folga)
    testa(SETUP, 'matriz original', ninst=25, n=7)
    # matriz que VIOLA a triangular (contra-exemplo didatico)
    RUIM={'F1':{'F1':0.0,'F2':0.5,'F3':6.0},'F2':{'F1':3.5,'F2':0.0,'F3':0.5},'F3':{'F1':4.0,'F2':2.5,'F3':0.0}}
    testa(RUIM, 'matriz NAO triangular F1->F3=6 > F1->F2->F3=1', ninst=25, n=7, seed=2)
    # efeito ponta-a-ponta no B&B com matriz nao triangular
    rng=random.Random(3); erros=0; N=25
    for _ in range(N):
        ops=gera(7, rng, RUIM); bf=forca_bruta(ops, RUIM)
        H._CACHE_INSTANCIAS.clear()
        _, cb, _, _ = H.resolver_flowshop_bnb(para_dados(ops), RUIM, CA, CE, 4, time_limit=30, mostrar_progresso=False)
        if cb > bf[0]+1e-6: erros+=1
    print(f'B&B com matriz nao triangular: {erros}/{N} instancias com custo > otimo da forca bruta')
