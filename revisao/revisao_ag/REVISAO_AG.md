# Revisão Independente — Algoritmo Genético (PRO640)

Data: 13/12/2026. Só fiz leituras em `/home/claude/projeto`, `/home/claude/projeto_antes_ag` e `/home/claude/original_intocado`. Os scripts estão em `/home/claude/revisao_ag`:

| Script | O que verifica |
|---|---|
| `a01_operadores.py` | OX e PMX escritos do zero × os do projeto; distribuição da mutação |
| `a02_comportamento.py` | Instrumentação do AG: avaliações, tamanho da população, clones, `rng`, n pequeno |
| `a03_experimentos.py` | Arquivos combinados, pareamento RCL, reprodução de linhas, limite de tempo |
| `a04_estatistica8.py` | Recálculo de KW, Dunn-Holm, Fisher e Wilcoxon com 8 métodos; 6 × 8 métodos |

Cada script levou menos de 1 min de CPU.

Legenda de severidade: **CRÍTICO**, **IMPORTANTE**, **MENOR**, **OK**.

## Resumo

Não há achado crítico. O AG está correto, os experimentos se reproduzem (exceto o modo com limite de tempo, como era de se esperar) e as análises com 8 métodos conferem.

Os pontos que merecem atenção:
1. A explicação das 10 decisões perdidas no experimento de tempo igual põe o peso no lugar errado (achado 5.2).
2. O AG reavalia cerca de 17% de indivíduos repetidos.
3. Há viés de ajuste no piloto, que usou as mesmas instâncias do experimento.
4. O docstring do piloto não bate com o código.

---

## 1. `algoritmo_genetico.py`

**1.1 OK — OX e PMX.**
- Escrevi os dois operadores do zero pelas definições de livro. No OX, preencho a partir de b, de forma circular, com os genes de p2 lidos a partir de b. No PMX, uso a cadeia de mapeamento p1[i] → p2[i] dentro do segmento.
- Em **50.000 casos aleatórios (n de 2 a 25) não houve nenhuma divergência**, nem no OX nem no PMX.
- Os dois reproduzem o exemplo de Eiben & Smith.

**1.2 OK — mutação por inserção.**
- Nunca devolve o próprio indivíduo (0 casos em 60.000).
- Com n = 6, alcança os 25 vizinhos distintos esperados.
- Os movimentos entre posições adjacentes têm o dobro da probabilidade, porque dois pares (i, j) geram o mesmo vizinho. É um viés comum e inofensivo.

**1.3 OK — torneio, elitismo, seleção e contagem de avaliações** (`a02`).
- **Torneio:** binário, com reposição; pode sortear o mesmo indivíduo duas vezes, o que é aceitável.
- **Elitismo:** os 2 melhores da geração anterior entram sem reavaliação.
- **Seleção:** usa a população e os custos **antigos**. `nova` é uma lista separada, então a seleção não é contaminada pelos filhos da geração em curso.
- **População:** ficou fixa em 100 em todas as gerações.
- **Avaliações retornadas** = 14.800 em 150 gerações. Isso é igual à fórmula P + g·(P − 2) e igual à contagem feita por um wrapper sobre `_avaliar_indices`.
- **Custos guardados:** conferidos contra o avaliador oficial.
- **Custo final:** é reconferido no fim (L281).

**1.4 OK, com uma observação — rejeição de clones.**
- Só compara com a **nova** população. Um filho sem cruzamento (10% dos casos) é cópia de um pai e só é mutado à força se aquele pai já estiver em `nova`, o que acontece sobretudo com cópias da elite.
- Isso não gera descarte relevante: 0 clones descartados nos cenários C3 e C4.
- Também não há viés de seleção. O efeito é um pequeno aumento da taxa efetiva de mutação nos filhos da elite.

