# Relatório Técnico — Algoritmo Genético e Comparação Estatística dos 8 Métodos

**Flowshop permutacional com setup dependente de família (4 máquinas, custo de atraso R$ 600/h e de antecipação R$ 180/h)**

Este relatório repete, para o **Algoritmo Genético (AG)**, os passos aplicados à Busca Tabu em `relatorio_busca_tabu_estatistica.md`: implementação em arquivo novo, verificação, piloto de parâmetros, execução única, 30 replicações, comparação com o mesmo tempo, testes de hipótese e revisão independente.

---

## 1. Resumo Executivo

**Nenhum arquivo existente foi alterado.** Isso inclui o código original e também os arquivos da etapa da Busca Tabu; os hashes MD5 foram conferidos antes e depois. O AG e seus experimentos estão em arquivos novos que apenas importam o avaliador, as construtivas e as funções estatísticas já validadas.

1. **AG implementado e verificado.**
   - Representação por permutação, torneio binário, cruzamento PMX, mutação por inserção, elitismo e rejeição de clones.
   - Os operadores conferem com os exemplos de livro-texto calculados à mão e passaram em 20.000 testes de propriedade.
   - No cenário 1, o AG encontrou o ótimo da enumeração completa em 10 de 10 sementes.
2. **Piloto.** O cruzamento **PMX** foi muito superior ao **OX** em todas as combinações testadas: RPD médio de 0,9% a 4,8%, contra 9,2% a 9,4%. A configuração escolhida foi P = 100, pm = 0,3 e parada em 200n gerações ou 50n gerações sem melhora.
3. **Experimento principal** (cada método na sua configuração própria; 30 replicações; agora com 1.200 execuções):
   - O AG atingiu o ótimo em **119/150 (EDD) e 113/150 (RCL)** execuções. É significativamente **melhor que o SA** nos cenários 2, 4 e 5.
   - É significativamente **pior que a Busca Tabu e o GRASP** no cenário 3 (13/30 contra 30/30), e no cenário 5 na variante RCL.
   - O AG é **2 a 3 vezes mais lento que a Busca Tabu** (tempo mediano de 0,26 s a 2,75 s), com diferença significativa nos 5 cenários.
4. **Mesmo tempo** (o tempo mediano T da Busca Tabu, com limite real de tempo para o AG):
   - **O AG é o pior dos 8 métodos:** 30/90 e 26/90 execuções no ótimo, contra 90/90 da Busca Tabu, 62–64/90 do SA e 48–50/90 do GRASP.
   - A Busca Tabu é significativamente melhor que o AG nos três cenários. No teste pareado a partir da mesma solução inicial, o AG nunca terminou melhor que a Busca Tabu.
5. **Efeito da inclusão do AG nos testes anteriores.**
   - No experimento principal, nenhuma das 120 decisões anteriores (Dunn e Fisher) mudou.
   - No experimento de tempo igual, **10 das 90 decisões perderam a significância no Dunn/Fisher.** A causa principal é que o Dunn calcula os postos com todos os grupos juntos.
   - Pelo teste de robustez **Mann-Whitney par a par com Holm**, cujos postos não dependem dos outros métodos, **nenhuma decisão anterior se perde** (§6.3).
6. **Conclusão inalterada:** a **Busca Tabu** continua sendo o método mais efetivo. O AG, na forma "pura" (sem busca local), fica entre o GRASP/BT e o SA quando cada um usa sua própria configuração, e fica em último quando o tempo é igual.

---

## 2. O Algoritmo Genético

### 2.1 Desenho

| Componente | Escolha | Justificativa / referência |
| :--- | :--- | :--- |
| Representação | Permutação das OPs | Natural para o flowshop permutacional (Reeves, 1995) |
| População inicial (P = 100) | 1 indivíduo semente (EDD ou RCL, como nos outros métodos), 25% gerados pela RCL (α = 0,3) e o restante por permutações aleatórias, sem repetições | Semente de boa qualidade com diversidade (Reeves, 1995; Ruiz, Maroto & Alcaraz, 2006) |
| Seleção | Torneio binário | Pressão seletiva moderada (Goldberg, 1989) |
| Cruzamento (pc = 0,9) | **PMX** (Goldberg & Lingle, 1985), com 2 filhos | Preserva a **posição** absoluta dos genes, que importa porque o custo depende de quando cada OP termina em relação ao seu prazo. Venceu o OX no piloto. |
| Mutação (pm = 0,3 por filho) | Inserção: retira uma OP e a reinsere em outra posição | É a vizinhança mais eficaz no PFSP (Reeves, 1995; Ruiz et al., 2006) |
| Substituição | Geracional com elitismo (os 2 melhores passam intactos) | Garante que o melhor custo nunca piore |
| Controle de diversidade | Um filho idêntico a alguém da nova população é mutado de novo (até 5 vezes) ou descartado | Evita a convergência prematura por clones (Ruiz et al., 2006) |
| Parada | 200n gerações, 50n gerações sem melhora ou limite de tempo opcional | Escala com o tamanho da instância |

