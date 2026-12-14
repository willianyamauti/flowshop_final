# Relatório de Revisão Técnica Independente — PRO640 (Flowshop permutacional, 4 máquinas, setup por família, custo E/T)

Data da revisão: 13/12/2026. O revisor só fez leituras em `/home/claude/projeto` e `/home/claude/original_intocado`. Os 7 arquivos da lista de hashes continuam íntegros (`md5sum -c /home/claude/md5_originais.txt` dá OK em todos). Os scripts do revisor estão em `/home/claude/revisao` (`comum.py`, `v01`…`v10`).

Limitações do ambiente:
- `gurobipy` não está instalado. O modelo MILP foi revisado só por leitura; para importar `heuristicas.py` usei um stub.
- O arquivo `trabalho original.rar` (RAR v5, 258 kB) **não pôde ser aberto**: não há `unrar`, `7z`, `bsdtar` nem o módulo `rarfile`. O conteúdo dele não foi revisado.
- Seguindo a instrução, não rodei o B&B nos cenários 3, 4 e 5 nem GRASP de 100 iterações no cenário 4.

---

## (i) Resumo executivo

1. **Os números batem com os logs.** Recalculei do zero, com um simulador próprio, os 25 custos finais registrados. Também conferi os 15 custos iniciais da RCL e os 5 da EDD. Todos coincidem exatamente com os logs e com `avaliar_sequencia`. As médias, os RPDs, os totais de tempo e de nós, a razão "28,3×" e o número de OPs por cenário (8/12/15/25/20) também conferem.
2. **O B&B está correto para o modelo que o código implementa.** Isso vale para permutação com cronograma semiativo e setup antecipatório. Os dois limitantes são admissíveis:
   - o LB_cap sempre;
   - o LB_indiv **só porque a matriz de setup satisfaz a desigualdade triangular** (folga mínima de 0,5 h). Com uma matriz não triangular encontrei violações reais do LB_indiv.

   O B&B bateu com a força bruta no cenário 1 (8! permutações), com um B&B independente meu no cenário 2 e com a força bruta em 32 de 32 instâncias aleatórias (n = 7 a 9).
3. **CRÍTICO de validade: "ótimo global" só vale entre cronogramas semiativos.** Simulador, B&B e MILP (por causa das binárias `w`) proíbem atrasar de propósito o início das OPs. Como a antecipação custa R$ 180/h, inserir ociosidade reduz o custo da **mesma** sequência em 7% a 43% (LP de temporização ótima, `v05`). Isso também muda a ordem entre os métodos. Exemplo no C3: a sequência do SA (EDD), com temporização ótima, custa R$ 24.750, contra R$ 33.930 da sequência "ótima" do B&B. O relatório precisa declarar essa hipótese ou justificá-la pelo enunciado.
4. **CRÍTICO de validade da comparação GRASP × SA.** O orçamento computacional é muito desigual:
   - o SA faz sempre 6.750 avaliações, independentemente de n;
   - o GRASP faz de 4,6× a 254× mais avaliações.

   Cada configuração foi executada uma única vez e sem semente. Com orçamento equivalente (cerca de 202 mil avaliações), o SA atingiu o ótimo do C3 em 10 de 10 sementes. Com 6.750 avaliações, atingiu em 3 de 10. As frases "variância nula", "margem de segurança estatística" e "estabilidade estatística" não têm base nos dados.
5. **Bug latente (IMPORTANTE para código novo):** `_CACHE_INSTANCIAS` usa `id(dados)` como chave. Quando uma lista é recriada com o mesmo tamanho, o cache devolve dados antigos: 291 de 300 avaliações erradas no teste `v07b`. Os resultados atuais **não** foram afetados, porque os 5 cenários têm tamanhos diferentes. Mas qualquer script novo que gere instâncias de mesmo n (replicações, busca tabu, instâncias aleatórias) fica sujeito ao erro.
6. Há outras inconsistências menores no relatório e nos scripts. Exemplos: "84.000–108.000 nós/s" (o C4 faz 39 mil/s); o SA "estagnou nos Cenários 3, 4 e 5" (o SA-EDD atingiu o ótimo no C5); a descrição do operador Bloco (ele não verifica família); `peso_setup = 50` em `executa_tudo.py`. Também falta documentação de IA para o B&B, o GRASP, o SA e o próprio relatório.

