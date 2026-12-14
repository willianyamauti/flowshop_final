# Relatório Técnico — Parte Final: Busca Tabu e Comparação Estatística dos Métodos

**Flowshop permutacional com setup dependente de família (4 máquinas, custo de atraso R$ 600/h e de antecipação R$ 180/h)**

---

## 1. Resumo Executivo

Esta etapa acrescentou ao projeto a meta-heurística **Busca Tabu (BT)** e comparou estatisticamente todos os métodos. **Nenhum arquivo de código existente foi alterado:** os 7 arquivos originais têm o mesmo hash MD5 de antes. Todo o trabalho está em arquivos novos que apenas *importam* o avaliador, as construtivas e as meta-heurísticas já existentes.

Principais resultados:

1. **Busca Tabu.** Foi implementada com melhor vizinho admissível sobre Inserção, Swap e Bloco, atributo tabu (OP, posição), duração tabu sorteada e aspiração por objetivo. Atingiu o **ótimo certificado pelo Branch-and-Bound em 300 de 300 execuções** do experimento principal (5 cenários × 2 construtivas × 30 sementes), com tempo mediano de **0,02 s a 1,1 s** por execução.
2. **Experimento principal** (cada método na configuração já usada no projeto; 30 replicações; 900 execuções):
   - A **Busca Tabu e o GRASP não diferem estatisticamente em qualidade** em nenhum cenário (Dunn-Holm, p ajustado = 1,00).
   - A Busca Tabu é **significativamente mais rápida que o GRASP** nos 5 cenários: cerca de 5×, 20× e 11× mais rápida que o GRASP α = 0,3 nos cenários 3, 4 e 5 (BT a partir da EDD).
   - O **Simulated Annealing (SA)** é significativamente pior que BT e GRASP nos cenários 2 a 5 (Kruskal-Wallis com p < 10⁻¹², efeitos A12 de 0,70 a 0,98).
3. **Experimento com tempo igual.** GRASP e SA recebem, por cenário, o tempo mediano T de que a Busca Tabu precisa. Com esse tempo, a **Busca Tabu tem 100% de acerto (90/90)**, contra 53–56% do GRASP e 69–71% do SA.
   - **Contra o GRASP:** a BT é significativamente melhor que as duas configurações nos cenários 3 e 4 e que o GRASP α = 0,7 no cenário 5.
   - **Contra o SA:** a BT é significativamente melhor que as duas configurações no cenário 4. No cenário 3, a diferença na taxa de acerto é significativa só contra o SA (EDD).
   - A vantagem do GRASP sobre o SA no experimento principal vem do orçamento: o GRASP recebe de 4,5 a 579 vezes mais avaliações. Com tempo igual, essa vantagem desaparece (cenários 4 e 5) ou se inverte (cenário 3, SA > GRASP α = 0,3).
   - **BT com tempo limitado:** com metade do tempo (T/2) dado aos outros métodos, a BT ainda é significativamente melhor que os quatro GRASP/SA nos cenários 3 e 4, mas no cenário 5 a diferença deixa de ser significativa (25–27 de 30). Com T/4, a vantagem diminui mais (§7.1).
   - **BT a partir de permutações aleatórias:** 150 de 150 execuções no ótimo, nos 5 cenários (§7.2).
4. **Recomendação.** Pelas evidências estatísticas, o método mais efetivo nestes 5 cenários é a **Busca Tabu** (com partida EDD + Setup para a operação diária). Ela teve qualidade idêntica à do GRASP, que era o melhor método anterior, com uma fração do tempo, e foi a mais robusta ao ponto de partida. *Ressalvas:* os parâmetros da BT foram escolhidos num piloto nas mesmas instâncias, enquanto GRASP e SA não foram reajustados; e há só 5 instâncias (§9).
5. **Revisão independente.** A revisão confirmou os custos e os números do relatório anterior e a validade do B&B *para o modelo implementado*. Ela também apontou **uma hipótese de modelagem que precisa ser declarada** (cronograma semiativo, §2.1) e **afirmações estatísticas do relatório anterior que não se sustentam** com uma execução por configuração (§2.3). Os dados deste relatório substituem essas afirmações.

---

## 2. Revisão Independente do Projeto

Um agente revisor, que não participou da implementação, auditou todos os arquivos sem alterá-los. O relatório completo está em `revisao/RELATORIO_REVISAO.md`. Os pontos que afetam a análise são estes:

### 2.1 Conferido e correto

- **Dados:** o número de OPs por cenário é 8, 12, 15, 25 e 20 (C1 a C5), e os tempos e datas conferem com os CSV.
- **Custos dos logs:** os 25 custos finais e todos os custos iniciais foram recalculados por um simulador escrito do zero, e todos coincidem. O Gantt (`_calcular_cronograma`) teve diferença zero em 1.000 permutações aleatórias.
- **Branch-and-Bound:** os dois limitantes inferiores são admissíveis. O $LB_{\text{cap}}$ pareia SPT com EDD. O $LB_{\text{indiv}}$ depende de a matriz de setup satisfazer a desigualdade triangular, o que acontece com folga mínima de 0,5 h. O ótimo do B&B coincide com a força bruta no cenário 1 (8! permutações), com um B&B independente no cenário 2 e com a força bruta em 32 de 32 instâncias aleatórias (n = 7 a 9).
- **Números do relatório anterior:** médias, RPD, tempos, nós e a razão 28,3× conferem com os logs.

### 2.2 Hipótese de modelagem a declarar (crítico para a interpretação)