O AG não usa busca local. É um AG "puro", que permite medir o efeito do mecanismo evolutivo isolado. Versões híbridas (meméticas), com VND aplicado aos filhos, costumam ser mais fortes; isso fica como possível extensão.

### 2.2 Arquivos novos

| Arquivo | Função |
| :--- | :--- |
| `teste/algoritmo_genetico.py` | O AG. Retorna `(sequência, custo, avaliações, log)`, como os outros métodos, e reaproveita a proteção contra o cache por `id(dados)` |
| `teste/verifica_algoritmo_genetico.py` | Bateria de verificações G1–G6 |
| `teste/piloto_algoritmo_genetico.py` | Piloto de parâmetros em 2 rodadas |
| `teste/executa_algoritmo_genetico.py` | Execução única, com logs, Gantt e tabelas PNG. Não apaga nada; a tabela anterior é guardada como `*_antes_algoritmo_genetico.png` |
| `teste/experimento_estatistico_ag.py` | 30 replicações e o experimento com tempo igual. Não altera os experimentos anteriores: gera arquivos combinados em `com_ag/` |
| `teste/analise_estatistica_com_ag.py` | Testes com os 8 métodos. Importa `analise_estatistica.py` sem editá-lo e só troca, em tempo de execução, a lista de métodos, os rótulos, as cores e as pastas. Acrescenta o teste de robustez Mann-Whitney + Holm e os pareados do AG |

### 2.3 Verificação (`verifica_algoritmo_genetico.py`, 32 verificações)

| Verificação | Resultado |
| :--- | :--- |
| **G1** OX e PMX contra os exemplos de Eiben & Smith (p1 = 1..9; p2 = 9 3 7 8 2 6 5 1 4; segmento 4–7) | OX = 3 8 2 4 5 6 7 1 9 e PMX = 9 3 2 4 5 6 7 1 8, iguais aos valores esperados |
| **G2** 20.000 testes aleatórios (n = 2 a 25) | 0 erros: os filhos são permutações; o OX preserva o segmento e a ordem relativa de p2; o PMX preserva o segmento e copia de p2 as posições livres; a mutação move exatamente uma OP |
| **G3** Execução nos 5 cenários | Solução válida e custo conferido por `avaliar_sequencia`; o melhor custo nunca piora; a população nunca tem clones; os custos guardados conferem com os recalculados |
| **G4** Reprodutibilidade | Mesma semente, mesma solução e mesmas avaliações, nos 5 cenários |
| **G5** Cenário 1: força bruta (8!) | Ótimo de R$ 7.920,00, igual ao do B&B; o AG o encontra em 10 de 10 sementes |
| **G6** Limite de tempo | Parou por tempo em 0,200 s e em 0,500 s (limites de 0,2 s e 0,5 s) |

### 2.4 Piloto de parâmetros (sementes 101–105; cenários 3, 4 e 5; 2 construtivas)

**Rodada 1: 8 combinações, 240 execuções.**

| Configuração | RPD médio | Execuções no ótimo | Tempo médio |
| :--- | :---: | :---: | :---: |
| **P = 100, pm = 0,3, PMX** | **1,29%** | **60,0%** | 1,77 s |
| P = 50, pm = 0,3, PMX | 2,14% | 46,7% | 0,95 s |
| P = 50, pm = 0,8, PMX | 3,71% | 16,7% | 1,34 s |
| P = 100, pm = 0,8, PMX | 4,81% | 16,7% | 3,02 s |
| OX (4 combinações) | 9,17% a 9,41% | 0% a 3,3% | 1,16 s a 3,07 s |

**Rodada 2: refinamento em torno da melhor, com PMX.**