---

## (ii) Achados

Legenda de severidade: **CRÍTICO** (compromete uma conclusão), **IMPORTANTE** (corrigir antes da entrega), **MENOR** (cosmético ou de robustez), **OK-verificado** (conferido e correto).

### A. Dados e função objetivo

**A1. OK-verificado — leitura dos cenários** (`teste/leitor_dados.py`)
- Evidência (`v01_dados_e_logs.py`): as OPs lidas coincidem com as linhas do CSV e com um parser próprio.
  - C1: 8 OPs (F1 = 3, F2 = 3, F3 = 2), d de 18 a 45.
  - C2: 12 OPs (4/4/4).
  - C3: 15 OPs (5/5/5).
  - C4: 25 OPs (9/8/8).
  - C5: 20 OPs (7/6/7).
- Os tempos e prazos são idênticos aos do CSV. O "15 OPs" (C3) e o "até 25 OPs" do relatório estão **corretos**.

**A2. MENOR — robustez do parser** (`leitor_dados.py`, L64–L70 e L78–L83)
- Evidência (`v10_parser.py`):
  - BOM, `;` e vírgula decimal: funcionam.
  - Coluna extra: a linha vira "cabeçalho" e o erro aparece como "nenhuma OP lida", o que engana.
  - Linha com 3 tempos: é aceita e quebra depois na avaliação (`IndexError`).
  - OP duplicada: é aceita sem aviso (o `op_to_idx` colapsa as duas).
  - Família fora da matriz: `KeyError` só na avaliação.
  - Tempo negativo: é aceito.
  - A primeira linha de dados com erro de digitação é descartada em silêncio, como se fosse cabeçalho.
- Recomendação: em código novo, validar exatamente 4 tempos, IDs únicos, família pertencente à matriz e p ≥ 0. Em erro, falhar com mensagem clara.

**A3. OK-verificado — função objetivo e Gantt** (`heuristicas.py`: `_avaliar_indices` L51–82, `avaliar_sequencia` L85, `_calcular_cronograma` L1021)
- Evidência: um simulador próprio, escrito do zero, comparado em 1.000 permutações aleatórias dos 5 cenários. A diferença máxima foi 0 tanto nos C(k,m) quanto no custo.
- A recorrência é a do relatório (eq. de §2.1): `C[k,m] = max(C[k,m−1], C[k−1,m] + s) + p`.

**A4. IMPORTANTE — convenção de setup não está declarada por extenso** (relatório §2.1–2.2)
- O código usa **setup antecipatório**: em cada máquina m, o setup começa assim que a OP anterior termina em m, sem esperar a OP chegar de m−1. Não há setup antes da primeira OP, e o setup é o mesmo nas 4 máquinas.
- A equação do relatório é coerente com isso, e o Gantt desenha o setup a partir de `C[k−1][m]`, também coerente.
- Porém o texto ("aplicado antes do início da operação nas máquinas") não diz que o setup pode ser feito antes da chegada da OP, nem que não há setup inicial.
- Recomendação: acrescentar essas duas hipóteses explicitamente e confirmar que são as do enunciado.

**A5. CRÍTICO — cronograma semiativo × custo de antecipação** (simulador, B&B e MILP com `w[j,m]`, L617–639; Apêndice A.1 e `IA_codigos.txt` §2)
- O objetivo penaliza a antecipação, mas todo o código obriga cada operação a começar o mais cedo possível. O apêndice chama a ociosidade de "artificial" e diz que as binárias `w` foram criadas para eliminá-la.
- Em problemas E/T, a ociosidade inserida costuma ser **ótima**: segurar a OP para não terminar cedo demais.
- Evidência (`v05_ociosidade.py`): LP de temporização ótima com a sequência fixa e ociosidade permitida.

| Sequência (log) | Semiativo | Com ociosidade ótima | Redução |
|---|---:|---:|---:|
| C1 B&B | 7.920 | 5.070 | 36,0% |
| C2 B&B | 20.790 | 19.350 | 6,9% |
| C3 B&B | 42.570 | 33.930 | 20,3% |
| C3 SA-EDD | 43.380 | **24.750** | 43,0% |
| C4 B&B | 41.040 | 26.670 | 35,0% |
| C5 B&B | 44.460 | 25.380 | 42,9% |