O simulador, o B&B e o MILP constroem **cronogramas semiativos**: cada operação começa o mais cedo possível. Como a antecipação custa R$ 180/h, segurar uma OP de propósito (ociosidade inserida) poderia reduzir o custo da *mesma* sequência; a revisão estimou reduções de 7% a 43% com um LP de temporização. Portanto, **"ótimo global" significa ótimo entre os cronogramas semiativos**. O relatório deve declarar essa hipótese, ou justificá-la pelo enunciado se ele proibir ociosidade intencional. Todas as comparações desta etapa usam a mesma função objetivo, então são justas entre si.

### 2.3 Afirmações do relatório anterior que devem ser revistas

- **"Variância nula", "estabilidade estatística" e "margem de segurança estatística"** (§5.2.3) não podem ser concluídas com **uma** execução por configuração. Os dados da §6 mostram, por exemplo, que o GRASP α = 0,3 atinge o ótimo do cenário 3 em 27 de 30 execuções, e não sempre.
- **"O SA estagnou nos cenários 3, 4 e 5":** na execução única, o SA-EDD atingiu o ótimo no cenário 5. Nas 30 replicações, ele o atinge em 23% das vezes.
- **"28,3× mais rápido":** a razão vem da soma dos tempos. Cenário a cenário, ela varia de 0,025× (nos cenários 1 e 2 o GRASP foi mais lento que o B&B) a 286×.
- **Orçamento computacional desigual:** o SA faz sempre 6.750 avaliações; o GRASP faz de 30 mil a 3,9 milhões (mediana por cenário), isto é, de 4,5 a 579 vezes mais. Por isso foi incluído o experimento com tempo igual (§7).
- **Outros itens menores:** os nós por segundo do B&B no C4 são 39 mil, não 84–108 mil; o operador Bloco não verifica família, ao contrário do que diz o texto; a coluna "Redução %" não é comparável entre métodos que partem de soluções iniciais diferentes.

### 2.4 Bug latente no código original (não afetou os resultados)

O cache `_CACHE_INSTANCIAS` de `heuristicas.py` usa `id(dados)` na chave. Se uma lista de dados de mesmo tamanho for recriada, o Python pode reaproveitar o `id` e o cache devolver a instância antiga. Os resultados existentes não foram afetados, porque os 5 cenários têm tamanhos diferentes. Nos arquivos novos: (i) cada processo carrega cada cenário uma única vez e mantém a lista viva; e (ii) a Busca Tabu confere a instância vinda do cache contra os dados (`_instancia_segura`) e recompila se houver divergência, o que foi testado com um cache adulterado de propósito.

---

## 3. A Meta-heurística Busca Tabu

### 3.1 Desenho do algoritmo

A Busca Tabu (Glover, 1989; 1990) é uma busca local que, a cada iteração, move para o **melhor vizinho admissível, mesmo que ele piore a solução**. Para não voltar a soluções recentes, ela proíbe temporariamente (torna *tabu*) atributos dos movimentos feitos. A versão implementada (`teste/busca_tabu.py`) tem estes componentes:

| Componente | Escolha | Justificativa |
| :--- | :--- | :--- |
| Vizinhanças | Inserção + Swap + Bloco (as mesmas do VND/GRASP/SA) | Comparação justa entre os métodos; a inserção é a vizinhança clássica do PFSP (Taillard, 1990). |
| Estratégia | Melhor vizinho admissível; empate resolvido por sorteio | Aceitar pioras é o que tira a busca de ótimos locais. |
| Atributo tabu | Par (OP, posição). Ao mover, **toda OP que muda de posição** grava (OP, posição antiga). Um vizinho é tabu se alguma OP cai numa posição proibida para ela. | É definido pelo *resultado* do movimento, então movimentos equivalentes não desfazem o passo anterior (ver §3.3). |
| Duração tabu | Sorteada a cada iteração em $[\lfloor n/4 \rceil, \lfloor n/2 \rceil]$ | Duração aleatória reduz ciclos (Taillard, 1991); escolhida no piloto (§3.3). |
| Aspiração | Movimento tabu liberado se gerar custo **menor que o melhor global** | Critério de aspiração por objetivo, padrão na literatura. |
| Parada | $50n$ iterações ou $10n$ iterações seguidas sem melhorar o melhor global | Escala com o tamanho da instância. |
| Avaliação | Incremental exata: reaproveita o cronograma das posições inalteradas e interrompe a avaliação assim que o custo parcial passa do melhor candidato | Os custos parciais só crescem, então o corte nunca descarta um vizinho melhor. O resultado é idêntico ao da avaliação completa (§3.4). |

**Pseudocódigo:**

```
BuscaTabu(π0):
  π ← π0;  π* ← π0;  tabu[op][pos] ← −1;  it ← 0;  sem_melhora ← 0
  enquanto it < 50n e sem_melhora < 10n:
      it ← it + 1
      para cada vizinho π' de π (Inserção, Swap, Bloco):
          tabu?(π') ← ∃ OP que mudou de posição k com tabu[OP][k] ≥ it
          admissível se não tabu, ou se Z(π') < Z(π*)        (aspiração)
      π ← melhor vizinho admissível (empates: sorteio)
      t ← sorteio em [n/4, n/2]
      para cada OP que saiu da posição k:  tabu[OP][k] ← it + t
      se Z(π) < Z(π*):  π* ← π;  sem_melhora ← 0   senão sem_melhora ← sem_melhora + 1
  devolve π*
```

### 3.2 Integração ao projeto (sem editar o código existente)