| Configuração | RPD médio | Execuções no ótimo | Tempo médio |
| :--- | :---: | :---: | :---: |
| P = 200, pm = 0,3 | 0,90% | 70,0% | 3,55 s |
| P = 200, pm = 0,1 | 1,05% | 63,3% | 3,19 s |
| P = 100, pm = 0,1 | 1,27% | 60,0% | 1,74 s |
| **P = 100, pm = 0,3 (escolhida)** | **1,29%** | **60,0%** | **1,68 s** |

A configuração P = 200 foi um pouco melhor, mas com **o dobro do tempo**. Entre pm = 0,1 e pm = 0,3 com P = 100 houve empate (60% e RPD de 1,27% contra 1,29%), então a escolha de pm = 0,3 foi arbitrária. Preferi P = 100, pm = 0,3, porque coloca o AG na mesma faixa de tempo da Busca Tabu (cerca de 1 s). Mesmo que a escolha tivesse sido P = 200, o experimento de tempo igual (§5) daria ao AG o mesmo tempo dos demais, e nele o tamanho da população não muda a conclusão: com tempo fixo, população maior significa menos gerações. Como na Busca Tabu, o piloto usou as mesmas instâncias do experimento, com sementes diferentes.

---

## 3. Execução Única no Formato do Projeto (semente 1)

| Cenário | EDD + AG | RCL (α = 0,3) + AG | Ótimo (B&B) |
| :---: | :---: | :---: | :---: |
| 1 (8 OPs) | R$ 7.920,00 (0,26 s) | R$ 7.920,00 (0,26 s) | R$ 7.920,00 |
| 2 (12 OPs) | R$ 20.790,00 (0,57 s) | R$ 20.790,00 (0,69 s) | R$ 20.790,00 |
| 3 (15 OPs) | R$ 42.570,00 (0,88 s) | R$ 43.200,00 (0,96 s) | R$ 42.570,00 |
| 4 (25 OPs) | R$ 41.040,00 (2,24 s) | R$ 44.280,00 (2,03 s) | R$ 41.040,00 |
| 5 (20 OPs) | R$ 44.460,00 (1,62 s) | R$ 44.460,00 (2,51 s) | R$ 44.460,00 |

Os logs e os Gantts estão em `resultados/cenario_N/*algoritmo_genetico*`. As tabelas `tabela_comparativa_cenario_N.png` foram regeneradas com BT e AG, pelo `gera_tabela_cenario.py` original e sem alteração no código.

---

## 4. Experimento Principal: 30 Replicações (8 Métodos)

**RPD médio · % de execuções no ótimo · tempo mediano (s):**

| Método | C1 | C2 | C3 | C4 | C5 | Global no ótimo |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,00% · 100% · 0,125 | 0,00% · 100% · 0,950 | 0,13% · 90% · 1,502 | 0,00% · 100% · 20,782 | 0,00% · 100% · 9,535 | 147/150 |
| GRASP α=0,7 | 0,00% · 100% · 0,176 | 0,00% · 100% · 0,980 | 0,00% · 100% · 2,110 | 0,00% · 100% · 44,442 | 0,00% · 100% · 15,357 | 150/150 |
| SA (EDD) | 0,00% · 100% · 0,032 | 0,76% · 60% · 0,042 | 1,06% · 37% · 0,044 | 8,21% · 17% · 0,076 | 4,37% · 23% · 0,055 | 71/150 |
| SA (RCL) | 0,00% · 100% · 0,032 | 1,00% · 47% · 0,046 | 1,48% · 27% · 0,052 | 9,62% · 3% · 0,077 | 5,15% · 20% · 0,062 | 59/150 |
| Busca Tabu (EDD) | 0,00% · 100% · 0,019 | 0,00% · 100% · 0,139 | 0,00% · 100% · 0,308 | 0,00% · 100% · 1,028 | 0,00% · 100% · 0,876 | 150/150 |
| Busca Tabu (RCL) | 0,00% · 100% · 0,020 | 0,00% · 100% · 0,127 | 0,00% · 100% · 0,288 | 0,00% · 100% · 1,133 | 0,00% · 100% · 0,826 | 150/150 |
| **Alg. Genético (EDD)** | 0,00% · 100% · 0,256 | 0,07% · 97% · 0,613 | 0,85% · 43% · 1,015 | 0,86% · 80% · 2,589 | 1,03% · 77% · 1,732 | **119/150** |
| **Alg. Genético (RCL)** | 0,00% · 100% · 0,259 | 0,00% · 100% · 0,535 | 0,82% · 43% · 0,981 | 1,45% · 73% · 2,750 | 1,35% · 60% · 1,418 | **113/150** |