- Portanto, "ótimo global comprovado" vale **apenas** na classe de cronogramas semiativos. A ordem entre os métodos muda quando a ociosidade é permitida: no C3, a sequência do SA fica melhor que a do B&B.
- Recomendação:
  - Se o enunciado proíbe ociosidade (fábrica sempre em produção), declarar isso e reescrever as frases de "ótimo global" como "ótimo entre sequências permutacionais com cronograma semiativo".
  - Se o enunciado não proíbe, avaliar cada sequência com uma temporização ótima: um LP ou o algoritmo de timing para E/T, em código novo.

### B. Branch-and-Bound (`resolver_flowshop_bnb`, L798–1011)

**B1. OK-verificado (condicional) — admissibilidade do LB_indiv** (L895–919)
- O LB_indiv supõe que colocar j imediatamente a seguir dá o menor término possível de j. A prova por indução exige `s(a,k) + p_k,m + s(k,j) ≥ s(a,j)` em cada máquina. Basta a desigualdade triangular dos setups, já que p ≥ 0.
- Evidência (`v03_lb.py`):
  - A matriz do projeto não tem nenhuma violação da desigualdade triangular; a folga mínima com 3 famílias distintas é 0,5 h.
  - Em 450 nós aleatórios (n = 7), comparei o LB com o custo ótimo real de completar o prefixo (por enumeração): 0 violações.
  - Com uma matriz **não** triangular (F1→F3 = 6 > F1→F2→F3 = 1) houve **2 violações**, com excesso de até R$ 450. Ou seja, o LB fica inválido.
- Recomendação: no §3.4/§5.1 do relatório, declarar que a validade do LB_indiv depende da desigualdade triangular da matriz de setup e que ela foi verificada. Em código novo, checar essa condição e desligar o LB_indiv se ela falhar.

**B2. OK-verificado — admissibilidade do LB_cap** (L921–927)
- `unsched_p3` é ordenado (SPT). `unsched_d` é montado na ordem de `ordem_busca`, que está ordenada por d (L841), ou seja, EDD. O pareamento SPT × EDD acontece de fato.
- Validade:
  - a k-ésima menor conclusão na M4 é pelo menos c3 mais a soma dos k menores p4 (setups ≥ 0 e operações anteriores ignoradas);
  - para f(x) = max(0, x), que é convexa e não decrescente, parear conclusões ordenadas com prazos ordenados minimiza Σ f(C − d) (rearranjo).

  Logo, é um limitante válido de atraso total em máquina única.
- Evidência: 0 violações em 900 nós testados, inclusive com a matriz não triangular.
- Observações:
  - Os dois LBs ignoram a antecipação, por isso são fracos; isso explica os 111 milhões de nós no C3.
  - O custo por nó é O(n·M), não O(M) como diz o §5.1.2.

**B3. OK-verificado — o ótimo do B&B confere com métodos independentes**
- Evidência (`v02_bnb.py`, `v04_bnb_independente_c2.py`):
  - C1: força bruta (40.320 permutações) dá R$ 7.920 e o B&B dá R$ 7.920. Existem **2** permutações ótimas: a do B&B e GRASP-0,3 é diferente da do SA-EDD e GRASP-0,7, e as duas estão corretas.
  - C2: um B&B escrito pelo revisor, com outro limitante (cauda de processamento sem setup, mais SPT/EDD) e UB = log + 0,01, prova que não existe custo menor que R$ 20.790 (225 mil nós, 1,2 s).
  - Instâncias aleatórias (12 com n = 7, 12 com n = 8, 8 com n = 9, mesmas famílias e matriz): B&B igual à força bruta em **32/32**.
- C3–C5 não foram reexecutados. A prova nesses cenários depende dos itens B1 e B2, que validei.

**B4. MENOR — detalhes do B&B**
- O tempo limite só é verificado a cada 16.384 nós (L880). É aceitável.
- O status usa o rótulo "MIP Gap Final : 0.00%", impróprio para um B&B combinatório.
- A afirmação do §5.1.5, "84.000 a 108.000 nós/s", não vale para todos os cenários: a taxa real é C1 27 mil, C2 129 mil, C3 108 mil, **C4 39 mil** e C5 84 mil nós/s.