| Arquivo novo | Função |
| :--- | :--- |
| `teste/busca_tabu.py` | A meta-heurística. Retorna `(sequência, custo, avaliações, log)`, o mesmo formato dos outros métodos. |
| `teste/_compat_gurobi.py` | Permite importar `heuristicas.py` em máquinas sem o Gurobi. Se o Gurobi estiver instalado, não faz nada. |
| `teste/verifica_busca_tabu.py` | Bateria de verificações V1–V5 (§3.4). |
| `teste/piloto_busca_tabu.py` | Piloto de escolha da duração tabu. |
| `teste/executa_busca_tabu.py` | Execução única nos 5 cenários, com log e Gantt no formato do projeto e atualização das tabelas PNG. Ao contrário de `executa_grasp_sa.py`, **não apaga** logs anteriores. |
| `teste/experimento_estatistico.py` | 30 replicações de todos os métodos estocásticos. |
| `teste/experimento_orcamento_igual.py` | Experimento complementar com tempo igual. |
| `teste/experimento_bt_robustez.py` | BT com tempo limitado (T/2, T/4), partidas aleatórias e contagem de trajetórias distintas. |
| `teste/analise_estatistica.py` | Testes de hipótese, tabelas e gráficos. |

### 3.3 Escolha de parâmetros e uma correção registrada

O piloto usou as sementes 101 a 105, que não entram no experimento, nos cenários 3, 4 e 5, com as duas construtivas.

- **Primeira versão do atributo.** O tabu marcava só a OP "principal" do movimento. Com essa versão, a busca **ciclava**: no cenário 2 alternava entre R$ 21.390 e R$ 21.210 (ciclo de período 2), e a duração tabu quase não alterava o resultado (ótimo em 33–38% das execuções do piloto, para qualquer duração). A causa é que movimentos diferentes geram o mesmo vizinho: por exemplo, a inserção i→i+1 equivale à inserção i+1→i, e um Bloco equivale a uma inserção. Assim, a busca desfazia o passo anterior por outro caminho.
- **Versão final.** O atributo passou a valer para todas as OPs que mudam de posição. Com ele, a duração tabu passou a importar:

| Duração tabu | RPD médio | Execuções no ótimo | Tempo médio (s) |
| :--- | :---: | :---: | :---: |
| U[1, 3] | 2,02% | 70,0% | 0,76 |
| U[2, 5] | 1,03% | 86,7% | 0,82 |
| **U[n/4, n/2] (escolhida)** | **0,00%** | **100,0%** | 0,81 |
| U[5, 10] | 0,00% | 100,0% | 0,78 |
| U[n/2, n] | 0,11% | 96,7% | 1,03 |

As durações U[n/4, n/2] e U[5, 10] empataram. Foi escolhida a primeira porque acompanha o tamanho da instância. *Limitação:* como só existem 5 instâncias, o piloto foi feito nas mesmas instâncias do experimento, embora com sementes diferentes. Os arquivos estão em `resultados_estatisticos/piloto/`.

### 3.4 Verificação da implementação (`verifica_busca_tabu.py`)

| Verificação | Resultado |
| :--- | :--- |
| **V1** Avaliação incremental × avaliador oficial (`_avaliar_indices`), todos os vizinhos de 5 sequências aleatórias por cenário (15.725 vizinhos) | Erro máximo = 0 |
| **V2** Conjunto de vizinhos da BT × vizinhos de `gerar_vizinhos_insercao/swap/bloco` | Idênticos nos 5 cenários. A BT só elimina duplicatas: por exemplo, 1.404 movimentos contra 1.452 no C4, para 1.336 vizinhos distintos. |
| **V3** BT rápida × referência com a mesma geração de movimentos, mas avaliação completa, sem prefixos nem cortes; mesma semente | Trajetória idêntica, iteração por iteração, nos 5 cenários e 2 sementes |
| **Teste independente** do revisor: BT ingênua escrita do zero (simulador, vizinhos e lista tabu próprios) × BT rápida, 42 instâncias aleatórias (n = 3 a 9, com prazos iguais para forçar empates, 23 aspirações e 383 iterações com todos os vizinhos tabu) | 42/42 trajetórias, custos e sequências idênticos |
| **V4** Solução é permutação válida e o custo confere com `avaliar_sequencia` | OK em todos os casos |
| **V5** Cenário 1: enumeração completa (8! = 40.320) | Ótimo = R$ 7.920,00 (igual ao B&B); a BT o encontra em 10 de 10 sementes |

Além disso, a cada uma das 900 execuções do experimento, o custo devolvido por **qualquer** método é recalculado por `avaliar_sequencia` e a sequência é conferida como permutação. Nenhuma execução falhou nessa conferência.

### 3.5 Execução única no formato do projeto (semente 1)

| Cenário | EDD + BT | RCL (α = 0,3) + BT | Ótimo (B&B) |
| :---: | :---: | :---: | :---: |
| 1 (8 OPs) | R$ 7.920,00 (0,02 s) | R$ 7.920,00 (0,03 s) | R$ 7.920,00 |
| 2 (12 OPs) | R$ 20.790,00 (0,13 s) | R$ 20.790,00 (0,12 s) | R$ 20.790,00 |
| 3 (15 OPs) | R$ 42.570,00 (0,42 s) | R$ 42.570,00 (0,43 s) | R$ 42.570,00 |
| 4 (25 OPs) | R$ 41.040,00 (1,43 s) | R$ 41.040,00 (1,61 s) | R$ 41.040,00 |
| 5 (20 OPs) | R$ 44.460,00 (0,97 s) | R$ 44.460,00 (1,60 s) | R$ 44.460,00 |

