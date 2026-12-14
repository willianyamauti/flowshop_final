# Relatório Técnico: Otimização de Sequenciamento em Flowshop Permutacional com Setup Dependente de Família

**Versão consolidada (v2).** Esta versão integra:
- o relatório anterior (`relatorio_grasp_sa.md`, mantido inalterado como histórico);
- as meta-heurísticas **Busca Tabu** e **Algoritmo Genético**;
- a análise estatística com replicações dos 8 métodos;
- as correções apontadas pela revisão técnica independente.

O detalhamento de cada etapa está em `relatorio_busca_tabu_estatistica.md` e em `relatorio_algoritmo_genetico_estatistica.md`. A versão anterior deste consolidado, sem o AG, está em `relatorio_final_v1_sem_AG.md`.

---

## 1. Resumo Executivo

Este relatório trata do sequenciamento de ordens de produção (OPs) em um **Flowshop Permutacional** com 4 máquinas ($M_1$ a $M_4$) e tempo de preparação (*setup*) dependente da família do produto ($F_1$, $F_2$, $F_3$). O objetivo é minimizar o custo total de **atrasos** e **antecipações** (estoque).

Foram avaliados oito métodos sobre cinco cenários com 8, 12, 15, 25 e 20 OPs, mais um método exato de referência:

1. **Branch-and-Bound Combinatório Exato** (referência), inicializado com *warm start* VND;
2. **GRASP** com α = 0,3 e busca local VND;
3. **GRASP** com α = 0,7 e busca local VND;
4. **Simulated Annealing (SA)** auto-calibrado partindo da construtiva **EDD + Setup**;
5. **SA** partindo da construtiva **Parcialmente Gulosa (RCL, α = 0,3)**;
6. **Busca Tabu (BT)** partindo da EDD + Setup;
7. **Busca Tabu** partindo da RCL (α = 0,3);
8. **Algoritmo Genético (AG)** com população semeada pela EDD + Setup;
9. **Algoritmo Genético** com população semeada pela RCL (α = 0,3).

**Principais resultados:**

- **Ótimos certificados.** Com limite de 9.000 s, o B&B certificou o ótimo nos cinco cenários (Gap = 0,00%), explorando 201.666.064 nós em 2.143,91 s acumulados. O "ótimo" vale entre os cronogramas semiativos, hipótese explicitada na §2.3.
- **Comparação com replicações.** Para comparar os métodos estocásticos com rigor, cada um foi executado **30 vezes por cenário** com sementes controladas (1.200 execuções), e os resultados foram analisados com testes de hipótese não paramétricos.
- **Busca Tabu × GRASP.** A BT atingiu o ótimo em **300 de 300** execuções. Teve desempenho idêntico ao do GRASP em qualidade (sem diferença estatística em nenhum cenário) e foi **significativamente mais rápida** que ele nos cinco cenários: cerca de 5×, 20× e 11× nos cenários 3, 4 e 5.
- **SA.** Com a calibração atual, o SA é o mais rápido, mas é significativamente pior que BT e GRASP nos cenários 2 a 5.
- **Algoritmo Genético.** Atingiu o ótimo em 119/150 (EDD) e 113/150 (RCL) execuções. É significativamente melhor que o SA nos cenários 2, 4 e 5 e pior que BT e GRASP no cenário 3. É 2 a 3 vezes mais lento que a BT.
- **Mesmo tempo para todos.** Com o mesmo tempo, a vantagem do GRASP sobre o SA desaparece e a BT se mantém em 100% de acerto. **O AG fica em último** (26–30 de 90). Com metade do tempo dado aos demais, a BT ainda os supera nos cenários 3 e 4. A partir de 150 permutações aleatórias, a BT sempre chegou ao ótimo.
- **Recomendação:** **Busca Tabu** como motor da programação diária (partida EDD + Setup) e o **B&B** como ferramenta de auditoria e certificação.

---

## 2. Formulação do Problema e Parâmetros Operacionais

### 2.1 Estrutura produtiva e custos

Um conjunto de $n$ ordens de produção deve ser processado na mesma sequência permutacional $\pi = (\pi_1, \pi_2, \dots, \pi_n)$ através de $M = 4$ máquinas em série. Cada ordem $j$ pertence a uma família $f_j \in \{F_1, F_2, F_3\}$, tem tempos de processamento $p_{j,m}$ em cada máquina $m \in \{1, 2, 3, 4\}$ e uma data de entrega $d_j$ (em horas).

A função objetivo minimiza a soma das penalidades de atraso ($T_j$) e de antecipação ($E_j$), medidas no término da última máquina:

$$\min Z(\pi) = \sum_{k=1}^{n} \left( c_{\text{atraso}} \cdot T_{\pi_k} + c_{\text{estoque}} \cdot E_{\pi_k} \right)$$

$$T_{\pi_k} = \max\left(0,\; C_{\pi_k, 4} - d_{\pi_k}\right), \qquad E_{\pi_k} = \max\left(0,\; d_{\pi_k} - C_{\pi_k, 4}\right)$$

$$C_{\pi_1, m} = \sum_{m'=1}^{m} p_{\pi_1, m'}, \qquad C_{\pi_k, m} = \max\left(C_{\pi_k, m-1},\; C_{\pi_{k-1}, m} + s(f_{\pi_{k-1}}, f_{\pi_k})\right) + p_{\pi_k, m} \quad (k \geq 2)$$

com $C_{\pi_k, 0} = 0$, de modo que na primeira máquina $C_{\pi_k, 1} = C_{\pi_{k-1}, 1} + s(f_{\pi_{k-1}}, f_{\pi_k}) + p_{\pi_k, 1}$. Os parâmetros financeiros são:

* **Custo unitário de atraso:** $c_{\text{atraso}} = \text{R\$ } 600,00$ por hora;
* **Custo unitário de antecipação (estoque):** $c_{\text{estoque}} = \text{R\$ } 180,00$ por hora.

### 2.2 Matriz de setup dependente de família

Quando duas ordens consecutivas pertencem a famílias distintas, há um tempo de limpeza e preparação $s(f_{\text{anterior}}, f_{\text{atual}})$, em horas:

| Família Anterior $\backslash$ Atual | $F_1$ | $F_2$ | $F_3$ |
| :--- | :---: | :---: | :---: |
| **$F_1$** | $0,0\text{ h}$ | $2,0\text{ h}$ | $3,0\text{ h}$ |
| **$F_2$** | $3,5\text{ h}$ | $0,0\text{ h}$ | $1,5\text{ h}$ |
| **$F_3$** | $4,0\text{ h}$ | $2,5\text{ h}$ | $0,0\text{ h}$ |

A matriz satisfaz a desigualdade triangular, mesmo sem contar os tempos de processamento: $s(a,c) \le s(a,b) + s(b,c)$ para todas as famílias, com folga mínima de 0,5 h. Essa propriedade é usada pelo limitante inferior do B&B (§3.5).

### 2.3 Hipóteses do modelo (explicitadas nesta versão)

1. **Setup antecipatório.** Em cada máquina, o setup pode começar assim que a OP anterior termina naquela máquina, sem esperar a OP seguinte chegar da máquina anterior. Por isso o termo $C_{\pi_{k-1}, m} + s$ aparece dentro do máximo.
2. **Sem setup antes da primeira OP**, e o mesmo setup se aplica às 4 máquinas.
3. **Cronograma semiativo.** Cada operação começa o mais cedo possível; não se insere ociosidade de propósito. Essa é a convenção da recorrência acima, do simulador, do B&B e do modelo MILP, que usa as binárias $w_{j,m}$. Como a antecipação tem custo, segurar uma OP de propósito poderia reduzir o custo de uma mesma sequência; em uma verificação por programação linear, a revisão estimou reduções de 7% a 43%. Portanto, **"ótimo global" neste relatório significa ótimo entre os cronogramas semiativos**. Todas as comparações entre métodos usam a mesma função objetivo, e por isso são justas entre si. *(Se o enunciado da disciplina impõe o início o mais cedo possível, esta hipótese é a do próprio problema e deve ser citada como tal.)*

---

## 3. Metodologia de Resolução

### 3.1 Heurísticas construtivas (soluções iniciais)

* **Estratégia A (EDD + Setup ponderado):** começa pela OP de menor prazo ($d_j$) e escolhe iterativamente a próxima OP que minimiza o escore $\text{Score}(j) = d_j + w_s \cdot s(f_{\text{anterior}}, f_j)$, com $w_s = 5,0$. É determinística.
* **Estratégia B (Parcialmente Gulosa, RCL):** avalia o custo parcial de colocar cada OP candidata no fim da sequência em construção. Monta a Lista Restrita de Candidatos com as OPs de custo até $C_{\min} + \alpha (C_{\max} - C_{\min})$ e sorteia uma delas.

### 3.2 Busca local multivizinhança (VND)

O VND (*Variable Neighborhood Descent*) usa a estratégia *first-improvement* sobre três vizinhanças:

1. **Inserção ($N_1$):** remove a OP da posição $i$ e a reinsere na posição $j \neq i$;
2. **Swap ($N_2$):** troca as posições de duas OPs;
3. **Bloco ($N_3$):** desloca um par de OPs adjacentes $(\pi_i, \pi_{i+1})$ para outra posição. O operador não verifica a família; quando o par é da mesma família, o agrupamento (e a economia de setup entre os dois) é preservado.

Quando uma vizinhança melhora a solução, o VND volta a $N_1$, e termina quando nenhuma das três encontra melhora. As listas de vizinhos têm algumas duplicatas (por exemplo, a inserção $i \to i+1$ é igual à inserção $i+1 \to i$), o que só custa avaliações repetidas.

### 3.3 GRASP e Simulated Annealing

* **GRASP (multi-start):** 100 iterações independentes, cada uma com uma construção RCL (α = 0,3 ou 0,7) seguida de VND completo. A iteração 0 aplica o VND à própria solução inicial.
* **Simulated Annealing auto-calibrado:** parte de uma solução inicial (EDD ou RCL) e sorteia movimentos de Inserção, Swap ou Bloco.
  - A temperatura inicial $T_0$ é calculada a partir da média dos aumentos de custo observados em 30 perturbações, buscando 45% de aceitação de pioras. A aceitação efetivamente medida em $T_0$ fica entre 53% e 60%, porque a média de $e^{-\Delta/T_0}$ é maior que $e^{-\bar{\Delta}/T_0}$.
  - O resfriamento é geométrico (taxa 0,95), com $L = 50$ iterações por patamar e $T_f = 0,001\,T_0$. Isso dá 135 patamares e **6.750 avaliações fixas**, independentemente do tamanho da instância.

### 3.4 Busca Tabu (novo método)

A Busca Tabu (Glover, 1989; 1990) move-se a cada iteração para o **melhor vizinho admissível, mesmo que ele piore a solução**, e proíbe temporariamente movimentos que desfariam passos recentes.

| Componente | Escolha |
| :--- | :--- |
| Vizinhanças | Inserção + Swap + Bloco (as mesmas do VND, GRASP e SA), sem as duplicatas |
| Estratégia | Melhor vizinho admissível; empates resolvidos por sorteio |
| Atributo tabu | Par (OP, posição). Toda OP que muda de posição grava (OP, posição antiga) como proibido. Um vizinho é tabu se alguma OP cair numa posição proibida para ela. |
| Duração tabu | Sorteada a cada iteração em $[\lfloor n/4 \rceil, \lfloor n/2 \rceil]$ (Taillard, 1991) |
| Aspiração | Um movimento tabu é liberado se gerar custo menor que o melhor global |
| Parada | $50n$ iterações ou $10n$ iterações seguidas sem melhora |
| Avaliação | Incremental exata: reaproveita o cronograma das posições que não mudam e interrompe a avaliação assim que o custo parcial passa do melhor candidato |

**Escolha do atributo e da duração tabu.**
- A primeira versão marcava só a OP "principal" do movimento e entrava em **ciclo**: no cenário 2, alternava entre R$ 21.390 e R$ 21.210. A causa é que movimentos equivalentes, como as inserções $i \to i+1$ e $i+1 \to i$, desfaziam o passo anterior. O atributo definido pelo resultado do movimento resolveu o problema.
- A duração tabu foi escolhida num piloto com sementes que não entram no experimento: U[n/4, n/2] e U[5, 10] tiveram 100% de acerto, U[2, 5] teve 86,7% e U[1, 3] teve 70%.