### C. Busca local, VND, GRASP e SA

**C1. OK-verificado — VND e hill climbing** (L232–309)
- O first-improvement é real: ao achar uma melhora, a busca volta ao início da vizinhança. No VND, uma melhora em N_k leva de volta a N1.
- Evidência (`v06_heuristicas.py`): em 15 partidas aleatórias (C1 a C3), a solução final é ótimo local simultâneo das três vizinhanças.

**C2. MENOR — vizinhanças duplicadas e descrição do Bloco** (L178–219; relatório §3.2 e §5.2)
- Com n = 8:
  - Inserção gera 56 vizinhos, dos quais só 49 são distintos (n − 1 duplicatas adjacentes).
  - Bloco gera 42, dos quais 37 são distintos; 12 deles também aparecem na inserção.
  - Swap e inserção compartilham 7 vizinhos.

  Isso desperdiça avaliações, mas não causa erro.
- O operador Bloco move **qualquer** par adjacente e não verifica família. Portanto, "preservando agrupamentos de uma mesma família" (docstring e relatório) é enganoso.
- A frase "Inserção … ajustando diretamente sua janela de entrega d_j" (§3.2) não faz sentido: a inserção não altera d_j.
- Recomendação: corrigir o texto. Em código novo, eliminar movimentos duplicados.

**C3. OK-verificado — RCL** (L142–172)
- O limite é `c_min + α(c_max − c_min)`, calculado sobre o custo parcial do prefixo com a candidata adicionada.
- Evidência: em todos os 15 logs RCL, o limite de cada passo confere com a fórmula, e o custo da sequência montada a partir das linhas "Escolhida" confere com o "Custo Inicial".
- A iteração 0 do GRASP aplica VND na solução inicial (L332–343). Na prática, são 101 construções, não 100.

**C4. IMPORTANTE — reprodutibilidade**
- `random` é usado sem semente em todo o código (L163, L385, L394, L465), e nenhum executor fixa semente.
- Evidência: as construções RCL dos logs de GRASP-0,3 e SA-RCL do mesmo cenário são diferentes; três construções seguidas também deram sequências diferentes (`v06`).
- Recomendação: em código novo, usar `random.Random(semente)` por execução e registrar a semente no log.

**C5. OK-verificado com ressalvas — Simulated Annealing** (L404–493)
- Número de iterações: `Tf = max(1, 0,001·T0)` resulta em ceil(ln 1000 / ln(1/0,95)) = 135 ciclos × 50 = **6.750**. Bate com os logs, porque todos os T0 são maiores que 1000. Com T0 = 500 (o piso) seriam 122 ciclos, ou 6.100 iterações.
- O critério de Metropolis está correto, e a função devolve a melhor solução encontrada (L471–474).
- Calibração de T0: usa `−média(Δ⁺)/ln 0,45`. A média das probabilidades não é 45%, por causa da desigualdade de Jensen. No C4 com partida EDD, a aceitação média esperada em T0 foi **57%** (mínimo 41%, máximo 71% em 20 calibrações).
- A calibração amostra só 30 vizinhos da solução inicial. Quando a partida é ruim (EDD), os Δ não representam bem a paisagem.
- O operador Bloco pode gerar um vizinho idêntico ao atual (1,1% dos movimentos), que entra na contagem de "piora aceita" (L466).
- O SA-RCL terminou fora do ótimo local do VND no C3 (43.470 → 43.110) e no C4 (46.590 → 45.330). Ou seja, ele parou por falta de orçamento, e não "retido em mínimos locais" como diz o §4.4.

**C6. CRÍTICO (validade da comparação) — orçamento desigual e replicação única**
- O SA tem orçamento fixo de 6.750 avaliações para qualquer n. O GRASP-0,3 usou 31 mil (C1), 161 mil (C2), 215 mil (C3), **1,7 milhão (C4)** e 1,1 milhão (C5). Isso dá de 4,6× a 254× mais avaliações que o SA, sem contar as O(n²) avaliações de cada construção RCL.
- Experimento leve (`v08_orcamento.py`, C3, ótimo R$ 42.570):
  - SA-EDD com L = 50 (6.750 avaliações): ótimo em 3/10 sementes; média 43.050, desvio-padrão 344.
  - SA-EDD com L = 1500 (202.500 avaliações, o mesmo orçamento do GRASP): **ótimo em 10/10**.
  - GRASP-0,3 com 30 iterações: ótimo em 2/5 sementes. Ou seja, o GRASP também varia.