Os logs e os Gantts estão em `resultados/cenario_N/*busca_tabu*`. As tabelas `tabela_comparativa_cenario_N.png` foram regeneradas com a BT incluída, e a versão anterior de cada uma foi guardada como `tabela_comparativa_cenario_N_antes_busca_tabu.png`.

---

## 4. Delineamento Experimental

- **Métodos** (configurações idênticas às de `executa_grasp_sa.py`, mais a BT):
  - GRASP α = 0,3 e α = 0,7 (100 iterações, VND Inserção + Swap + Bloco, iteração 0 a partir da RCL de mesmo α);
  - SA a partir da EDD e SA a partir da RCL α = 0,3 (auto-calibrado, resfriamento 0,95, L = 50);
  - BT a partir da EDD e BT a partir da RCL α = 0,3.
- **O B&B não foi reexecutado.** Ele é determinístico e seus ótimos estão certificados nos logs. A revisão o validou de forma independente (§2.1), e ele serve como referência do RPD.
- **Replicações:** 30 por método e por cenário (900 execuções), número usual em comparações de meta-heurísticas (Arcuri & Briand, 2011). As sementes 1 a 30 foram aplicadas com `random.seed(semente)` *antes* da construtiva, então qualquer linha de `replicacoes.csv` pode ser reproduzida isoladamente. Com a mesma semente, SA-RCL, BT-RCL e GRASP α = 0,3 partem da **mesma** solução RCL (conferido em 100% dos pares), o que permite um teste pareado SA × BT (§6.5).
- **Resposta principal:** $\text{RPD} = 100\,(C_{\text{método}} - C_{\text{ótimo}})/C_{\text{ótimo}}$. Respostas secundárias: atingir ou não o ótimo, e o tempo.
- **Ambiente:** Python 3.13, 2 núcleos, 2 processos em paralelo. Os tempos absolutos são menores que os dos logs anteriores, que vieram de outra máquina: o GRASP α = 0,3 no C4 levou 45 s no log antigo e 21 s aqui. As comparações de tempo valem *dentro* deste experimento.
- **Nível de significância:** α = 0,05 em todos os testes, com correção de Holm para comparações múltiplas.

---

## 5. Resultados Descritivos

**RPD médio [IC 95% bootstrap da média] · % de execuções no ótimo · tempo mediano (s), em 30 replicações por célula:**

| Método | C1 (8 OPs) | C2 (12 OPs) | C3 (15 OPs) | C4 (25 OPs) | C5 (20 OPs) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,00% · 100% · 0,125 | 0,00% · 100% · 0,950 | 0,13% [0,00; 0,30] · 90% · 1,502 | 0,00% · 100% · 20,782 | 0,00% · 100% · 9,535 |
| GRASP α=0,7 | 0,00% · 100% · 0,176 | 0,00% · 100% · 0,980 | 0,00% · 100% · 2,110 | 0,00% · 100% · 44,442 | 0,00% · 100% · 15,357 |
| SA (EDD) | 0,00% · 100% · 0,032 | 0,76% [0,42; 1,11] · 60% · 0,042 | 1,06% [0,73; 1,40] · 37% · 0,044 | 8,21% [6,29; 10,11] · 17% · 0,076 | 4,37% [3,04; 5,82] · 23% · 0,055 |
| SA (RCL) | 0,00% · 100% · 0,032 | 1,00% [0,65; 1,35] · 47% · 0,046 | 1,48% [1,04; 1,95] · 27% · 0,052 | 9,62% [8,01; 11,41] · 3% · 0,077 | 5,15% [3,74; 6,64] · 20% · 0,062 |
| **Busca Tabu (EDD)** | 0,00% · 100% · **0,019** | 0,00% · 100% · 0,139 | 0,00% · 100% · 0,308 | 0,00% · 100% · 1,028 | 0,00% · 100% · 0,876 |
| **Busca Tabu (RCL)** | 0,00% · 100% · 0,020 | 0,00% · 100% · 0,127 | 0,00% · 100% · 0,288 | 0,00% · 100% · 1,133 | 0,00% · 100% · 0,826 |

**Visão global (150 execuções por método):**

| Método | RPD médio | Execuções no ótimo | Tempo médio (s) | Avaliações (mediana) |
| :--- | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,025% | 147/150 (98,0%) | 6,541 | 223.602 |
| GRASP α=0,7 | 0,000% | 150/150 (100,0%) | 12,998 | 305.711 |
| SA (EDD) | 2,878% | 71/150 (47,3%) | 0,050 | 6.750 |
| SA (RCL) | 3,449% | 59/150 (39,3%) | 0,053 | 6.750 |
| **Busca Tabu (EDD)** | **0,000%** | **150/150 (100,0%)** | 0,487 | 83.482 |
| **Busca Tabu (RCL)** | **0,000%** | **150/150 (100,0%)** | 0,503 | 78.323 |

Nenhuma das 900 execuções teve custo abaixo do ótimo do B&B, o que é coerente com a certificação. Na Busca Tabu, a melhor solução aparece cedo: a iteração mediana do melhor encontrado vai de 2 (C1) a 54,5 (C5, BT-RCL). O número total de iterações tem mediana entre 82 (C1) e 280,5 (C4, BT-RCL), e máximo de 457.

*Nota sobre a coluna "Avaliações":* uma avaliação da BT reaproveita o prefixo da sequência e pode ser interrompida pelo corte, então custa no máximo cerca de 70% de uma avaliação completa do GRASP ou do SA. Por isso a coluna não compara esforços iguais; a medida justa de esforço é o tempo.