**Verificação.** A implementação foi conferida de três formas:
- **Avaliação incremental:** erro zero em 15.725 vizinhos, comparada com o avaliador oficial do projeto.
- **Trajetória:** idêntica à de uma versão ingênua escrita do zero pelo revisor, em 42 de 42 instâncias.
- **Força bruta:** no cenário 1 (8! permutações), a BT encontrou o ótimo em 10 de 10 sementes.

### 3.4.1 Algoritmo Genético (novo método)

O AG (Holland, 1975; Goldberg, 1989) evolui uma **população** de sequências por seleção, cruzamento e mutação. A versão implementada segue a literatura do flowshop permutacional (Reeves, 1995; Ruiz, Maroto & Alcaraz, 2006):

| Componente | Escolha |
| :--- | :--- |
| Representação | Permutação das OPs |
| População (P = 100) | 1 indivíduo semente (EDD ou RCL), 25% gerados pela RCL (α = 0,3) e o restante aleatório, sem repetições |
| Seleção | Torneio binário |
| Cruzamento (pc = 0,9) | PMX (Goldberg & Lingle, 1985), que preserva a posição absoluta das OPs; no piloto, foi muito superior ao OX (RPD de 0,9–4,8% contra 9,2–9,4%) |
| Mutação (pm = 0,3) | Inserção |
| Substituição | Geracional, com elitismo dos 2 melhores e rejeição de clones |
| Parada | 200n gerações ou 50n gerações sem melhora (ou limite de tempo) |

O AG não usa busca local; é um AG "puro". A implementação passou por 32 verificações:
- os operadores conferem com os exemplos de livro-texto de Eiben & Smith;
- 20.000 testes de propriedade, sem erros;
- elitismo, ausência de clones e reprodutibilidade conferidos;
- no cenário 1, chegou ao ótimo da força bruta em 10 de 10 sementes.

O piloto, em 2 rodadas e 300 execuções, escolheu P = 100 e pm = 0,3. A configuração P = 200 deu 70% de acerto contra 60%, mas com o dobro do tempo.

### 3.5 Método exato: Branch-and-Bound combinatório

Em lugar da formulação MILP com constantes *Big-M*, foi implementado um **Branch-and-Bound combinatório** em profundidade:

* **Warm start VND:** a busca começa com o limitante superior já refinado pelo VND a partir da EDD + Setup.
* **Ordem de ramificação:** os candidatos são explorados em ordem crescente de prazo $d_j$.
* **Podas por limitantes inferiores admissíveis:** descarta subárvores quando o custo acumulado mais o limitante do subproblema restante atinge o melhor custo conhecido.
  - $LB_{\text{indiv}}$ calcula o término mais cedo de cada OP restante se ela fosse a próxima. É válido porque a matriz de setup satisfaz a desigualdade triangular (§2.2); com uma matriz não triangular, ele poderia superestimar o custo.
  - $LB_{\text{cap}}$ pareia os tempos de $M_4$ em ordem crescente (SPT) com os prazos em ordem crescente (EDD), um limitante clássico para o atraso total em máquina única.
* **Validação independente:** o ótimo do B&B coincidiu com a força bruta no cenário 1, com um B&B independente no cenário 2 e com a força bruta em 32 de 32 instâncias aleatórias (n = 7 a 9).

### 3.6 Protocolo experimental

* **Execução única** (§4): cada configuração foi executada uma vez, no formato original do projeto, com logs, Gantt e tabela por cenário. Serve para ilustrar as soluções, não para comparar desempenho.
* **Replicações** (§5): 30 execuções por método e por cenário. Antes da construtiva, aplica-se `random.seed(s)` com $s = 1, \dots, 30$, o que torna cada execução reproduzível. O custo de toda execução é reconferido pelo avaliador oficial.
* **Resposta principal:**

$$\text{RPD (\%)} = \frac{C_{\text{método}} - C_{\text{ótimo}}}{C_{\text{ótimo}}} \times 100$$

* **Testes:** pressupostos (Shapiro-Wilk, Brown-Forsythe), Kruskal-Wallis com pós-teste de Dunn e correção de Holm, tamanho de efeito A12 de Vargha-Delaney, Fisher exato para a taxa de acerto, Wilcoxon pareado exato e Friedman com Nemenyi (Demšar, 2006; Derrac et al., 2011). Nível de significância: α = 0,05.

---

## 4. Resultados da Execução Única

> **Atenção:** os tempos do B&B, do GRASP e do SA nesta seção vêm dos logs originais. Os da Busca Tabu foram medidos depois, em outra máquina, e não devem ser comparados diretamente com os demais. A comparação de tempo com validade estatística está na §5.4.

### 4.1 Panorama geral

| Método / Configuração | Custo Médio Final | RPD Médio (%) | RPD Máximo (%) | Ótimos na execução única |
| :--- | :---: | :---: | :---: | :---: |
| **EDD + Branch-and-Bound Exato** | **R$ 31.356,00** | **0,00%** | **0,00%** | **5 / 5** (certificados) |
| **RCL (α = 0,3) + GRASP** | **R$ 31.356,00** | **0,00%** | **0,00%** | **5 / 5** |
| **RCL (α = 0,7) + GRASP** | **R$ 31.356,00** | **0,00%** | **0,00%** | **5 / 5** |
| **EDD + Busca Tabu** | **R$ 31.356,00** | **0,00%** | **0,00%** | **5 / 5** |
| **RCL (α = 0,3) + Busca Tabu** | **R$ 31.356,00** | **0,00%** | **0,00%** | **5 / 5** |
| EDD + Simulated Annealing | R$ 32.130,00 | $1,87\%$ | $7,46\%$ | 3 / 5 |
| RCL (α = 0,3) + Simulated Annealing | R$ 33.384,00 | $4,79\%$ | $13,52\%$ | 2 / 5 |
| EDD + Algoritmo Genético | R$ 31.356,00 | $0,00\%$ | $0,00\%$ | 5 / 5 |
| RCL (α = 0,3) + Algoritmo Genético | R$ 32.130,00 | $1,87\%$ | $7,89\%$ | 3 / 5 |