- Recomendação:
  - Reescrever as conclusões de §4.4, §5.2.3 e §6.2.
  - Em código novo, rodar ≥ 10–30 sementes por configuração, com igual número de avaliações ou igual tempo de CPU por cenário.
  - Reportar média, desvio, melhor e pior resultado e a taxa de acerto do ótimo, com teste não paramétrico pareado por cenário (Wilcoxon/Friedman) ou intervalos de confiança.

### D. Modelo MILP (Gurobi; revisão só por leitura, L499–792)

**D1. OK-verificado (por leitura) — restrições**
- Atribuição: um predecessor por OP, um START, no máximo um sucessor. Com a precedência por máquina e p > 0, subciclos ficam impossíveis (efeito tipo MTZ).
- As restrições de fluxo (2) e de setup (3) reproduzem a recorrência do simulador.
- A restrição (3b), com `w`, força `C = max(·) + p`, que é a mesma convenção semiativa do simulador.
- Os Big-M estão corretos:
  - `m_ijm = ub_c[i,m] + s + p − lb_c[j,m]`;
  - `m_0`, `m_w1` e `m_w2` cobrem o pior caso dentro de [lb_c, ub_c].
- `ub_c` é válido para qualquer solução de custo ≤ ao do warm start, porque T_j ≤ custo_ws/600 e o horizonte Σp + (n−1)·máx s limita o makespan semiativo.
- O MIP start preenche x, C, w, T e E de forma coerente.

**D2. IMPORTANTE — o "exato" não é exato e não há resultados**
- O padrão é `MIPGap = 5%` (L500; `main.py` L73). `executa_tudo.py` usa `time_limit = 60` (L323), enquanto `main.py` usa 1.800 s. Com gap de 5% e limite de tempo, o resultado não é exato.
- `Cutoff = custo_ws + 1e-3` (L564): se o MIP start for rejeitado por tolerância numérica, o modelo pode terminar sem solução e devolve o warm start sem avisar.
- Não há nenhum log do Gurobi em `resultados/`. Mesmo assim, o relatório (§3.4, §5.1.2) afirma que a relaxação é "muito frouxa (limitantes próximos de zero)". Essa afirmação não tem evidência.
- O apêndice (A.3, prompt 3) menciona uma discussão "Gurobi vs meta-heurística" para o C4 que não está no relatório.
- Recomendação: rodar o MILP onde houver licença e reportar o gap e o bound, ou retirar a afirmação. Verificar se o enunciado exige o MILP.
- Comentário (MENOR): `import gurobipy` no topo de `heuristicas.py` (L9) impede usar GRASP, SA e B&B sem Gurobi instalado. Em código novo, fazer o import de forma preguiçosa.

### E. Scripts executores e tabela

**E1. OK-verificado — "time_limit 15 s × logs de cerca de 1.000 s"**
- `executa_grasp_sa.py` usa 15 s (L46): é a origem dos logs de B&B do C1 e do C2 (o log diz "TimeLimit=15s").
- `executa_bnb_3cenarios.py` usa 9.000 s (L31): os logs do C3 ao C5 dizem "TimeLimit=9000s". Não há inconsistência.
- Risco de reprodução: rodar `executa_grasp_sa.py` de novo, com `LIMPAR_RESULTADOS_ANTERIORES = True` (L29), **apaga** os logs de 9.000 s e regenera o C3–C5 com 15 s, que vão estourar o limite. A ordem de execução precisa estar documentada.
- Os resultados também vêm de duas execuções diferentes (máquina e carga possivelmente distintas), o que afeta a comparação de tempos.