**1.5 MENOR — reavaliação de indivíduos repetidos.**
- **17–18% dos filhos são idênticos a um indivíduo da geração anterior** e são avaliados de novo (C3: 2.621 de 14.602; C4: 2.485 de 14.602).
- O resultado não muda, mas cerca de 1/6 do orçamento é desperdiçado. No experimento de tempo igual isso prejudica um pouco o AG, e o "nº de avaliações" fica inflado.
- Correção, em código novo: usar um cache de custos (dicionário tupla → custo) ou declarar a limitação.

**1.6 MENOR — o parâmetro `rng` não controla toda a aleatoriedade.**
- Os 25% de indivíduos RCL usam `construtiva_parcialmente_gulosa`, que sorteia com o `random` **global**.
- Com `rng = Random(42)` e estados globais diferentes, os resultados mudaram (`a02`).
- Nos experimentos, `rng = None` e o gerador global é semeado, então tudo é reprodutível.
- Correção: documentar ou semear o gerador global a partir de `rng`.

**1.7 OK — população inicial, parada e `tempo_limite`.**
- A população é composta pela semente, mais `round(0,25 × 99) = 25` RCL distintas, mais permutações aleatórias distintas. O caso n pequeno está tratado (com n = 3, a população fica em 3! = 6).
- O tempo é contado desde a chamada e, portanto, inclui a população inicial.
- No experimento, `experimento_estatistico_ag.py` desconta também a construtiva (`resto = limite − tempo da construtiva`).
- Excesso medido sobre T: mediana de 0,06–0,18% e máximo de cerca de 0,3 ms, porque a verificação ocorre no início de cada geração.
- Detalhe: se faltarem candidatos (`tentativas` esgotadas), a população encolheria de forma permanente. Na prática não acontece.

**1.8 OK.** `verifica_algoritmo_genetico.py` (G1–G6) passa inteiro em 17,9 s.

## 2. Piloto

**2.1 OK — o processo de escolha é razoável.**

Rodada 1 (P ∈ {50, 100} × pm ∈ {0,3; 0,8} × {OX, PMX}, 30 execuções por configuração):

| Cruzamento | RPD médio | Acerto do ótimo |
|---|---:|---:|
| OX | 9,2–9,4% | 0–3% |
| PMX | 1,3–4,8% | 17–60% |

Rodada 2 (PMX, P ∈ {100, 200} × pm ∈ {0,1; 0,3}):

| Configuração | Acerto | RPD médio | Tempo |
|---|---:|---:|---:|
| P = 100, pm = 0,3 e pm = 0,1 | 60% | 1,29% e 1,27% | 1,7 s |
| P = 200, pm = 0,3 | 70% | 0,90% | 3,5 s |

- A escolha de P = 100 com pm = 0,3 está bem justificada como compromisso entre qualidade e tempo, e está registrada em `parametros_padrao`.
- A configuração P100/pm0,3 repetida na rodada 2 deu exatamente os mesmos custos da rodada 1, o que confirma a reprodutibilidade.
- Observação: pm = 0,1 e pm = 0,3 empataram. A escolha entre os dois foi arbitrária e deve ser apresentada assim.

**2.2 IMPORTANTE (o mesmo da BT) — viés de ajuste.**
- O piloto usou os cenários 3–5, os mesmos do experimento, embora com sementes diferentes (101–105).
- O AG fica com os parâmetros que melhor funcionam nessas instâncias, enquanto GRASP e SA não foram reajustados.
- A configuração mais forte (P = 200) foi descartada por custo, o que **desfavorece** o AG no experimento principal. Sem limite de tempo, o AG com P = 200 provavelmente teria acerto maior.
- Correção: declarar nas limitações, nos dois sentidos.

**2.3 MENOR — docstring desatualizado.** O cabeçalho de `piloto_algoritmo_genetico.py` promete "as 2 regras de parada curtas (40n / 10n) para a melhor combinação". Elas não existem no código nem nos CSVs, que têm só configurações `_longa`. Também não menciona a rodada 2. Correção: atualizar o docstring.

## 3. Experimentos

**3.1 OK — pareamento.** O `custo_inicial` de AG_RCL é igual ao de SA_RCL em **150 de 150** pares: mesma semente global e mesma RCL antes do AG.