Uma única execução não mede a variabilidade de um método estocástico. A §5 mostra, por exemplo, que o GRASP α = 0,3 não atinge sempre o ótimo do cenário 3, e que a execução única do SA-EDD no cenário 5 foi favorável: ele atinge esse ótimo em só 23% das replicações.

### 4.2 Cenários 1 e 2 (8 e 12 OPs)

O B&B certificou o ótimo quase instantaneamente:
- **Cenário 1:** ótimo de R$ 7.920,00 em 0,0133 s (364 nós).
- **Cenário 2:** ótimo de R$ 20.790,00 em 0,9050 s (116.746 nós).

Na execução única, todas as variantes de GRASP, SA, Busca Tabu e AG atingiram esses ótimos.

### 4.3 Cenário 3 (15 OPs)

O B&B explorou **111.037.962 nós** em **1.029,23 s**, reduzindo o custo do *warm start* VND (R$ 43.110,00) até o **ótimo de R$ 42.570,00**.

| Configuração (Cenário 3) | Custo Inicial | Custo Final | RPD (%) | Tempo (s) | Nós / Avaliações |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **EDD + Branch-and-Bound Exato** | R$ 86.490,00 | **R$ 42.570,00** | **0,00%** | $1.029,2340$ | $111.037.962$ |
| **RCL (α = 0,3) + GRASP** | R$ 65.700,00 | **R$ 42.570,00** | **0,00%** | $3,6006$ | $214.930$ |
| **RCL (α = 0,7) + GRASP** | R$ 93.330,00 | **R$ 42.570,00** | **0,00%** | $5,4277$ | $301.414$ |
| **EDD + Busca Tabu** ¹ | R$ 86.490,00 | **R$ 42.570,00** | **0,00%** | $0,4168$ | $83.013$ |
| **RCL (α = 0,3) + Busca Tabu** ¹ | R$ 59.490,00 | **R$ 42.570,00** | **0,00%** | $0,4261$ | $80.668$ |
| EDD + Simulated Annealing | R$ 86.490,00 | R$ 43.380,00 | $1,90\%$ | $0,1342$ | $6.750$ |
| RCL (α = 0,3) + Simulated Annealing | R$ 53.730,00 | R$ 43.470,00 | $2,11\%$ | $0,1371$ | $6.750$ |
| EDD + Algoritmo Genético ¹ | R$ 86.490,00 | **R$ 42.570,00** | **0,00%** | $0,8769$ | $87.810$ |
| RCL (α = 0,3) + Algoritmo Genético ¹ | R$ 59.490,00 | R$ 43.200,00 | $1,48\%$ | $0,9602$ | $90.162$ |

¹ Busca Tabu e AG com semente 1, medidos em outra máquina. Uma avaliação da BT é incremental e custa no máximo cerca de 70% de uma avaliação completa.

* **Sequência ótima (Cenário 3):** `OP08 -> OP13 -> OP03 -> OP07 -> OP09 -> OP01 -> OP05 -> OP04 -> OP12 -> OP02 -> OP10 -> OP15 -> OP11 -> OP06 -> OP14`.

### 4.4 Cenário 4 (25 OPs)

A estrutura de prazos e famílias do Cenário 4 favoreceu uma poda agressiva: o B&B certificou o **ótimo de R$ 41.040,00** explorando **2.724.863 nós** em **69,09 s**.

| Configuração (Cenário 4) | Custo Inicial | Custo Final | RPD (%) | Tempo (s) | Nós / Avaliações |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **EDD + Branch-and-Bound Exato** | R$ 151.110,00 | **R$ 41.040,00** | **0,00%** | $69,0866$ | $2.724.863$ |
| **RCL (α = 0,3) + GRASP** | R$ 101.640,00 | **R$ 41.040,00** | **0,00%** | $45,2028$ | $1.715.022$ |
| **RCL (α = 0,7) + GRASP** | R$ 216.180,00 | **R$ 41.040,00** | **0,00%** | $106,3848$ | $3.931.771$ |
| **EDD + Busca Tabu** ¹ | R$ 151.110,00 | **R$ 41.040,00** | **0,00%** | $1,4303$ | $363.636$ |
| **RCL (α = 0,3) + Busca Tabu** ¹ | R$ 153.450,00 | **R$ 41.040,00** | **0,00%** | $1,6131$ | $383.292$ |
| EDD + Simulated Annealing | R$ 151.110,00 | R$ 44.100,00 | $7,46\%$ | $0,1937$ | $6.750$ |
| RCL (α = 0,3) + Simulated Annealing | R$ 91.620,00 | R$ 46.590,00 | $13,52\%$ | $0,2142$ | $6.750$ |
| EDD + Algoritmo Genético ¹ | R$ 151.110,00 | **R$ 41.040,00** | **0,00%** | $2,2409$ | $164.838$ |
| RCL (α = 0,3) + Algoritmo Genético ¹ | R$ 153.450,00 | R$ 44.280,00 | $7,89\%$ | $2,0330$ | $159.448$ |

* **Sequência ótima (Cenário 4):** `OP02 -> OP01 -> OP12 -> OP04 -> OP03 -> OP05 -> OP07 -> OP09 -> OP13 -> OP06 -> OP10 -> OP08 -> OP11 -> OP16 -> OP14 -> OP19 -> OP15 -> OP20 -> OP17 -> OP22 -> OP18 -> OP23 -> OP21 -> OP25 -> OP24`.

### 4.5 Cenário 5 (20 OPs)

Com maior conflito entre as datas de entrega, o B&B explorou **87.786.129 nós** em **1.044,67 s** e comprovou que o custo de **R$ 44.460,00**, já alcançado pelo *warm start* VND, é o ótimo.