![RPD por cenário](resultados_estatisticos/figuras/boxplot_rpd_por_cenario.png)

![Taxa de acerto do ótimo](resultados_estatisticos/figuras/taxa_otimo.png)

---

## 6. Testes de Hipótese

### 6.1 Pressupostos da ANOVA paramétrica

- **Shapiro-Wilk:** rejeita a normalidade em 8 das 9 células com variação. As outras 21 células são **constantes** (todas as execuções no ótimo), e nelas a normalidade é impossível.
- **Brown-Forsythe:** rejeita a igualdade de variâncias em todos os cenários com variação (p < 0,0001).
- **Conclusão:** como o RPD é limitado em zero, discreto e cheio de empates, a ANOVA não se aplica. Foram usados testes não paramétricos (Derrac et al., 2011).

### 6.2 Qualidade por cenário: Kruskal-Wallis + Dunn-Holm

$H_0$: as seis distribuições de RPD são iguais.

| Cenário | H (gl = 5) | p | ε² | Decisão |
| :---: | :---: | :---: | :---: | :--- |
| 1 | — | — | — | Todas as 180 execuções no ótimo: nada a testar (métodos empatados) |
| 2 | 67,80 | 2,9 × 10⁻¹³ | 0,379 | Rejeita $H_0$ |
| 3 | 96,01 | 3,7 × 10⁻¹⁹ | 0,536 | Rejeita $H_0$ |
| 4 | 147,87 | 3,8 × 10⁻³⁰ | 0,826 | Rejeita $H_0$ |
| 5 | 123,01 | 7,2 × 10⁻²⁵ | 0,687 | Rejeita $H_0$ |

**Pós-teste de Dunn com correção de Holm** (15 pares por cenário). Nos cenários 2 a 5, exatamente os mesmos 8 pares são significativos: cada GRASP e cada BT é **melhor** que cada SA.

| Comparação | C2 | C3 | C4 | C5 |
| :--- | :---: | :---: | :---: | :---: |
| BT ou GRASP × SA (EDD): p Holm; A12 | 2,4 × 10⁻⁴; 0,70 | ≤ 7,6 × 10⁻⁶; 0,79–0,82 | 2,8 × 10⁻¹¹; 0,92 | 7,3 × 10⁻¹⁰; 0,88 |
| BT ou GRASP × SA (RCL): p Holm; A12 | 2,0 × 10⁻⁷; 0,77 | ≤ 5,7 × 10⁻⁸; 0,84–0,87 | 5,9 × 10⁻¹⁴; 0,98 | 2,9 × 10⁻¹¹; 0,90 |
| **BT × GRASP** (4 pares) | p = 1,00 | p = 1,00 | p = 1,00 | p = 1,00 |

Não rejeitar $H_0$ não prova equivalência. No caso BT × GRASP, porém, a igualdade foi *observada*: todas essas células têm 100% de acerto, exceto o GRASP α = 0,3 no C3 (90%).
| GRASP α=0,3 × α=0,7 | p = 1,00 | p = 1,00 | p = 1,00 | p = 1,00 |
| BT (EDD) × BT (RCL) | p = 1,00 | p = 1,00 | p = 1,00 | p = 1,00 |
| SA (EDD) × SA (RCL) | p = 1,00 | p = 1,00 | p = 1,00 | p = 1,00 |

O A12 de Vargha e Delaney é a probabilidade de o primeiro método dar RPD menor que o segundo; 0,5 indica empate e valores ≥ 0,71 indicam efeito grande. Todos os efeitos BT/GRASP × SA são **médios ou grandes** (A12 de 0,70 a 0,98).

### 6.3 Taxa de acerto do ótimo

- **Teste global** (qui-quadrado por permutação, 20.000 permutações): p < 0,0001 nos cenários 2 a 5.
- **Pares** (Fisher exato com correção de Holm): os mesmos 8 pares BT/GRASP × SA são significativos em cada cenário. A diferença entre o GRASP α = 0,3 (27 de 30) e a BT (30 de 30) no cenário 3 **não é significativa** (p bruto = 0,24).

### 6.4 Tempo de execução

O Kruskal-Wallis rejeita $H_0$ em todos os cenários (ε² de 0,91 a 0,94). Pelo Dunn-Holm, **as duas BT são significativamente mais rápidas que os dois GRASP nos 5 cenários**, com A12 = 0,00: em cada cenário, nenhuma execução da BT foi mais lenta que qualquer execução do GRASP. Nos cenários 2 a 5, o SA é o mais rápido, mas tem a pior qualidade. No cenário 1, a BT foi mais rápida até que o SA (0,02 s contra 0,03 s de mediana).

![Tempo por cenário](resultados_estatisticos/figuras/tempo_por_cenario.png)

![Qualidade x esforço](resultados_estatisticos/figuras/eficiencia_tempo_x_rpd.png)

### 6.5 Teste pareado SA (RCL) × BT (RCL)

As duas partem da mesma solução inicial em cada semente, o que permite o Wilcoxon pareado:

| Cenário | BT melhor | SA melhor | Empates | ΔRPD médio (SA − BT) | Wilcoxon p exato |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 0 | 0 | 30 | 0,00 p.p. | — |
| 2 | 16 | 0 | 14 | 1,00 p.p. | 3,1 × 10⁻⁵ |
| 3 | 22 | 0 | 8 | 1,48 p.p. | 4,8 × 10⁻⁷ |
| 4 | 29 | 0 | 1 | 9,62 p.p. | 3,7 × 10⁻⁹ |
| 5 | 24 | 0 | 6 | 5,15 p.p. | 1,2 × 10⁻⁷ |