Nas 300 execuções, o AG parou sempre pelo critério de 50n gerações sem melhora. As medianas foram de 405 (C1) a 1.956 (C4) gerações, com o melhor encontrado na geração mediana 5 (C1) a 706 (C4).

![RPD com 8 métodos](resultados_estatisticos/com_ag/figuras/boxplot_rpd_por_cenario.png)

![Taxa de acerto com 8 métodos](resultados_estatisticos/com_ag/figuras/taxa_otimo.png)

### 4.1 Testes de hipótese (α = 0,05; Holm sobre os 28 pares de cada cenário)

| Cenário | Kruskal-Wallis H (gl = 7) | p | ε² |
| :---: | :---: | :---: | :---: |
| 1 | — (todas as 240 execuções no ótimo) | — | — |
| 2 | 92,20 | 4,4 × 10⁻¹⁷ | 0,386 |
| 3 | 101,60 | 5,0 × 10⁻¹⁹ | 0,425 |
| 4 | 171,29 | 1,3 × 10⁻³³ | 0,717 |
| 5 | 128,71 | 1,2 × 10⁻²⁴ | 0,539 |

**Dunn-Holm nas comparações com o AG (qualidade):**

| Cenário | AG melhor que | AG pior que | Sem diferença significativa |
| :---: | :--- | :--- | :--- |
| 2 | SA (EDD) e SA (RCL), as 2 variantes; A12 de 0,68 a 0,77 | — | GRASP, BT |
| 3 | — | GRASP α=0,3, GRASP α=0,7, BT (EDD) e BT (RCL), as 2 variantes; A12 de 0,76 a 0,78 | SA |
| 4 | SA (EDD) e SA (RCL), as 2 variantes; A12 de 0,86 a 0,96 | — | GRASP, BT (no Fisher, 22–24/30 contra 30/30 também não é significativo após Holm) |
| 5 | SA, as 2 variantes; A12 de 0,75 a 0,82 | GRASP e BT, só a variante RCL; A12 = 0,70 | GRASP e BT × AG (EDD) |

Neste quadro, o A12 é sempre expresso a favor do método melhor do par.

**Robustez (Mann-Whitney par a par + Holm).** O teste confirma todas as diferenças acima. Ele acrescenta uma: o AG (RCL) também é pior que GRASP e BT no cenário 4 (p de Holm = 0,044; 22/30 contra 30/30). O **teste exato de Fisher** da taxa de acerto confirma o mesmo padrão: AG > SA nos cenários 2, 4 e 5; GRASP e BT > AG no cenário 3 (as duas variantes) e no cenário 5 (variante RCL).

**Teste pareado AG (RCL) × Busca Tabu (RCL).** As duas partem da mesma solução inicial em cada semente (conferido em 100% dos pares):

| Cenário | AG melhor | BT melhor | Empates | Wilcoxon p exato |
| :---: | :---: | :---: | :---: | :---: |
| 3 | 0 | 17 | 13 | < 0,0001 |
| 4 | 0 | 8 | 22 | 0,0078 |
| 5 | 0 | 12 | 18 | 0,0005 |

**Teste pareado AG (RCL) × SA (RCL).** O AG foi melhor em 16, 18, 28 e 22 das sementes (C2 a C5) e pior em 0, 7, 1 e 2. Os p exatos foram < 0,0001, 0,042, < 0,0001 e < 0,0001.

**Tempo.**
- A BT foi mais rápida que o AG em 18 dos 20 pares BT × AG (A12 de 0,96 a 1,00). As exceções sem significância foram BT (EDD) × AG (RCL) no C2 e BT (RCL) × AG (EDD) no C4.
- O AG foi mais rápido que o GRASP α = 0,7 nos cenários 2 a 5, e mais lento que o GRASP α = 0,3 no cenário 1.

**Friedman global** (5 blocos):
- Os postos médios do RPD foram: GRASP α = 0,7 e as duas BT com 2,90; GRASP α = 0,3 com 3,30; AG (RCL) com 4,90; AG (EDD) com 5,30; SA (EDD) com 6,50; SA (RCL) com 7,30.
- χ²(7) = 26,08 (p = 0,0005); com a correção de Iman-Davenport, F(7,28) = 11,70 (p < 0,0001).
- A diferença crítica de Nemenyi é CD = 4,70 e nenhum par a supera; com só 5 blocos, o poder é baixo.