**3.2 OK — arquivos combinados.**
- `com_ag/replicacoes.csv`: as 900 linhas antigas são idênticas às originais nas colunas originais.
- `orcamento_igual/com_ag/replicacoes.csv`: as 540 linhas antigas também são idênticas.
- As partes do AG são idênticas às de `replicacoes_ag.csv` (comparação por valor; só muda a formatação, de int para float).
- O modo principal tem 300 execuções, todas encerradas por `max_ger_sem_melhora`.

**3.3 OK — reprodutibilidade do modo principal.** Reexecutei 5 linhas sorteadas (C1 EDD s29 e s26; C2 RCL s4; C3 RCL s16; C5 RCL s30). Custo, sequência, avaliações e número de gerações foram **idênticos**.

**3.4 MENOR — o modo com limite de tempo não é reprodutível, como esperado.**
- Reexecutei 3 linhas duas vezes cada. O número de gerações variou (por exemplo, 773 → 748 → 706).
- O custo final repetiu em 5 de 6 reexecuções. A exceção foi C5 EDD s23: 47.310 no CSV e em uma reexecução, 47.010 na outra.
- Correção: dizer no relatório que os resultados com tempo limitado dependem da carga da máquina e só são reprodutíveis em distribuição, não linha a linha. Se for preciso exatidão, usar um orçamento por número de avaliações.

**3.5 MENOR — natureza diferente do limite.**
- No experimento de tempo igual, o AG recebe um **limite rígido** T (para em T + 0,2%).
- GRASP e SA receberam **parâmetros calibrados** para durar cerca de T, e seus tempos variam em torno disso.
- A BT roda sem limite (circularidade já apontada antes).
- Correção: mencionar a diferença de desenho.

## 4. `analise_estatistica_com_ag.py`

**4.1 OK — o monkeypatch funciona.**
- As funções de `analise_estatistica.py` leem `METODOS`, `ROTULO`, `COR`, `CURTO`, `PASTA`, `PASTA_FIG`, `ARQ` e `SUFIXO` como globais do módulo **no momento da chamada**. Nenhuma delas guarda esses valores como argumento padrão (o único padrão é `alfa = ALFA`). Os dicionários são alterados no lugar com `.update`.
- Evidência nas saídas:
  - `descritiva.csv` tem os 8 métodos;
  - Dunn e Nemenyi têm 28 pares por cenário;
  - `taxa_otimo_global` tem as colunas do AG;
  - Friedman usa k = 8 (CD = 4,70 no principal e 6,06 no de tempo igual);
  - os 5 PNG foram regenerados com o título contendo o `SUFIXO` do AG e as 8 caixas com as cores e rótulos novos (conferi o boxplot de tempo igual visualmente).
- O diagrama de CD é redesenhado por `diagrama_cd`, que substitui o de 6 métodos.

**4.2 OK — pareados e recálculo independente** (`a04`).
- **KW, Dunn-Holm e Fisher-Holm com 8 métodos:** **0 divergências** nos dois experimentos.
- **`wilcoxon_exato`** (programação dinâmica sobre os postos dobrados): bate exatamente com a enumeração completa das trocas de sinal em 300 casos com empates.
- **Pareados do AG:** meus p (exatos para m ≤ 20; Monte Carlo com 400 mil amostras para m > 20) coincidem com os do CSV, dentro do erro de Monte Carlo. Exemplo: C3, AG × SA, m = 25: p do CSV 0,04244 e o meu 0,0427.
- **Resultados dos pareados AG_RCL:**
  - contra BT_RCL, o AG nunca foi melhor (BT melhor em 17, 8 e 12 sementes nos cenários C3–C5);
  - contra SA_RCL, o AG foi melhor em 16, 18, 28 e 22 sementes (C2–C5). No C3, p = 0,042, o que é significativo só sem correção de multiplicidade.