O p exato vem da enumeração completa da distribuição de W⁺, validada contra a enumeração de todos os 2ᵐ sinais. Como todas as diferenças não nulas favorecem a BT, ele vale 2/2ᵐ.

A partir do mesmo ponto inicial, a BT **nunca** terminou pior que o SA.

### 6.6 Teste global: Friedman com os 5 cenários como blocos

Os postos médios do RPD foram 2,60 para BT (EDD), BT (RCL) e GRASP α = 0,7; 3,00 para GRASP α = 0,3; 4,70 para SA (EDD); e 5,50 para SA (RCL).

- **Friedman:** χ²(5) = 19,15; p = 0,0018.
- **Iman-Davenport:** F(5,20) = 13,10; p < 0,0001.
- **Nemenyi:** a diferença crítica é CD = 3,37 postos, e nenhum par a ultrapassa.

Com só 5 blocos, sendo um deles todo empatado, o teste global tem pouco poder (Demšar, 2006). A evidência principal são os testes por cenário, com 30 replicações por método.

![Diagrama de diferença crítica](resultados_estatisticos/figuras/diferenca_critica_nemenyi.png)

---

## 7. Experimento Complementar: Tempo Igual para Todos os Métodos

**Motivação.** No experimento principal, o GRASP gasta de 4,5 a 579 vezes mais avaliações que o SA (comparando medianas por cenário; de 33 a 579 vezes nos cenários 3 a 5), o que favorece o GRASP. Aqui, GRASP e SA receberam **o tempo mediano T de que a BT precisa** em cada cenário (a BT roda com os parâmetros padrão): 0,32 s no C3, 1,04 s no C4 e 0,88 s no C5. O orçamento foi igualado apenas por parâmetros que as funções já aceitam: o GRASP usa `max_iter` = 21, 4 e 8 (α = 0,3) e 14, 2 e 5 (α = 0,7); o SA usa `iter_por_temp` = 302, 645 e 722. A calibração usou as sementes 201 a 205 e está em `orcamento_igual/calibracao.csv`. Os tempos medidos ficaram de fato equivalentes: medianas de 0,29–0,31 s no C3, 0,95–1,22 s no C4 e 0,83–0,95 s no C5. Foram usados os três cenários maiores (n ≥ 15), nos quais o esforço computacional mais pesa e os métodos mais se separam.

| Método | C3: RPD · % ótimo | C4: RPD · % ótimo | C5: RPD · % ótimo | Global no ótimo |
| :--- | :---: | :---: | :---: | :---: |
| GRASP α=0,3 | 0,89% · 30% | 2,14% · 57% | 0,76% · 80% | 50/90 (55,6%) |
| GRASP α=0,7 | 0,51% · 60% | 3,98% · 33% | 1,22% · 67% | 48/90 (53,3%) |
| SA (EDD) | 0,28% · 73% | 1,77% · 60% | 0,67% · 80% | 64/90 (71,1%) |
| SA (RCL) | 0,30% · 77% | 1,86% · 53% | 0,94% · 77% | 62/90 (68,9%) |
| **Busca Tabu (EDD)** | **0,00% · 100%** | **0,00% · 100%** | **0,00% · 100%** | **90/90 (100%)** |
| **Busca Tabu (RCL)** | **0,00% · 100%** | **0,00% · 100%** | **0,00% · 100%** | **90/90 (100%)** |

**Testes:**

- **Kruskal-Wallis:** rejeita $H_0$ nos três cenários. C3: H = 53,48, p = 2,7 × 10⁻¹⁰; C4: H = 50,30, p = 1,2 × 10⁻⁹; C5: H = 19,61, p = 0,0015.
- **Dunn-Holm:**
  - **C3:** BT > GRASP α = 0,3 (A12 = 0,85) e BT > GRASP α = 0,7 (A12 = 0,70). **O SA também supera o GRASP α = 0,3** (A12 = 0,72–0,74).
  - **C4:** a BT supera os quatro concorrentes (A12 de 0,70 a 0,83).
  - **C5:** BT > GRASP α = 0,7 (A12 = 0,67). As demais diferenças não são significativas.
- **Wilcoxon pareado SA (RCL) × BT (RCL):** p exato = 0,016 (C3), 1,2 × 10⁻⁴ (C4) e 0,016 (C5); o SA nunca foi melhor.

**Leitura.** Com o mesmo tempo, a ordem GRASP > SA do experimento principal **não se mantém**: a vantagem do GRASP desaparece nos cenários 4 e 5 e se inverte no cenário 3. Ela vinha do orçamento maior. Como neste desenho o tempo de referência é o da própria BT, que não foi limitada, a §7.1 testa a BT com menos tempo que os outros.

### 7.1 Busca Tabu com tempo limitado (T/2 e T/4)

A BT foi executada com limite de tempo de T/2 e T/4, contando o tempo da construtiva, contra GRASP e SA com o tempo T inteiro. As 30 execuções de cada célula pararam pelo limite de tempo. O teste é Fisher exato da taxa de acerto, com Holm, contra os 4 concorrentes.