**E2. MENOR — regex de extração** (`gera_tabela_cenario.py`, L199–202)
- `[\d\.]+` funciona para o formato atual (`7920.00`, sem separador de milhar).
- Falha com valores negativos (uma "Redução %" negativa descarta o log em silêncio), com separador de milhar (`7,920.00` vira 7) e com notação científica (`v07_cache_e_regex.py`).
- O BKS é o menor custo entre os logs da pasta. Ele recebe o rótulo de "Ótimo Global Comprovado" se **qualquer** log tiver a string de prova. Isso só está correto porque o B&B rodou até o fim.
- Recomendação: usar `-?[\d.,]+` com normalização, ou gravar e ler um CSV/JSON estruturado.

**E3. MENOR — inconsistências em `executa_tudo.py` e `main.py`**
- `executa_tudo.py`:
  - `peso_setup = 50.0` (L307), contra 5,0 no relatório e nos demais scripts;
  - o comentário diz "alpha = 0,3", mas `ALPHA_DEFAULT = 0.7` (L269, L284);
  - os VNDs não incluem Bloco;
  - o MILP roda com 60 s e gap de 5% e recebe o rótulo de "Exato".
- Slug da construtiva RCL: `main.py` usa `aleatorio_a…`, enquanto `executa_grasp_sa.py` usa `rcl_a…`.
- `main.py` não valida o número do cenário.
- Os caminhos `resultados/...` são relativos ao diretório corrente: os scripts precisam ser rodados a partir de `projeto/`, como indicam os logs.

**E4. IMPORTANTE — cache por `id(dados)`** (`heuristicas.py`, L15–48)
- A chave é `(id(dados), len(dados), n_maq, setup)`. Quando uma lista é liberada e outra de mesmo tamanho é criada, o `id` se repete e o cache devolve a instância antiga. Mudanças feitas in-place em `dados` também são ignoradas.
- Evidência (`v07b_cache.py`): **291/300** avaliações erradas com listas recriadas de mesmo tamanho.
- Impacto nos resultados atuais: **nenhum**. Os 5 cenários têm tamanhos diferentes, e os 25 custos foram recalculados de forma independente.
- Impacto em código novo: alto (replicações, busca tabu, instâncias aleatórias). Nos meus testes, chamei `H._CACHE_INSTANCIAS.clear()` antes de cada instância.
- Recomendação: em código novo, limpar o cache por instância ou montar a chave pelo conteúdo, por exemplo uma tupla de (op, família, p, d).

### F. Relatório (`relatorio_grasp_sa.md`) e apêndice

**F1. OK-verificado — números das tabelas** (`v09_relatorio_numeros.py`)
- Todos os custos iniciais e finais, reduções, RPDs, tempos e nós/avaliações das tabelas §4.1, §4.3, §4.4 e §4.5 conferem com os logs, até a 2ª casa decimal.
- Conferem também:
  - médias: 31.356 / 32.130 / 33.384;
  - RPD médio e máximo: 1,87/7,46 e 4,79/13,52;
  - ótimos atingidos: 3/5 e 2/5;
  - tempos médio e total: 15,17/75,83; 29,78/148,88; 428,78/2.143,91; 0,72; 0,74;
  - 201.666.064 nós e 117.110 nós; R$ 28.710;
  - iterações em que o GRASP achou o ótimo: 8, 5 e 1 (α = 0,3) e 2 (α = 0,7, no C5);
  - "28,3×" (2.143,91 / 75,83 = 28,27);
  - "até 70%" de redução do warm start (C4: 70,16%).

**F2. IMPORTANTE — "28,3× mais rápido" e "sem perda de qualidade" (§1, §6.2)**
- A razão vem da soma dos tempos e é dominada pelo C3 e pelo C5. Por cenário, a razão de tempo B&B/GRASP-0,3 é 0,025 / 0,37 / 286 / 1,53 / 43.
- No C1 e no C2 o GRASP é **mais lento** que o B&B (40× e 2,7×). No C4, o GRASP-0,7 (106 s) é mais lento que o B&B (69 s).
- O B&B entrega uma prova de otimalidade, e o GRASP não. Sem o B&B, não haveria como saber que o GRASP achou o ótimo.
- Recomendação: apresentar as razões por cenário (ou a mediana) e deixar claro que os dois métodos produzem coisas diferentes.