| Configuração (Cenário 5) | Custo Inicial | Custo Final | RPD (%) | Tempo (s) | Nós / Avaliações |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **EDD + Branch-and-Bound Exato** | R$ 111.960,00 | **R$ 44.460,00** | **0,00%** | $1.044,6748$ | $87.786.129$ |
| **EDD + Simulated Annealing** | R$ 111.960,00 | **R$ 44.460,00** | **0,00%** | $0,1623$ | $6.750$ |
| **RCL (α = 0,3) + GRASP** | R$ 76.830,00 | **R$ 44.460,00** | **0,00%** | $24,0751$ | $1.119.220$ |
| **RCL (α = 0,7) + GRASP** | R$ 223.470,00 | **R$ 44.460,00** | **0,00%** | $33,9998$ | $1.509.627$ |
| **EDD + Busca Tabu** ¹ | R$ 111.960,00 | **R$ 44.460,00** | **0,00%** | $0,9676$ | $212.382$ |
| **RCL (α = 0,3) + Busca Tabu** ¹ | R$ 128.610,00 | **R$ 44.460,00** | **0,00%** | $1,5975$ | $338.238$ |
| **EDD + Algoritmo Genético** ¹ | R$ 111.960,00 | **R$ 44.460,00** | **0,00%** | $1,6217$ | $129.166$ |
| **RCL (α = 0,3) + Algoritmo Genético** ¹ | R$ 128.610,00 | **R$ 44.460,00** | **0,00%** | $2,5074$ | $229.910$ |
| RCL (α = 0,3) + Simulated Annealing | R$ 88.470,00 | R$ 48.150,00 | $8,30\%$ | $0,1750$ | $6.750$ |

* **Sequência ótima (Cenário 5):** `OP01 -> OP09 -> OP07 -> OP03 -> OP04 -> OP06 -> OP16 -> OP12 -> OP13 -> OP15 -> OP10 -> OP02 -> OP18 -> OP11 -> OP19 -> OP05 -> OP08 -> OP14 -> OP17 -> OP20`.

As tabelas comparativas (`resultados/cenario_N/tabela_comparativa_cenario_N.png`) e os gráficos de Gantt da Busca Tabu e do AG foram gerados no formato original do projeto.

---

## 5. Análise Estatística (30 Replicações por Método)

### 5.1 Resultados descritivos

**RPD médio · % de execuções no ótimo · tempo mediano (s):**

| Método | C1 (8 OPs) | C2 (12 OPs) | C3 (15 OPs) | C4 (25 OPs) | C5 (20 OPs) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,00% · 100% · 0,125 | 0,00% · 100% · 0,950 | 0,13% · 90% · 1,502 | 0,00% · 100% · 20,782 | 0,00% · 100% · 9,535 |
| GRASP α=0,7 | 0,00% · 100% · 0,176 | 0,00% · 100% · 0,980 | 0,00% · 100% · 2,110 | 0,00% · 100% · 44,442 | 0,00% · 100% · 15,357 |
| SA (EDD) | 0,00% · 100% · 0,032 | 0,76% · 60% · 0,042 | 1,06% · 37% · 0,044 | 8,21% · 17% · 0,076 | 4,37% · 23% · 0,055 |
| SA (RCL) | 0,00% · 100% · 0,032 | 1,00% · 47% · 0,046 | 1,48% · 27% · 0,052 | 9,62% · 3% · 0,077 | 5,15% · 20% · 0,062 |
| **Busca Tabu (EDD)** | 0,00% · 100% · 0,019 | 0,00% · 100% · 0,139 | 0,00% · 100% · 0,308 | 0,00% · 100% · 1,028 | 0,00% · 100% · 0,876 |
| **Busca Tabu (RCL)** | 0,00% · 100% · 0,020 | 0,00% · 100% · 0,127 | 0,00% · 100% · 0,288 | 0,00% · 100% · 1,133 | 0,00% · 100% · 0,826 |
| Alg. Genético (EDD) | 0,00% · 100% · 0,256 | 0,07% · 97% · 0,613 | 0,85% · 43% · 1,015 | 0,86% · 80% · 2,589 | 1,03% · 77% · 1,732 |
| Alg. Genético (RCL) | 0,00% · 100% · 0,259 | 0,00% · 100% · 0,535 | 0,82% · 43% · 0,981 | 1,45% · 73% · 2,750 | 1,35% · 60% · 1,418 |

**No conjunto dos cinco cenários (150 execuções por método):**

| Método | Execuções no ótimo |
| :--- | :---: |
| GRASP α=0,3 | 147 |
| GRASP α=0,7 | 150 |
| SA (EDD) | 71 |
| SA (RCL) | 59 |
| Busca Tabu (EDD) | 150 |
| Busca Tabu (RCL) | 150 |
| Alg. Genético (EDD) | 119 |
| Alg. Genético (RCL) | 113 |

Nenhuma das 1.200 execuções ficou abaixo do ótimo do B&B, o que é coerente com a certificação.

![RPD por cenário](resultados_estatisticos/com_ag/figuras/boxplot_rpd_por_cenario.png)

![Taxa de acerto do ótimo](resultados_estatisticos/com_ag/figuras/taxa_otimo.png)

### 5.2 Escolha dos testes

- **Shapiro-Wilk:** rejeita a normalidade em 8 das 9 células com variação; as outras 21 células são constantes.
- **Brown-Forsythe:** rejeita a igualdade de variâncias nos cenários com variação.
- **Conclusão:** como o RPD é limitado em zero, discreto e cheio de empates, foram usados testes não paramétricos.

### 5.3 Qualidade das soluções

Os testes abaixo usam a família dos **8 métodos** (Holm sobre os 28 pares de cada cenário).

| Cenário | Kruskal-Wallis H (gl = 7) | p | ε² |
| :---: | :---: | :---: | :---: |
| 1 | — (todas as execuções no ótimo) | — | — |
| 2 | 92,20 | 4,4 × 10⁻¹⁷ | 0,386 |
| 3 | 101,60 | 5,0 × 10⁻¹⁹ | 0,425 |
| 4 | 171,29 | 1,3 × 10⁻³³ | 0,717 |
| 5 | 128,71 | 1,2 × 10⁻²⁴ | 0,539 |