| Cenário | GRASP / SA com T (acertos de 30) | BT (EDD) com T/2 | BT (RCL) com T/2 | BT (EDD) com T/4 | BT (RCL) com T/4 |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 3 | GRASP 0,3: 9; GRASP 0,7: 18; SA EDD: 22; SA RCL: 23 | **30/30** (melhor que os 4) | **30/30** (melhor que os 4) | 26/30 (melhor que GRASP 0,3) | 29/30 (melhor que os 2 GRASP) |
| 4 | GRASP 0,3: 17; GRASP 0,7: 10; SA EDD: 18; SA RCL: 16 | **30/30** (melhor que os 4) | **29/30** (melhor que os 4) | **30/30** (melhor que os 4) | 23/30 (melhor que GRASP 0,7) |
| 5 | GRASP 0,3: 24; GRASP 0,7: 20; SA EDD: 24; SA RCL: 23 | 25/30 (n.s.) | 27/30 (n.s.) | 21/30 (n.s.) | 19/30 (n.s.) |

"Melhor que" indica p de Holm < 0,05; "n.s." indica nenhuma diferença significativa. Com **metade** do tempo, a BT ainda vence os quatro concorrentes nos cenários 3 e 4. No cenário 5 ela empata estatisticamente com eles; seus 25–27 acertos são numericamente maiores que os 20–24 dos concorrentes, mas a diferença não é significativa. Com um quarto do tempo, a vantagem fica restrita a alguns pares. **Conclusão:** a superioridade da BT com tempo limitado é clara nos cenários 3 e 4 e não ficou demonstrada no cenário 5.

### 7.2 Robustez ao ponto de partida e pseudorreplicação

Com a partida EDD, que é determinística, a BT só tem aleatoriedade no sorteio da duração tabu e nos desempates. Por isso, várias sementes repetem a mesma trajetória. O número de trajetórias distintas em 30 sementes foi:

| Método | C1 | C2 | C3 | C4 | C5 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| GRASP α=0,3 e α=0,7 | 30 | 30 | 30 | 30 | 30 |
| SA (EDD) | 2 | 4 | 8 | 24 | 19 |
| SA (RCL) | 24 | 30 | 30 | 30 | 30 |
| BT (EDD) | **1** | 21 | 16 | **1** | 20 |
| BT (RCL) | 19 | 30 | 30 | 30 | 30 |

Nos cenários 1 e 4, os "30/30" da BT (EDD) equivalem a uma única execução repetida. Por isso a evidência de robustez deve se apoiar na BT (RCL), com 30 trajetórias distintas nos cenários 2 a 5, e no teste a seguir. A BT foi executada a partir de **30 permutações aleatórias** por cenário (uma por semente), com os parâmetros padrão. O custo inicial médio foi de R$ 27.735 (C1) a R$ 291.228 (C4), de 2 a 7 vezes o ótimo. Resultado: **150 de 150 execuções no ótimo certificado**, com tempos medianos de 0,02 s a 1,2 s. Arquivos em `resultados_estatisticos/robustez_bt/`.

---

## 8. Comparação com os Resultados Já Obtidos

O relatório anterior usou **uma** execução por configuração, sem semente. A tabela mostra onde cada resultado antigo cai na distribuição das 30 replicações:

| Cenário · método | Execução única (anterior) | 30 replicações: custo médio · % no ótimo | Replicações melhores / iguais / piores |
| :--- | :---: | :---: | :---: |
| C2 · SA (EDD) | R$ 20.790 (ótimo) | R$ 20.947 · 60% | 0 / 60 / 40% |
| C2 · SA (RCL) | R$ 20.790 (ótimo) | R$ 20.998 · 47% | 0 / 47 / 53% |
| C3 · GRASP α=0,3 | R$ 42.570 (ótimo) | R$ 42.624 · 90% | 0 / 90 / 10% |
| C3 · SA (EDD) | R$ 43.380 | R$ 43.020 · 37% | 83 / 13 / 3% |
| C3 · SA (RCL) | R$ 43.470 | R$ 43.198 · 27% | 83 / 0 / 17% |
| C4 · SA (EDD) | R$ 44.100 | R$ 44.409 · 17% | 33 / 0 / 67% |
| C4 · SA (RCL) | R$ 46.590 | R$ 44.988 · 3% | 90 / 0 / 10% |
| C5 · SA (EDD) | R$ 44.460 (ótimo) | R$ 46.402 · 23% | 0 / 23 / 77% |
| C5 · SA (RCL) | R$ 48.150 | R$ 46.749 · 20% | 77 / 7 / 17% |

As demais combinações (GRASP nos cenários 1, 2, 4 e 5; GRASP α = 0,7 em todos; SA no cenário 1) deram o ótimo tanto na execução única quanto em 100% das replicações. A tabela completa está em `comparacao_resultados_anteriores.csv`.

**Conclusões desta comparação:**

1. A execução única do SA foi, em vários casos, **favorável demais**: no C5-EDD e no C2 ela caiu no ótimo, que o SA atinge em só 23% a 60% das vezes. Em outros casos foi desfavorável (C4-RCL).
2. O GRASP α = 0,3 **não** atinge sempre o ótimo do C3 (90%). A afirmação de "variância nula" deve ser substituída pelas taxas medidas.
3. A Busca Tabu, que não existia no relatório anterior, entra com 100% de acerto em todas as configurações.

---

## 9. Conclusões e Recomendações

1. **Método mais efetivo nestes 5 cenários: Busca Tabu (para a operação diária, a partir da EDD + Setup).**
   - Ela teve desempenho idêntico ao do GRASP em qualidade (100% de acerto nas duas; diferença não significativa) e é de 5 a 20× mais rápida no C3–C5.
   - Ela vence o SA em qualidade com tamanho de efeito grande, inclusive partindo da mesma solução inicial.
   - Com o tempo de que precisa, ela supera GRASP e SA. Com metade desse tempo, ainda os supera nos cenários 3 e 4; no cenário 5 a diferença não é significativa.
   - Ela atingiu o ótimo a partir de 150 permutações aleatórias, o que indica forte robustez ao ponto de partida.
   - EDD e RCL como ponto de partida não diferem estatisticamente. A EDD é determinística, o que torna a programação diária reproduzível.
   - **Ressalvas que acompanham a recomendação:** (i) a duração tabu foi escolhida num piloto nas mesmas instâncias, com sementes diferentes, enquanto GRASP e SA não foram reajustados; (ii) há só 5 instâncias; (iii) com a partida EDD, as replicações da BT têm pouca variabilidade real (§7.2).