![Diagrama de diferença crítica com 8 métodos](resultados_estatisticos/com_ag/figuras/diferenca_critica_nemenyi.png)

---

## 5. Experimento com o Mesmo Tempo

O AG recebeu um **limite real de tempo** igual a T, o tempo mediano da BT em cada cenário: 0,315 s (C3), 1,037 s (C4) e 0,882 s (C5), contando a construtiva. É o mesmo T dado ao GRASP e ao SA no experimento anterior. As 180 execuções pararam pelo limite de tempo, e os tempos medianos ficaram em 0,316 s, 1,038 s e 0,883 s.

| Método | C3: RPD · % ótimo | C4: RPD · % ótimo | C5: RPD · % ótimo | Global no ótimo |
| :--- | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,89% · 30% | 2,14% · 57% | 0,76% · 80% | 50/90 |
| GRASP α=0,7 | 0,51% · 60% | 3,98% · 33% | 1,22% · 67% | 48/90 |
| SA (EDD) | 0,28% · 73% | 1,77% · 60% | 0,67% · 80% | 64/90 |
| SA (RCL) | 0,30% · 77% | 1,86% · 53% | 0,94% · 77% | 62/90 |
| Busca Tabu (EDD) | 0,00% · 100% | 0,00% · 100% | 0,00% · 100% | 90/90 |
| Busca Tabu (RCL) | 0,00% · 100% | 0,00% · 100% | 0,00% · 100% | 90/90 |
| **Alg. Genético (EDD)** | 1,29% · 20% | 2,72% · 43% | 2,68% · 37% | **30/90** |
| **Alg. Genético (RCL)** | 1,53% · 17% | 3,94% · 30% | 1,93% · 40% | **26/90** |

**Testes:**
- **Kruskal-Wallis:** rejeita a igualdade nos três cenários (H = 118,71, 63,69 e 57,12; p < 10⁻⁹).
- **BT × AG:** a BT é significativamente melhor que as duas variantes do AG nos três cenários, no Dunn-Holm (A12 de 0,78 a 0,92) e no Fisher.
- **Outros métodos × AG:** no cenário 3, o SA (as duas variantes) e o GRASP α = 0,7 superam as duas variantes do AG, e o GRASP α = 0,3 supera o AG (RCL). No cenário 5, o GRASP α = 0,3 e o SA (EDD) superam as duas variantes do AG, e o SA (RCL) supera o AG (EDD). No cenário 4, só a BT difere do AG.
- **Teste pareado AG (RCL) × BT (RCL):** a BT foi melhor em 25, 21 e 18 sementes e o AG em nenhuma (p exato < 0,0001 nos três cenários).
- **Teste pareado AG (RCL) × SA (RCL):** o SA foi melhor (p exato < 0,0001 no C3 e 0,009 no C4; no C5, p = 0,085, não significativo).

**Leitura.** Com tempo curto, o AG é o método menos eficiente. Uma população de 100 indivíduos explora muitas regiões em paralelo, mas sem busca local refina devagar. A Busca Tabu, que concentra o esforço numa trajetória guiada pela vizinhança, chega ao ótimo dentro do mesmo tempo.

![RPD com tempo igual](resultados_estatisticos/orcamento_igual/com_ag/figuras/boxplot_rpd_por_cenario.png)

---

## 6. Efeito da Inclusão do AG nas Conclusões Anteriores

### 6.1 Linhas antigas preservadas

Os arquivos combinados (`com_ag/replicacoes.csv` e `orcamento_igual/com_ag/replicacoes.csv`) contêm as 900 e as 540 execuções anteriores **idênticas**, conferidas linha a linha, mais as do AG. Os arquivos da etapa anterior não foram modificados.

### 6.2 Experimento principal

Das 60 decisões de Dunn-Holm e das 60 de Fisher-Holm entre os 6 métodos anteriores, **nenhuma mudou** com 8 métodos.

### 6.3 Experimento de tempo igual

**No Dunn e no Fisher, com Holm sobre 28 pares, 10 decisões deixaram de ser significativas:**