**Pós-teste de Dunn com Holm.** Nos cenários 2 a 5, **cada GRASP e cada Busca Tabu é melhor que cada SA**. Essas decisões são as mesmas da análise com 6 métodos.
- Os tamanhos de efeito vão de A12 = 0,70 a 0,98 (médios a grandes).
- Os pares BT × GRASP, GRASP α = 0,3 × α = 0,7, BT (EDD) × BT (RCL) e SA (EDD) × SA (RCL) não diferem (p de Holm = 1,00).
- No caso BT × GRASP, a igualdade foi observada diretamente: todas essas células têm 100% de acerto, exceto o GRASP α = 0,3 no C3 (90%).
- **AG:**
  - melhor que as duas variantes do SA nos cenários 2, 4 e 5 (A12 de 0,68 a 0,96);
  - pior que GRASP e BT no cenário 3 (A12 de 0,76 a 0,78);
  - no cenário 5, a variante RCL é pior que GRASP e BT (A12 = 0,70);
  - não difere de GRASP e BT nos cenários 2 e 4.

**Taxa de acerto do ótimo.** O teste exato de Fisher com Holm confirma o mesmo padrão. A diferença entre o GRASP α = 0,3 (27 de 30) e a BT (30 de 30) no cenário 3 não é significativa (p = 0,24).

**Testes pareados.** SA (RCL), BT (RCL) e AG (RCL) partem da mesma solução em cada semente.
- A partir do mesmo ponto, a BT terminou melhor que o SA em 16, 22, 29 e 24 das 30 execuções (C2 a C5) e **nunca** terminou pior (Wilcoxon exato com p ≤ 3,1 × 10⁻⁵).
- Contra o AG, a BT terminou melhor em 17, 8 e 12 execuções (C3 a C5) e nunca terminou pior (p exato < 0,0001, 0,0078 e 0,0005).

**Teste global.** O Friedman com os 5 cenários como blocos dá χ²(7) = 26,08 (p = 0,0005); com a correção de Iman-Davenport, F(7,28) = 11,70 (p < 0,0001). Os postos médios são:

| Método | Posto médio (1 = melhor) |
| :--- | :---: |
| BT (EDD), BT (RCL) e GRASP α = 0,7 | 2,90 |
| GRASP α = 0,3 | 3,30 |
| AG (RCL) | 4,90 |
| AG (EDD) | 5,30 |
| SA (EDD) | 6,50 |
| SA (RCL) | 7,30 |

Com só 5 blocos, nenhum par supera a diferença crítica de Nemenyi (CD = 4,70). A evidência principal é a dos testes por cenário.

![Diagrama de diferença crítica](resultados_estatisticos/com_ag/figuras/diferenca_critica_nemenyi.png)

### 5.4 Tempo de execução

O Kruskal-Wallis rejeita a igualdade de tempos em todos os cenários (ε² de 0,91 a 0,94). As duas Buscas Tabu são **significativamente mais rápidas que os dois GRASP nos 5 cenários**. Em cada cenário, nenhuma execução da BT foi mais lenta que qualquer execução do GRASP (A12 = 0,00).

| Cenário | GRASP α = 0,3 | GRASP α = 0,7 | Busca Tabu (EDD) | Razão GRASP 0,3 / BT |
| :---: | :---: | :---: | :---: | :---: |
| 3 | 1,50 s | 2,11 s | 0,31 s | ≈ 5× |
| 4 | 20,78 s | 44,44 s | 1,03 s | ≈ 20× |
| 5 | 9,54 s | 15,36 s | 0,88 s | ≈ 11× |

Valores em tempo mediano. Nos cenários 2 a 5, o SA é o mais rápido (0,04 s a 0,08 s), mas tem a pior qualidade.

O AG leva de 0,26 s a 2,75 s (mediana). Isso é significativamente mais que a BT em 18 dos 20 pares BT × AG, e menos que o GRASP α = 0,7 nos cenários 2 a 5.

![Qualidade x esforço](resultados_estatisticos/com_ag/figuras/eficiencia_tempo_x_rpd.png)

### 5.5 Comparação com o mesmo tempo

O GRASP faz de 4,5 a 579 vezes mais avaliações que o SA. Para uma comparação justa, GRASP e SA receberam, por cenário, o tempo mediano T de que a BT precisa. O ajuste foi feito só por parâmetros que as funções já aceitam (número de iterações do GRASP e patamar L do SA).

| Método | C3: % no ótimo | C4: % no ótimo | C5: % no ótimo |
| :--- | :---: | :---: | :---: |
| GRASP α = 0,3 | 30% | 57% | 80% |
| GRASP α = 0,7 | 60% | 33% | 67% |
| SA (EDD) | 73% | 60% | 80% |
| SA (RCL) | 77% | 53% | 77% |
| **Busca Tabu (EDD e RCL)** | **100%** | **100%** | **100%** |
| Alg. Genético (EDD) | 20% | 43% | 37% |
| Alg. Genético (RCL) | 17% | 30% | 40% |

O AG recebeu um limite real de tempo igual a T, contando a construtiva.

- **O AG é o pior método com tempo igual:** 30/90 (EDD) e 26/90 (RCL). A BT é significativamente melhor que ele nos três cenários (Dunn e Fisher com Holm; teste pareado exato com p < 0,0001).
- **Efeito da família de comparações.** Com 8 métodos, 10 decisões que eram significativas com 6 métodos deixam de ser no Dunn/Fisher. A causa principal é que o Dunn calcula os postos com todos os grupos juntos, e o efeito secundário é o Holm sobre 28 pares. No teste de robustez **Mann-Whitney par a par com Holm**, cujos postos não dependem dos outros métodos, **todas as decisões anteriores se mantêm**. A lista completa está na §6.3 de `relatorio_algoritmo_genetico_estatistica.md`.

- Com o mesmo tempo, a vantagem do GRASP sobre o SA **desaparece** (C4 e C5) ou **se inverte** no C3 (73–77% contra 30% de acerto). A inversão é significativa no Mann-Whitney-Holm (p = 0,004 e 0,008) e na família de 6 métodos, e fica no limite do Dunn com 8 (p = 0,056).
- **BT com tempo limitado.** Com **metade** do tempo dado aos outros, a BT ainda os supera nos cenários 3 e 4, com 29 ou 30 acertos em 30. No cenário 5 a diferença deixa de ser significativa (25 a 27 de 30, contra 20 a 24). Com um quarto do tempo, a vantagem fica restrita a alguns pares.
- **Robustez ao ponto de partida.** A partir de **30 permutações aleatórias por cenário**, a BT chegou ao ótimo em **150 de 150** execuções, partindo de custos de 2 a 7 vezes o ótimo.