**F3. CRÍTICO (afirmação indevida) — §5.2.3 e §6**
- "Variância nula no resultado final", "estabilidade estatística" e "margem de segurança estatística" não se sustentam: houve **uma execução por configuração**, sem semente. Igualdade entre α = 0,3 e α = 0,7 em 5 cenários não é variância. O experimento C6 mostra variabilidade real entre sementes no GRASP e no SA.
- "SA … estagnou em mínimos locais nos Cenários 3, 4 e 5" está errado em parte: o SA-EDD atingiu o ótimo no C5 (RPD 0%). Além disso, o SA-RCL não terminou em ótimo local (ver C5 acima).
- Recomendação: remover essas expressões ou substituí-las por resultados de ≥ 10 replicações.

**F4. IMPORTANTE — escopo do "ótimo global" (§1, §4, §5.1.1, §6.1)**
- Ver A5 (ótimo só entre cronogramas semiativos) e B1 (validade condicionada à desigualdade triangular). As duas ressalvas precisam aparecer no texto.

**F5. MENOR — afirmações imprecisas**
- "Programação dinâmica em O(M)" (§5.1.2): é uma recorrência, e o custo por nó é O(n·M) por causa dos LBs.
- "84.000–108.000 nós/s" (§5.1.5): ver B4.
- "evitando regiões inviáveis" (§5.2.2): toda permutação é viável.
- Bloco "sem quebrar a economia de setup" (§3.2, §5.2.2): ver C2.
- "100 iterações independentes": são 101 (iteração 0 incluída).
- "Redução (%)": para o GRASP e o SA-RCL ela é medida contra **uma** construção aleatória, então não é comparável entre métodos (o 81% do α = 0,7 só reflete uma partida pior). Sugiro remover a coluna ou medir todos contra a EDD.
- "Encontrou essa mesma sequência ótima": é verdade no C3 e no C5. No C1 existem 2 ótimos alternativos, e métodos diferentes acharam sequências diferentes.

**F6. IMPORTANTE — documentação de IA** (`IA_codigos.txt`, Apêndice A)
- Os documentos cobrem só o MILP e o Gantt (mais prompts auxiliares). **Não** há prompts para o B&B, o GRASP, o SA, os executores, `gera_tabela_cenario.py` nem para a redação de `relatorio_grasp_sa.md`, que têm o mesmo estilo de texto gerado.
- Há referências a arquivos que não existem no pacote: `heuristicas_teste.py`, `main_teste.py` e `uso_ia.md` (o cabeçalho de `leitor_dados.py` diz `leitor_dados_teste.py`).
- O warm start "com a construtiva EDD" (IA_codigos §2) é, no código, EDD + VND.
- O apêndice afirma "ajuste dos parâmetros estocásticos do GRASP", mas não há experimento de calibração.
- `IA_codigos.txt` contém texto dirigido ao aluno ("Se quiser, posso montar…", "Dica de apresentação") que não deveria ir para o anexo.
- Recomendação: completar o apêndice com os prompts dos componentes que faltam.

**F7. Registro — arquivo não revisado**
- `trabalho original.rar` não foi aberto: não há extrator RAR no ambiente.

---

## (iii) Tabela de verificação dos custos dos logs

Recalculei com um simulador independente (`comum.simular`). Os resultados foram idênticos a `heuristicas.avaliar_sequencia`. Todas as sequências são permutações válidas das OPs do cenário.