| Cenário | Par | p Holm com 6 métodos | p Holm com 8 métodos | Teste | Mann-Whitney + Holm (8 métodos) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 3 | GRASP α=0,3 × SA (EDD) | 0,0010 | 0,056 | Dunn | 0,0037 (significativo) |
| 3 | GRASP α=0,3 × SA (RCL) | 0,0008 | 0,056 | Dunn | 0,0080 (significativo) |
| 3 | GRASP α=0,7 × BT (EDD/RCL) | 0,0051 | 0,139 | Dunn | 0,0019 (significativo) |
| 4 | SA (EDD) × BT (EDD/RCL) | 0,016 | 0,070 | Dunn | 0,0026 (significativo) |
| 5 | GRASP α=0,7 × BT (EDD/RCL) | 0,0076 | 0,074 | Dunn | 0,016 (significativo) |
| 3 | SA (EDD) × BT (EDD/RCL) | 0,041 | 0,055 | Fisher | 0,027 (significativo) |

As linhas "BT (EDD/RCL)" valem para os dois pares, que têm o mesmo p.

**Por quê** (correção feita após a revisão independente, que separou os dois efeitos):
1. **Causa principal: postos conjuntos do Dunn.** O teste de Dunn calcula os postos com todos os grupos juntos. Ao entrarem os dois AGs, com muitos RPDs altos, os postos e a variância mudam para todos os pares, e o p bruto dos pares antigos cresce até 50 vezes. Usando os postos só dos 6 métodos com Holm sobre 28 pares, os 8 pares de Dunn continuam significativos (p de 0,001 a 0,034).
2. **Efeito secundário: Holm sobre 28 pares em vez de 15.** É a única causa das 2 perdas no Fisher (p de 0,041 para 0,055).

**Teste de robustez.** Para separar a evidência sobre cada par da composição do conjunto, foi acrescentado o **Mann-Whitney bilateral par a par** (postos só com os 2 grupos), com Holm sobre os 28 pares (`mann_whitney_holm.csv`). Nele:
- **Nenhuma** decisão significativa da etapa anterior se perde, nos dois experimentos.
- Os pares SA × BT do cenário 3 com tempo igual passam a ser significativos (p de Holm = 0,027 e 0,044).
- Os dados dos métodos antigos não mudaram, e os tamanhos de efeito A12, que não dependem do conjunto, também não.

**Como relatar.**
- A família principal deste relatório é a dos 8 métodos. Ela foi definida depois de ver os dados; a análise com 6 métodos (etapa anterior) funciona como análise de sensibilidade.
- Nos casos acima, a diferença entre as duas análises é uma **sensibilidade do Dunn à composição do conjunto**, não uma mudança na evidência sobre os métodos antigos. O teste par a par confirma as conclusões anteriores.
- Com tempo igual, na família de 8 métodos:
  - pelo **Mann-Whitney-Holm**, a BT é melhor que o GRASP α = 0,3 (C3, C4), o GRASP α = 0,7 (C3, C4, C5) e o SA, as 2 variantes (C3, C4);
  - pelo **Fisher-Holm**, a BT é melhor que o GRASP α = 0,3 (C3, C4), o GRASP α = 0,7 (C3, C4, C5) e o SA, as 2 variantes (C4);
  - pelo **Dunn-Holm**, a BT é melhor que o GRASP α = 0,3 (C3, C4), o GRASP α = 0,7 (C4) e o SA (RCL) (C4).
- **Testes pareados exatos:** aplicando Holm aos 7 testes pareados testáveis do experimento principal e aos 6 do de tempo igual, todos continuam significativos, exceto o AG × SA do C5 com tempo igual (p = 0,085, que já não era). O caso no limite é o AG (RCL) × SA (RCL) no C3 do experimento principal, com p de Holm = 0,042; com Bonferroni ele não seria significativo.

---

## 7. Comparação com os Resultados Já Obtidos e Conclusão

**Execução única.** Na execução única do AG (semente 1), o resultado foi típico:
- **C3-RCL:** R$ 43.200; 13 das 30 replicações atingem o ótimo.
- **C4-RCL:** R$ 44.280; 22 das 30 replicações atingem o ótimo.
- **C4-EDD e C5:** ótimo, como na maioria das replicações.

A tabela completa está em `com_ag/comparacao_resultados_anteriores.csv`.

**Classificação final** (8 métodos, evidência por cenário com 30 replicações):