---

## 6. Análise de Confiabilidade e Eficiência Computacional

Em problemas combinatórios NP-difíceis, o espaço de busca cresce fatorialmente: $15! \approx 1,31 \times 10^{12}$, $20! \approx 2,43 \times 10^{18}$ e $25! \approx 1,55 \times 10^{25}$ permutações. Esta seção explica por que as soluções obtidas são confiáveis, separando o que é **garantia matemática** (o B&B) do que é **evidência estatística** (as meta-heurísticas).

### 6.1 Garantias matemáticas do Branch-and-Bound combinatório

1. **Enumeração implícita completa.** Quando o B&B termina antes do limite de tempo, todas as $n!$ permutações foram avaliadas ou descartadas por limitantes válidos. O Gap = 0,00% é uma **prova** de que nenhuma sequência tem custo menor sob as hipóteses da §2.3.
2. **Sem constantes Big-M.** Formulações MILP de flowshop com setup usam restrições disjuntivas com constantes $M_{ijm}$, cujas relaxações lineares costumam ser fracas. O B&B combinatório calcula o cronograma exato de cada nó pela recorrência, em tempo $O(M)$.
3. **Limitantes inferiores admissíveis.** $LB_{\text{indiv}}$ (válido graças à desigualdade triangular dos setups) e $LB_{\text{cap}}$ (pareamento SPT × EDD na máquina 4) nunca superestimam o custo restante. Ambos foram verificados empiricamente pela revisão.
4. **Warm start e ordenação.** O limitante superior inicial, obtido pela EDD + VND, e a ramificação por prazo crescente permitem podar ramos ruins desde os primeiros níveis.
5. **Implementação.** Máscaras de bits, instância pré-compilada e laço específico para 4 máquinas resultaram em **39 mil a 108 mil nós por segundo** (C4: 39 mil; C5: 84 mil; C3: 108 mil).

O B&B é mais rápido que o GRASP nos cenários pequenos (C1 e C2: 0,013 s e 0,91 s, contra 0,54 s e 2,42 s nos logs originais) e muito mais lento nos maiores. A razão "28,3×" do relatório anterior vem da soma dos tempos; cenário a cenário, ela vai de 0,025× a 286×.

### 6.2 Confiabilidade das meta-heurísticas: o que as replicações mostram

*(Esta seção substitui a §5.2 do relatório anterior. Aquela seção tirava conclusões de variabilidade a partir de uma única execução por configuração, o que não é possível.)*

1. **Validação contra o ótimo certificado.** A certificação do B&B nos cinco cenários permite medir a qualidade das meta-heurísticas de forma absoluta (RPD em relação ao ótimo), e não apenas relativa entre elas. Em 30 replicações independentes por cenário:
   - **Busca Tabu:** 300 de 300 execuções no ótimo (150 com partida EDD e 150 com partida RCL), mais 150 de 150 a partir de permutações aleatórias.
   - **GRASP:** α = 0,7 com 150 de 150; α = 0,3 com 147 de 150, sendo que as 3 falhas foram no cenário 3, onde atingiu o ótimo em 27 de 30 execuções (RPD máximo de 1,27%).
   - **SA:** 71 de 150 (EDD) e 59 de 150 (RCL), com RPD médio de 8–10% no cenário 4.

2. **Por que o GRASP é confiável.** A confiabilidade do GRASP vem da combinação entre diversificação (RCL) e intensificação (VND completo em três vizinhanças), repetida 100 vezes. O custo disso é alto: de 30 mil a 3,9 milhões de avaliações, ou de 0,13 s a 44 s por execução. Quando o número de iterações é limitado ao tempo da BT (§5.5), o GRASP cai para 30–80% de acerto. Sua qualidade depende, portanto, do orçamento generoso.

3. **Por que a Busca Tabu é confiável e eficiente.** A BT faz uma única trajetória que aceita pioras de forma controlada. Ela atravessa ótimos locais sem precisar reiniciar a construção, e a lista tabu impede que volte às soluções recentes. A melhor solução aparece cedo: a iteração mediana do melhor encontrado vai de 2 (C1) a 54,5 (C5). Isso explica a qualidade igual à do GRASP com tempo de 5 a 20 vezes menor.

4. **Por que o SA é instável na configuração atual.** O SA tem orçamento fixo de 6.750 avaliações, insuficiente para instâncias de 20–25 OPs, e é sensível ao ponto de partida. Com o tempo da BT, ele sobe para 53–80% de acerto e chega a superar o GRASP α = 0,3 no cenário 3. O problema está no **orçamento**, não no método. Um número de patamares ou um L proporcional a $n$ seria a melhoria natural.

5. **Algoritmo Genético: diversidade sem refinamento.** O AG mantém 100 soluções e as recombina pelo PMX. Isso o torna robusto o suficiente para superar o SA quando tem tempo (119 e 113 de 150), mas, sem busca local, ele refina lentamente: a melhor solução aparece, em mediana, na geração 296 (C3) a 706 (C4). Com o tempo da BT, cai para 17–43% de acerto. Uma versão híbrida, com busca local nos filhos, é a melhoria indicada pela literatura (Ruiz et al., 2006).

6. **Sobre a variabilidade.** Com a partida EDD, que é determinística, a BT só tem aleatoriedade na duração tabu e nos desempates. Por isso, nos cenários 1 e 4, as 30 sementes produziram a mesma trajetória. A robustez da BT se apoia, portanto, nas partidas RCL (30 trajetórias distintas nos cenários 2 a 5) e aleatórias (150 de 150), e não apenas no "30 de 30" da partida EDD.

---

## 7. Conclusões e Recomendações Operacionais