2. **GRASP:** continua com qualidade excelente (α = 0,7 com 150 de 150; α = 0,3 com 147 de 150), mas é o mais caro. Seu desempenho depende do grande número de buscas locais completas e cai bastante com tempo limitado.
3. **SA:** com a calibração atual (6.750 avaliações fixas) é o mais rápido e o menos confiável. Com o mesmo tempo da BT ele melhora muito (69–71% de acerto) e chega a superar o GRASP α = 0,3 no C3. Um orçamento proporcional a n seria uma melhoria natural, em código novo.
4. **Para o relatório final:**
   - declarar a hipótese de cronograma semiativo (§2.2);
   - substituir as afirmações estatísticas da execução única pelas desta análise (§2.3 e §8);
   - descrever o setup como antecipatório e sem setup antes da primeira OP;
   - corrigir os itens menores apontados na revisão.

### Limitações

- O estudo tem apenas 5 instâncias, e o piloto de parâmetros da BT usou as mesmas instâncias, com sementes diferentes.
- A correção de Holm é aplicada dentro de cada cenário e de cada resposta, não entre cenários. As aproximações assintóticas de Kruskal-Wallis e Dunn são menos confiáveis com tantas células constantes, mas os efeitos são grandes e o teste exato de Fisher concorda.
- Os tempos dependem da máquina, e o experimento usou 2 processos em paralelo.
- O modelo MILP do Gurobi não pôde ser executado (o Gurobi não está instalado neste ambiente) e foi revisado só por leitura.
- O arquivo `trabalho original.rar` não pôde ser aberto (não há extrator RAR), então o enunciado original não foi conferido.
- Todos os ótimos são ótimos semiativos (§2.2).

---

## 10. Reprodução

A partir da pasta `teste/`:

```
python verifica_busca_tabu.py          # verificações V1–V5 (~10 s)
python executa_busca_tabu.py           # execução única, logs, Gantts e tabelas PNG (~10 s)
python experimento_estatistico.py 30 2 # 900 execuções (~35 min em 2 núcleos; pode ser retomado)
python experimento_orcamento_igual.py 30 1   # 540 execuções (~7 min)
python experimento_bt_robustez.py      # BT com T/2 e T/4, partidas aleatórias, trajetórias (~3 min)
python analise_estatistica.py          # testes e figuras do experimento principal
ANALISE_PASTA=../resultados_estatisticos/orcamento_igual ANALISE_SEM_ANTERIORES=1 \
  ANALISE_TITULO=" — orçamento de tempo igual" python analise_estatistica.py
```

No Windows (PowerShell), defina as variáveis com `$env:ANALISE_PASTA="..\resultados_estatisticos\orcamento_igual"` e assim por diante, antes do último comando.

---

## Referências

- ARCURI, A.; BRIAND, L. A practical guide for using statistical tests to assess randomized algorithms in software engineering. In: *ICSE 2011*, p. 1–10, 2011.
- DEMŠAR, J. Statistical comparisons of classifiers over multiple data sets. *Journal of Machine Learning Research*, v. 7, p. 1–30, 2006.
- DERRAC, J.; GARCÍA, S.; MOLINA, D.; HERRERA, F. A practical tutorial on the use of nonparametric statistical tests as a methodology for comparing evolutionary and swarm intelligence algorithms. *Swarm and Evolutionary Computation*, v. 1, n. 1, p. 3–18, 2011.
- DUNN, O. J. Multiple comparisons using rank sums. *Technometrics*, v. 6, n. 3, p. 241–252, 1964.
- GLOVER, F. Tabu Search — Part I. *ORSA Journal on Computing*, v. 1, n. 3, p. 190–206, 1989.
- GLOVER, F. Tabu Search — Part II. *ORSA Journal on Computing*, v. 2, n. 1, p. 4–32, 1990.
- HOLM, S. A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, v. 6, n. 2, p. 65–70, 1979.
- IMAN, R. L.; DAVENPORT, J. M. Approximations of the critical region of the Friedman statistic. *Communications in Statistics — Theory and Methods*, v. 9, n. 6, p. 571–595, 1980.
- KRUSKAL, W. H.; WALLIS, W. A. Use of ranks in one-criterion variance analysis. *Journal of the American Statistical Association*, v. 47, n. 260, p. 583–621, 1952.
- NOWICKI, E.; SMUTNICKI, C. A fast tabu search algorithm for the permutation flow-shop problem. *European Journal of Operational Research*, v. 91, n. 1, p. 160–175, 1996.
- TAILLARD, É. Some efficient heuristic methods for the flow shop sequencing problem. *European Journal of Operational Research*, v. 47, n. 1, p. 65–74, 1990.
- TAILLARD, É. Robust taboo search for the quadratic assignment problem. *Parallel Computing*, v. 17, n. 4–5, p. 443–455, 1991.
- VARGHA, A.; DELANEY, H. D. A critique and improvement of the CL common language effect size statistics of McGraw and Wong. *Journal of Educational and Behavioral Statistics*, v. 25, n. 2, p. 101–132, 2000.
