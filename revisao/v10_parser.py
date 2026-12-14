from pathlib import Path
from comum import *
H, L = importar_projeto()
d = Path('/home/claude/revisao/csv_teste')
casos = {
 'cenario_91.csv': '﻿op_id,familia,p_m1,p_m2,p_m3,p_m4,horario_entrega\nOP01,F1,2.0,1.5,2.5,1.0,22\n',
 'cenario_92.csv': 'op;familia;p1;p2;p3;p4;d\nOP01;F1;2,5;1,5;2,5;1,0;22\n',
 'cenario_93.csv': 'OP01,F1,2.0,1.5,2.5,1.0,22,EXTRA\n',            # coluna extra
 'cenario_94.csv': 'OP01,F1,2.0,1.5,2.5,22\n',                       # coluna faltando (3 maquinas)
 'cenario_95.csv': 'OP01,F1,2.0,1.5,2.5,1.0,22\nOP01,F2,1.0,1.0,1.0,1.0,30\n',  # OP duplicada
 'cenario_96.csv': 'OP01,F4,2.0,1.5,2.5,1.0,22\n',                   # familia fora da matriz
 'cenario_97.csv': 'OP01,F1,2.0,-1.5,2.5,1.0,22\n',                  # tempo negativo
}
for nome, txt in casos.items():
    (d/nome).write_text(txt, encoding='utf-8')
    try:
        r = L.carrega_cenario(nome, caminho_base=d); print(f'{nome}: OK -> {r}')
        try: H._CACHE_INSTANCIAS.clear(); H.avaliar_sequencia([x["op"] for x in r], r, SETUP, CA, CE, 4)
        except Exception as e: print(f'    avaliacao falha: {type(e).__name__}: {e}')
    except Exception as e:
        print(f'{nome}: ERRO {type(e).__name__}: {e}')