| Log | Custo registrado (R$) | Custo recalculado (R$) | Confere? |
|---|---:|---:|:---:|
| cenario1/log_cenario1_edd_bnb_exato | 7.920,00 | 7.920,00 | sim |
| cenario1/log_cenario1_edd_simulated_annealing | 7.920,00 | 7.920,00 | sim |
| cenario1/log_cenario1_rcl_a0.3_grasp_a0.3_it100 | 7.920,00 | 7.920,00 | sim |
| cenario1/log_cenario1_rcl_a0.3_simulated_annealing | 7.920,00 | 7.920,00 | sim |
| cenario1/log_cenario1_rcl_a0.7_grasp_a0.7_it100 | 7.920,00 | 7.920,00 | sim |
| cenario2/log_cenario2_edd_bnb_exato | 20.790,00 | 20.790,00 | sim |
| cenario2/log_cenario2_edd_simulated_annealing | 20.790,00 | 20.790,00 | sim |
| cenario2/log_cenario2_rcl_a0.3_grasp_a0.3_it100 | 20.790,00 | 20.790,00 | sim |
| cenario2/log_cenario2_rcl_a0.3_simulated_annealing | 20.790,00 | 20.790,00 | sim |
| cenario2/log_cenario2_rcl_a0.7_grasp_a0.7_it100 | 20.790,00 | 20.790,00 | sim |
| cenario3/log_cenario3_edd_bnb_exato | 42.570,00 | 42.570,00 | sim |
| cenario3/log_cenario3_edd_simulated_annealing | 43.380,00 | 43.380,00 | sim |
| cenario3/log_cenario3_rcl_a0.3_grasp_a0.3_it100 | 42.570,00 | 42.570,00 | sim |
| cenario3/log_cenario3_rcl_a0.3_simulated_annealing | 43.470,00 | 43.470,00 | sim |
| cenario3/log_cenario3_rcl_a0.7_grasp_a0.7_it100 | 42.570,00 | 42.570,00 | sim |
| cenario4/log_cenario4_edd_bnb_exato | 41.040,00 | 41.040,00 | sim |
| cenario4/log_cenario4_edd_simulated_annealing | 44.100,00 | 44.100,00 | sim |
| cenario4/log_cenario4_rcl_a0.3_grasp_a0.3_it100 | 41.040,00 | 41.040,00 | sim |
| cenario4/log_cenario4_rcl_a0.3_simulated_annealing | 46.590,00 | 46.590,00 | sim |
| cenario4/log_cenario4_rcl_a0.7_grasp_a0.7_it100 | 41.040,00 | 41.040,00 | sim |
| cenario5/log_cenario5_edd_bnb_exato | 44.460,00 | 44.460,00 | sim |
| cenario5/log_cenario5_edd_simulated_annealing | 44.460,00 | 44.460,00 | sim |
| cenario5/log_cenario5_rcl_a0.3_grasp_a0.3_it100 | 44.460,00 | 44.460,00 | sim |
| cenario5/log_cenario5_rcl_a0.3_simulated_annealing | 48.150,00 | 48.150,00 | sim |
| cenario5/log_cenario5_rcl_a0.7_grasp_a0.7_it100 | 44.460,00 | 44.460,00 | sim |

Custos iniciais também conferidos:
- EDD (determinística): 15.300 / 24.570 / 86.490 / 151.110 / 111.960, todos iguais aos logs.
- RCL: as 15 sequências reconstruídas a partir das linhas "Escolhida" dos logs conferem.

---

## Scripts do revisor (`/home/claude/revisao`)

| Script | O que verifica | Tempo aproximado |
|---|---|---|
| `comum.py` | Simulador independente, leitor de CSV próprio, stub do gurobipy | — |
| `v01_dados_e_logs.py` | Leitura dos dados, custos dos 25 logs, Gantt × simulador, custos EDD | ~3 s |
| `v02_bnb.py` | B&B × força bruta (C1 e 32 instâncias aleatórias com n = 7 a 9) | ~12 s |
| `v03_lb.py` | Admissibilidade nó a nó de LB_indiv e LB_cap; contraexemplo com matriz não triangular | ~60 s |
| `v04_bnb_independente_c2.py` | B&B próprio que prova o ótimo do C2 | ~1 s |
| `v05_ociosidade.py` | LP de temporização ótima com ociosidade inserida (scipy/HiGHS) | ~2 s |
| `v06_heuristicas.py` | RCL, vizinhanças, VND, ciclos do SA, aceitação em T0, reprodutibilidade | ~40 s |
| `v07_cache_e_regex.py`, `v07b_cache.py` | Bug do cache por `id()`, regex da tabela | <1 s |
| `v08_orcamento.py` | SA com 6.750 × 202.500 avaliações (10 sementes), GRASP com 5 sementes (C3) | ~45 s |
| `v09_relatorio_numeros.py` | Agregados do relatório, razões por cenário, nós/s, SA × ótimo local | ~5 s |
| `v10_parser.py` | Robustez do parser com CSVs malformados (`csv_teste/`) | <1 s |