| Posição | Método | Qualidade (configuração própria) | Qualidade (tempo igual) | Tempo |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Busca Tabu** (EDD ou RCL) | 300/300 no ótimo | 180/180 no ótimo | 0,02–1,1 s |
| 2 | **GRASP** (α = 0,7 / α = 0,3) | 150/150 / 147/150 | 48/90 / 50/90 | 0,13–44 s (o mais caro) |
| 3 | **Algoritmo Genético** (EDD / RCL) | 119/150 / 113/150 | 30/90 / 26/90 (o pior) | 0,26–2,75 s |
| 4 | **Simulated Annealing** (EDD / RCL) | 71/150 / 59/150 | 64/90 / 62/90 | 0,03–0,08 s (o mais rápido) |

A ordem entre AG e SA depende do critério:
- Na configuração própria, o AG supera o SA em qualidade nos cenários 2, 4 e 5, mas usa de 12 a 34 vezes mais tempo (comparando tempos medianos).
- Com o mesmo tempo, o SA supera o AG.

**Recomendação.** A **Busca Tabu** continua sendo a recomendada. Se o AG for usado, a principal melhoria sugerida pela literatura é torná-lo **híbrido**, aplicando uma busca local (por exemplo, inserção ou VND) aos melhores filhos (Ruiz et al., 2006). Isso deve ser feito em código novo e avaliado com o mesmo protocolo.

**Ressalvas:**
- **Viés de ajuste nos dois sentidos:** o piloto usou os mesmos cenários 3–5 do experimento, com sementes diferentes; por outro lado, descartar P = 200 desfavorece o AG.
- **Desenho do tempo igual:** o AG recebeu um limite rígido de tempo T, enquanto GRASP e SA receberam parâmetros calibrados para durar cerca de T; os tempos medidos ficaram equivalentes.
- **Reprodutibilidade:** as execuções com limite de tempo não são reproduzíveis linha a linha, porque o número de gerações depende da velocidade da máquina naquele momento. Ao reexecutar 3 linhas, a revisão viu o número de gerações variar e um custo mudar (C5-EDD, semente 23: R$ 47.310 → R$ 47.010). As execuções do experimento principal são reproduzíveis exatamente (5 de 5 conferidas).
- **Eficiência do AG:** cerca de 1/6 das avaliações repete indivíduos da geração anterior; um cache de custos aceleraria o AG sem mudar a busca, o que o favoreceria no experimento de tempo igual.
- Os tempos dependem da máquina, e o "ótimo" é o semiativo.

---

## 8. Reprodução

A partir de `teste/`:

```
python verifica_algoritmo_genetico.py           # 32 verificações (~20 s)
python piloto_algoritmo_genetico.py 2 1         # piloto, rodada 1
python piloto_algoritmo_genetico.py 2 2         # piloto, rodada 2
python executa_algoritmo_genetico.py            # execução única, logs, Gantt e tabelas
python experimento_estatistico_ag.py principal 2   # 300 execuções (~3,5 min)
python experimento_estatistico_ag.py orcamento 1   # 180 execuções com limite de tempo (~2,5 min)
python analise_estatistica_com_ag.py principal
python analise_estatistica_com_ag.py orcamento
```

---

## Referências

- EIBEN, A. E.; SMITH, J. E. *Introduction to Evolutionary Computing*. 2. ed. Berlin: Springer, 2015.
- GOLDBERG, D. E. *Genetic Algorithms in Search, Optimization and Machine Learning*. Reading: Addison-Wesley, 1989.
- GOLDBERG, D. E.; LINGLE, R. Alleles, loci, and the traveling salesman problem. In: *Proceedings of the 1st International Conference on Genetic Algorithms*, p. 154–159, 1985.
- DAVIS, L. Applying adaptive algorithms to epistatic domains. In: *Proceedings of IJCAI 85*, p. 162–164, 1985.
- HOLLAND, J. H. *Adaptation in Natural and Artificial Systems*. Ann Arbor: University of Michigan Press, 1975.
- REEVES, C. R. A genetic algorithm for flowshop sequencing. *Computers & Operations Research*, v. 22, n. 1, p. 5–13, 1995.
- RUIZ, R.; MAROTO, C.; ALCARAZ, J. Two new robust genetic algorithms for the flowshop scheduling problem. *Omega*, v. 34, n. 5, p. 461–476, 2006.
- As referências estatísticas (Kruskal-Wallis, Dunn, Holm, Vargha-Delaney, Friedman, Iman-Davenport, Demšar, Derrac et al.) são as mesmas de `relatorio_busca_tabu_estatistica.md`.