1. **Otimalidade certificada.** O B&B combinatório provou o ótimo dos cinco cenários sob as hipóteses da §2.3, o que permitiu medir a qualidade absoluta de todas as meta-heurísticas.
2. **Operação diária: Busca Tabu com partida EDD + Setup.**
   - Atingiu o ótimo em todas as execuções, com qualidade estatisticamente igual à do GRASP.
   - Foi de 5 a 20× mais rápida que o GRASP α = 0,3 nos cenários maiores (tempo mediano de 0,3 s a 1,1 s).
   - Foi a mais robusta ao ponto de partida e à limitação de tempo.
   - A partida EDD é determinística, o que torna a programação reproduzível, e é recomendada para reprogramações rápidas (quebra de máquina, pedido urgente).
3. **Alternativa: GRASP com α = 0,7** (150 de 150 no ótimo), quando o tempo de processamento não for restrição.
4. **Algoritmo Genético:** não recomendado na forma pura. Teve qualidade intermediária na configuração própria (79% e 75% de acerto) e foi o pior com tempo igual. Para uso futuro, sugere-se a versão híbrida com busca local.
5. **Simulated Annealing:** não recomendado na calibração atual. Se for mantido, o orçamento deve crescer com o tamanho da instância.
6. **Auditoria e benchmarking:** manter o **B&B** como referência para validar novos cenários e auditar periodicamente os planos.
7. **Ressalvas:**
   - **Ajuste de parâmetros:** a duração tabu e os parâmetros do AG foram escolhidos em pilotos nas mesmas instâncias (com sementes diferentes), enquanto GRASP e SA mantiveram os parâmetros originais.
   - **Instâncias:** há só 5.
   - **Hipótese do modelo:** o ótimo é semiativo (§2.3). Se a empresa puder segurar OPs de propósito para evitar antecipação, vale estudar um modelo com ociosidade inserida.

### Limitações

- O estudo tem apenas 5 instâncias.
- Os tempos dependem da máquina; o experimento com replicações rodou com 2 processos em paralelo.
- O modelo MILP do Gurobi foi revisado apenas por leitura.
- A correção de Holm foi aplicada dentro de cada cenário.

---

## 8. Reprodutibilidade e Revisão

**Comandos.** A partir de `teste/`:

```
python verifica_busca_tabu.py
python executa_busca_tabu.py
python experimento_estatistico.py 30 2
python experimento_orcamento_igual.py 30 1
python experimento_bt_robustez.py
python analise_estatistica.py
python verifica_algoritmo_genetico.py
python executa_algoritmo_genetico.py
python experimento_estatistico_ag.py principal 2
python experimento_estatistico_ag.py orcamento 1
python analise_estatistica_com_ag.py principal
python analise_estatistica_com_ag.py orcamento
```

O passo a passo completo está em `REGISTRO_DE_PASSOS.md`.

**Arquivos e garantias:**
- **Código:** o código original e o da etapa da Busca Tabu não foram alterados (hashes MD5 conferidos); a Busca Tabu, o AG e os experimentos estão em arquivos novos.
- **Revisão independente:** está em `revisao/RELATORIO_REVISAO.md`, `revisao/verificacao_final/VERIFICACAO_FINAL.md` e `revisao/revisao_ag/REVISAO_AG.md`. Ela recalculou os 25 custos dos logs, validou o B&B, reproduziu as execuções e recalculou todos os testes estatísticos, sem divergências.
- **Resultados:** todos os dados brutos e os resultados dos testes estão em `resultados_estatisticos/`.

---

## Referências

- ARCURI, A.; BRIAND, L. A practical guide for using statistical tests to assess randomized algorithms in software engineering. In: *ICSE 2011*, p. 1–10, 2011.
- DEMŠAR, J. Statistical comparisons of classifiers over multiple data sets. *Journal of Machine Learning Research*, v. 7, p. 1–30, 2006.
- DERRAC, J.; GARCÍA, S.; MOLINA, D.; HERRERA, F. A practical tutorial on the use of nonparametric statistical tests as a methodology for comparing evolutionary and swarm intelligence algorithms. *Swarm and Evolutionary Computation*, v. 1, n. 1, p. 3–18, 2011.
- DUNN, O. J. Multiple comparisons using rank sums. *Technometrics*, v. 6, n. 3, p. 241–252, 1964.
- EIBEN, A. E.; SMITH, J. E. *Introduction to Evolutionary Computing*. 2. ed. Berlin: Springer, 2015.
- GOLDBERG, D. E. *Genetic Algorithms in Search, Optimization and Machine Learning*. Reading: Addison-Wesley, 1989.
- GOLDBERG, D. E.; LINGLE, R. Alleles, loci, and the traveling salesman problem. In: *Proceedings of the 1st International Conference on Genetic Algorithms*, p. 154–159, 1985.
- GLOVER, F. Tabu Search — Part I. *ORSA Journal on Computing*, v. 1, n. 3, p. 190–206, 1989.
- GLOVER, F. Tabu Search — Part II. *ORSA Journal on Computing*, v. 2, n. 1, p. 4–32, 1990.
- HOLLAND, J. H. *Adaptation in Natural and Artificial Systems*. Ann Arbor: University of Michigan Press, 1975.
- HOLM, S. A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, v. 6, n. 2, p. 65–70, 1979.
- IMAN, R. L.; DAVENPORT, J. M. Approximations of the critical region of the Friedman statistic. *Communications in Statistics — Theory and Methods*, v. 9, n. 6, p. 571–595, 1980.
- KRUSKAL, W. H.; WALLIS, W. A. Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association*, v. 47, n. 260, p. 583–621, 1952.
- REEVES, C. R. A genetic algorithm for flowshop sequencing. *Computers & Operations Research*, v. 22, n. 1, p. 5–13, 1995.
- RUIZ, R.; MAROTO, C.; ALCARAZ, J. Two new robust genetic algorithms for the flowshop scheduling problem. *Omega*, v. 34, n. 5, p. 461–476, 2006.
- TAILLARD, É. Some efficient heuristic methods for the flow shop sequencing problem. *European Journal of Operational Research*, v. 47, n. 1, p. 65–74, 1990.
- TAILLARD, É. Robust taboo search for the quadratic assignment problem. *Parallel Computing*, v. 17, n. 4–5, p. 443–455, 1991.
- VARGHA, A.; DELANEY, H. D. A critique and improvement of the CL common language effect size statistics of McGraw and Wong. *Journal of Educational and Behavioral Statistics*, v. 25, n. 2, p. 101–132, 2000.