**4.3 MENOR — os pareados não têm correção de multiplicidade.** São 10 testes no total (2 comparações × 5 cenários) sem Holm. O C3 AG × SA (p = 0,042) não sobreviveria. Correção: aplicar Holm ou mencionar.

## 5. Decisões que deixaram de ser significativas no experimento de tempo igual

**5.1 OK — confirmado: são 10.** A contagem do relatório está certa.
- **Dunn-Holm:** com 6 métodos havia 16 pares significativos; com 8, só 8 deles continuam. **Perdeu 8 e não ganhou nenhum.** Os pares perdidos:
  - C3: GRASP-0,3 × SA-EDD e × SA-RCL;
  - C3: GRASP-0,7 × BT-EDD e × BT-RCL;
  - C4: SA-EDD × BT-EDD e × BT-RCL;
  - C5: GRASP-0,7 × BT-EDD e × BT-RCL.
- **Fisher-Holm:** perdeu 2 (C3, SA-EDD × BT-EDD e × BT-RCL; p de 0,041 para 0,055).
- **Experimento principal:** nenhuma das 60 decisões de Dunn nem das 60 de Fisher mudou.

**5.2 IMPORTANTE — o relatório aponta a causa errada como principal.**
- O relatório do AG (§6.3) dá como causa principal "o Holm passa a corrigir 28 pares". Separei os dois efeitos:

| Par perdido | p bruto, postos de 6 | p bruto, postos de 8 | Postos de 6 com Holm sobre 28 |
|---|---:|---:|---:|
| C3 GRASP-0,3 × SA-EDD | 7,9 × 10⁻⁵ | 4,0 × 10⁻³ (50× maior) | 0,0013 |
| C3 GRASP-0,3 × SA-RCL | — | — | 0,0010 |
| C3 GRASP-0,7 × BT-EDD e × BT-RCL | — | — | 0,0074 |
| C4 SA-EDD × BT-EDD e × BT-RCL | — | — | 0,034 |
| C5 GRASP-0,7 × BT-EDD e × BT-RCL | — | — | 0,011 |

- Ou seja, os 8 pares de Dunn **continuariam significativos** só com a correção para 28 pares. A causa dominante é a **reordenação conjunta dos postos**: o teste de Dunn de um par depende dos outros grupos. Ao entrarem os AGs, com muitos valores intermediários e altos, os postos e a variância de todos os grupos mudam.
- Só as 2 perdas do Fisher, que é um teste par a par, vêm exclusivamente do Holm sobre 28 pares.
- Como relatar:
  1. Inverter a ordem das causas: primeiro a dependência do teste de Dunn em relação aos grupos incluídos (uma limitação conhecida do método), depois o Holm.
  2. Fixar **antes** qual família é a análise principal e manter a outra como análise de sensibilidade, mostrando as duas tabelas. A escolha "8 métodos" é defensável, mas foi feita depois de ver os dados, e isso deve ficar dito.
  3. Usar como robustez um teste par a par que não dependa dos outros grupos, com Holm sobre a família: Mann-Whitney ou o próprio Fisher. O A12, que é par a par, não muda.
  4. Não apresentar isso como mudança de evidência sobre os métodos antigos: os dados são os mesmos. Escrever: "o pós-teste de Dunn é sensível à composição do conjunto de métodos".

## 6. Integridade

**6.1 OK.**
- `md5sum -c /home/claude/md5_antes_ag.txt` (a partir de `/home/claude/projeto`) dá **22 de 22 OK**.
- `md5sum -c /home/claude/md5_originais.txt` dá **7 de 7 OK**.
- Comparação da árvore completa com `/home/claude/projeto_antes_ag` (sem `__pycache__`): **só** os 5 `resultados/cenario_N/tabela_comparativa_cenario_N.png` foram alterados (regenerados).
- Existem backups `*_antes_algoritmo_genetico.png`, e a cópia em `projeto_antes_ag` também guarda as versões anteriores.
- Todos os demais arquivos novos estão em pastas novas (`com_ag/`, `piloto_ag/`) ou são logs e Gantts `*algoritmo_genetico*` recém-criados.
