# Verificação Final Independente — Busca Tabu e Análise Estatística (PRO640)

Data: 13/12/2026. Nesta verificação o revisor só leu arquivos em `/home/claude/projeto` e `/home/claude/original_intocado`. Os scripts estão em `/home/claude/revisao_final`:

| Script | O que verifica |
|---|---|
| `t01_bt_ingenua.py` | Busca Tabu ingênua escrita do zero × versão rápida |
| `t02_reproducao.py` | Reexecução de linhas dos CSVs |
| `t03_estatistica.py` | Recálculo independente dos testes |
| `t04_numeros_relatorio.py` | Números do relatório × CSVs |
| `t05_custo_avaliacao_bt.py` | Quanto custa cada "avaliação" contada pela BT |

Todos rodaram com `sys.dont_write_bytecode`, em menos de 1 min de CPU cada.

Legenda de severidade: **CRÍTICO**, **IMPORTANTE**, **MENOR**, **OK**.

---

## Resumo

- A Busca Tabu está correta. Uma BT ingênua que escrevi do zero (simulador, vizinhos e lista tabu próprios) reproduziu **exatamente** a trajetória da versão rápida em **42 de 42** instâncias aleatórias (n = 3 a 9). Os testes incluíram prazos iguais (muitos empates), 23 aspirações e 383 iterações em que todos os vizinhos eram tabu.
- Os dois experimentos são reprodutíveis: 10 de 10 linhas reexecutadas bateram em custo, sequência e número de avaliações.
- Todos os testes estatísticos conferem com o meu recálculo independente: Kruskal-Wallis, Dunn com correção de empates, Holm, A12, Fisher, Holm de Fisher, qui-quadrado, Friedman, Iman-Davenport, CD de Nemenyi e Wilcoxon. Houve 0 divergências nos dois experimentos.
- Quase todos os números do relatório conferem. A exceção é um número de iterações, "82 a 298", que mistura mediana e média.
- **Não há nenhum achado crítico.** Os pontos importantes são de interpretação:
  1. o experimento de "tempo igual" é circular para a BT;
  2. os parâmetros da BT foram ajustados nas mesmas 5 instâncias;
  3. a BT-EDD é praticamente determinística: nos cenários C1 e C4 as 30 "replicações" são a mesma execução.
- **Integridade:** os 7 arquivos originais estão intactos (`md5sum -c` OK). As 5 imagens `tabela_comparativa_cenario_N.png` foram regeneradas (sobrescritas), mas os backups `*_antes_busca_tabu.png` são byte a byte idênticos aos originais de `original_intocado`.

---

## 1. Busca Tabu (`teste/busca_tabu.py`)

**1.1 OK — corretude por comparação independente.** (`t01_bt_ingenua.py`)
- Minha versão avalia todos os vizinhos por completo e define o tabu comparando as sequências inteiras: um vizinho é tabu se alguma posição k com `v[k] ≠ s[k]` tem `(v[k], k)` proibido. A aspiração é "custo < melhor global − ε" e a reserva é "menor custo entre todos, se nenhum for admissível".
- Usei a mesma semente e o mesmo consumo do gerador aleatório: um `choice` por iteração entre os empates, na ordem de geração, e depois um `randint` para a tenure.
- Resultado: **42/42 instâncias com trajetória, melhor custo e sequência idênticos.**
- Cobertura do teste:
  - n = 3 a 9;
  - 1/3 das instâncias com todos os prazos iguais, para forçar empates;
  - tenure pequena (U[3,5]) e enorme (U[40,60]);
  - 23 aspirações e 383 iterações no ramo de reserva.

  A contagem `iteracoes_todos_tabu` bateu com a minha.

**1.2 OK — revisão linha a linha dos pontos sutis.**
- **Corte exato** (L321–325). O corte só existe depois que há um candidato admissível, e o limite é `melhor_adm + ε`. Os custos parciais não diminuem (cada termo é ≥ 0).
  - Um vizinho cortado tem custo > melhor_adm + ε, então não seria escolhido. Isso vale também para empates (|c − melhor| ≤ ε nunca é cortado) e para tabus que aspirariam: uma aspiração só seria escolhida se tivesse custo ≤ melhor_adm.
  - Enquanto não há admissível, o corte é infinito, então a reserva (todos tabu) vê todos os vizinhos.
- **Atributo tabu** (L221–228, L369–371). Os intervalos `[p, q]` de `_aplicar` cobrem todas as posições alteradas: inserção `[min, max]`; swap `[i, j]`; bloco `[min(i,j), max(i,j)+1]`. Todas as OPs que saem de uma posição são marcadas.
- **Tenure.** `expira = it + t` com o teste `>= it` proíbe o atributo durante exatamente t iterações. Há um sorteio por iteração, comum a todas as OPs movidas, como está documentado.
- **Parada.** `max_iter = 50n` ou `10n` iterações sem melhora. Os logs confirmam: C1 com 82 iterações = 10·8 + 2.
- **Movimentos.** As exclusões de duplicatas estão corretas: inserção com j = i−1; swap adjacente quando a inserção está ativa. A verificação V1/V2 do projeto confirma 15.725 vizinhos com erro 0 e os mesmos conjuntos (1.404 movimentos contra 1.452 no C4).

**1.3 OK — `verifica_busca_tabu.py`** (rodado com `PYTHONDONTWRITEBYTECODE=1`): **todas as verificações passaram**, em 5,8 s.

**1.4 MENOR — a "referência ingênua" de V3 não é totalmente independente.**
- Ela reutiliza `bt._movimentos` e `bt._aplicar` (L106 e L116 de `verifica_busca_tabu.py`).
- O contador `violacoes` é tautológico: por construção, só pode dar 0.
- A cobertura independente é a do meu `t01`.
- Correção sugerida: no relatório, descrever V3 como "mesma geração de movimentos, avaliação completa" ou citar o teste independente.

**1.5 MENOR — `_instancia_segura` confere só op, p e d** (L63–65), não a família.
- Se `dados` fosse alterado no lugar só na família, o cache continuaria devolvendo dados antigos.
- Não afeta os experimentos: os dados não são alterados e cada cenário tem um tamanho diferente.
- Correção: incluir `familia` na conferência.

**1.6 MENOR — "avaliações" da BT não são comparáveis às do GRASP e do SA.**
- Uma avaliação da BT reaproveita o prefixo e pode ser interrompida pelo corte. Pelas posições simuladas, ela custa no máximo cerca de 70–73% de uma avaliação completa (`t05`: C3 83.013 contadas ≤ 60.463 equivalentes; C4 363.636 ≤ 255.933).
- A coluna "Avaliações (mediana)" do §5 parece comparar coisas iguais, mas não compara.
- Correção: nota de rodapé ou coluna de "avaliações completas equivalentes". O tempo já é a medida justa.

**1.7 MENOR — docstring desatualizada.** `parametros_padrao` (L76) cita `resultados_estatisticos/piloto_busca_tabu.csv`, mas os arquivos estão em `resultados_estatisticos/piloto/`.

---

## 2. Experimentos (`experimento_estatistico.py`, `experimento_orcamento_igual.py`)

**2.1 OK — as configurações antigas são idênticas às de `executa_grasp_sa.py`.**
- GRASP: α = 0,3 e 0,7, 100 iterações, VND com Inserção + Swap + Bloco, `seq_inicial` construída pela RCL de mesmo α.
- SA: partindo da EDD (peso 5,0) e da RCL α = 0,3, com `taxa = 0,95`, `L = 50` e `temp_inicial = None`.

**2.2 OK — sementes e reprodutibilidade.** (`t02_reproducao.py`)
- `random.seed(semente)` é chamado antes da construtiva.
- Reexecutei 7 linhas sorteadas de `replicacoes.csv`, incluindo GRASP-0,3 no C5 (1,17 milhão de avaliações), e 3 linhas de `orcamento_igual`. Em **10 de 10**, custo final, custo inicial, sequência e avaliações foram **idênticos**.
- No relatório, as linhas de BT dos cenários 3–5 aparecem iguais nos dois CSVs (180 de 180), o que é coerente: são os mesmos parâmetros e as mesmas sementes.

**2.3 OK — o bug do cache `id(dados)` não afeta os experimentos.**
- `_dados()` mantém uma lista viva por cenário em cada processo, e os 5 cenários têm tamanhos diferentes. A BT ainda usa `_instancia_segura`.
- Cada custo é reconferido por `avaliar_sequencia` (L116–118).

**2.4 IMPORTANTE — BT-EDD é quase determinística (pseudorreplicação).**
- Com a partida EDD, que é determinística, o único sorteio é a tenure e o desempate.
- Número de trajetórias distintas em 30 sementes (medido pelo nº de avaliações distintas): **C1 = 1, C2 = 21, C3 = 16, C4 = 1, C5 = 20**. O SA-EDD é ainda mais concentrado no número de avaliações (fixo por desenho).
- Nos cenários C1 e C4, os "30/30" da BT-EDD equivalem a **uma** execução repetida 30 vezes. "300 de 300" e "100% de acerto" medem pouca variabilidade real.
- Os testes não ficam inválidos: a distribuição da BT-EDD é de fato degenerada. Mas a evidência de **robustez** é menor do que o número sugere.
- Correção: informar o número de trajetórias distintas e apoiar a conclusão sobre robustez principalmente na BT-RCL (25–28 trajetórias distintas nos cenários 3–5). Se possível, testar partidas perturbadas.

**2.5 IMPORTANTE — o experimento de "tempo igual" é circular para a BT.**
- O orçamento T é o tempo mediano da própria BT, que roda **sem limite e com os parâmetros padrão**. Só o GRASP e o SA foram restringidos.
- Por isso, "a BT é a única que mantém 100% com tempo limitado" (§1 item 4, §7, §9) não foi testado: a BT nunca teve o tempo limitado.
- Arredondamentos: o GRASP α = 0,7 no C4 roda com `max_iter = 2`, ou seja, apenas 3 buscas locais, e com tempo mediano de 1,22 s contra 1,02 s da BT.
- Correção: reformular como "dado o tempo que a BT precisa, ...". Se possível, repetir com um limite de tempo comum aplicado a todos, inclusive à BT, por exemplo T/2, T e 2T.

**2.6 IMPORTANTE — viés de ajuste.**
- Os parâmetros da BT foram escolhidos num piloto **nos mesmos cenários 3–5**, com o critério de 100% de acerto. GRASP e SA não foram reajustados.
- O relatório reconhece isso em "Limitações", mas a recomendação final ("método mais efetivo") não leva isso em conta.
- Correção: deixar a ressalva explícita na conclusão.

**2.7 MENOR — medição de tempo.** As execuções rodaram com 2 processos paralelos, possivelmente junto com outras cargas. Isso não altera conclusões com A12 = 0, mas as razões (5×, 20×, 11×) são aproximadas.

---

## 3. Análise estatística (`analise_estatistica.py`)

**3.1 OK — recálculo independente.** (`t03_estatistica.py`)
- **Kruskal-Wallis (scipy):** H e p conferem.
- **Dunn:** reimplementei com postos combinados e variância `N(N+1)/12 − Σ(t³−t)/(12(N−1))`. O z confere em todos os pares e o p de Holm em todos (0 divergências; 60 pares no experimento principal e 45 no de tempo igual).
- **A12:** calculei como `1 − U/(mn)` usando o U de Mann-Whitney do scipy. A direção para minimização está correta: valores > 0,5 significam que A dá RPD menor. 0 divergências.
- **Fisher:** reimplementei pela hipergeométrica bilateral; Holm confere. 0 divergências.
- **Qui-quadrado:** a estatística é idêntica. Com p assintótico ≤ 2 × 10⁻¹³ e uma permutação minha com outra semente (p ≈ 2 × 10⁻⁴, o mínimo para 5.000 permutações), a decisão é a mesma. O p do CSV, 5 × 10⁻⁵, é o piso de 20.000 permutações.
- **Friedman e Iman-Davenport:** implementação própria com correção de empates: χ² = 19,151 (p = 0,0018), F = 13,097 (p = 9,7 × 10⁻⁶), q = 2,850 e CD = 3,372. Igual ao CSV. Para o tempo também confere (20,20 e 16,83).
- **Holm:** a forma está correta (step-down com máximo acumulado).
- **ε² = H/(N−1):** correto.
- **Limiares de A12:** 0,56 / 0,64 / 0,71, como em Vargha-Delaney. Correto.

**3.2 MENOR — Wilcoxon por aproximação normal.**
- Todas as diferenças não nulas favorecem a BT. O p exato do teste de sinais com troca de sinal é `2/2^m`. Comparação:

| Experimento | Cenário | p exato | p do scipy | Efeito da aproximação |
|---|---|---:|---:|---|
| Principal | C2 | 3,1 × 10⁻⁵ | 1,3 × 10⁻⁴ | conservadora |
| Tempo igual | C3 | 0,0156 | 0,0114 | ligeiramente anticonservadora |
| Tempo igual | C5 | 0,0156 | 0,0178 | conservadora |

- As conclusões não mudam.
- Correção: reportar o p exato por permutação de sinais, ou avisar que é aproximação.

**3.3 MENOR — multiplicidade e empates.**
- O Holm é aplicado dentro de cada cenário (15 pares). Não há correção entre cenários nem entre respostas (RPD, acerto, tempo).
- As aproximações assintóticas de KW e Dunn com 21 de 30 células constantes são pouco confiáveis, mas os efeitos são enormes e o Fisher (exato) concorda.
- Basta mencionar como limitação.

**3.4 OK — Friedman com N = 5 tem pouco poder.** O próprio relatório destaca isso, e o C1, todo empatado, não contribui. Está correto que nenhum par ultrapasse a CD.

---

## 4. Relatório `relatorio_busca_tabu_estatistica.md` — números

Conferi tudo com `t04_numeros_relatorio.py` e `t03`.

**4.1 OK — números que conferem.**
- **Tabela §5:** RPD médio, % de acerto e tempo **mediano** das 30 células.
- **Tabela global:** 147/150 e 150/150 (GRASP), 71/150 e 59/150 (SA), 150/150 e 150/150 (BT); tempos médios 6,541 / 12,998 / 0,050 / 0,053 / 0,487 / 0,503; avaliações medianas 223.602 / 305.711 / 6.750 / 83.482 / 78.323.
- **Contagens:** 300/300 da BT; 90/90 no tempo igual; 50, 48, 64, 62 de 90.
- **BT:** tempo mediano de 0,019 a 1,133 s.
- **Razões de tempo GRASP-0,3 / BT (C3, C4, C5):** com a BT-EDD dá 4,9×, 20,2× e 10,9×; com a BT-RCL dá 5,2×, 18,3× e 11,6×. Os "cerca de 5×, 20×, 11×" do relatório correspondem à BT-EDD.
- **Avaliações GRASP/SA:** 4,5× (GRASP-0,3 no C1) a 578,9× (GRASP-0,7 no C4). "33 a 579" nos cenários 3–5 confere. "30 mil a 3,9 milhões" confere (medianas 30.457 a 3.907.633).
- **Testes por cenário:**
  - KW: 67,80 / 96,01 / 147,87 / 123,01, com os respectivos p e ε².
  - Dunn: os mesmos 8 pares significativos nos cenários 2–5. Os p de Holm da tabela do §6.2 conferem (2,4 × 10⁻⁴; ≤ 7,6 × 10⁻⁶; 2,8 × 10⁻¹¹; 7,3 × 10⁻¹⁰; 2,0 × 10⁻⁷; ≤ 5,7 × 10⁻⁸; 5,9 × 10⁻¹⁴; 2,9 × 10⁻¹¹).
  - A12 de 0,70 a 0,98, expressos do ponto de vista de BT/GRASP como 1 − A12 quando o SA é o método A. Isso é coerente.
- **Fisher:** C3, GRASP-0,3 × BT: p bruto 0,237.
- **Tempo:** ε² de 0,91 a 0,94. A12 = 0 em todos os 20 pares BT × GRASP. BT mais rápida que SA no C1 (p de Holm ≤ 2,6 × 10⁻⁴).
- **Wilcoxon pareado:** 16/22/29/24 vitórias da BT, 0 do SA, e os p 1,3 × 10⁻⁴; 3,6 × 10⁻⁵; 2,5 × 10⁻⁶; 1,8 × 10⁻⁵.
- **Friedman:** postos médios 2,60 / 3,00 / 4,70 / 5,50; χ² = 19,15; F = 13,10; CD = 3,37.
- **Tempo igual:**
  - tabela completa de RPD e % de acerto;
  - KW 53,48 / 50,30 / 19,61 e os p;
  - Dunn: C3 com A12 0,85, 0,70 e 0,72–0,74; C4 com 0,70–0,83; C5 com 0,67;
  - Fisher: no C3, só SA-EDD × BT é significativo (p Holm 0,041), e SA-RCL × BT não;
  - Wilcoxon 0,011 / 0,0008 / 0,018;
  - tempos medianos 0,29–0,31 / 0,95–1,22 / 0,83–0,95;
  - calibração k = 21/4/8 e 14/2/5; L = 302/645/722.
- **§8:** tabela completa (por exemplo, C3 SA-EDD 83/13/3%; C4 SA-RCL 90/0/10%).
- **§3.3:** piloto v2 com U[1,3] 2,02% / 70% / 0,76 s; U[2,5] 1,03% / 86,7%; U[n/2,n] 0,11% / 96,7% / 1,03 s. Piloto v1 com 33–38% de acerto. Sementes 101–105, C3–C5 e duas construtivas, como dito.
- **§3.4:** 15.725 vizinhos; 1.404 contra 1.452.
- **§3.5:** os 10 logs `*busca_tabu*` com custo ótimo e os tempos citados.

**4.2 MENOR — "de 82 a 298 iterações" (§5) mistura estatísticas.**
- 82 é a mediana do C1. 298 é a **média** da BT-RCL no C4 (297,6); a mediana ali é 280,5 e o máximo é 457.
- Os "54,5 (C5)" são da BT-RCL; juntando as duas BT, a mediana é 51.
- Correção: "mediana de 82 (C1) a 280,5 (C4, BT-RCL); máximo 457".

---

## 5. Afirmações que os dados não sustentam (ou sustentam só em parte)

**5.1 IMPORTANTE — "única que não perde qualidade quando o tempo é limitado" / "única que mantém 100% de acerto com tempo limitado"** (§1.4, §7 "Leitura", §9.1). Ver 2.5: a BT não foi limitada.

**5.2 IMPORTANTE — "Método mais efetivo: Busca Tabu".** É defensável no experimento principal: a BT empata em qualidade com o GRASP e é de 5 a 20× mais rápida. A afirmação precisa de três ressalvas: ajuste nas mesmas instâncias (2.6), BT-EDD quase determinística (2.4) e só 5 instâncias.

**5.3 MENOR — "A vantagem do GRASP vinha do orçamento maior; no C3 a ordem se inverte".**
- Com tempo igual, a inversão significativa só ocorre no C3 (SA > GRASP-0,3).
- Nos cenários C4 e C5 não há diferença significativa entre SA e GRASP.
- Correção: "com tempo igual, a vantagem do GRASP sobre o SA desaparece (C4, C5) ou se inverte (C3)".

**5.4 MENOR — "não diferem estatisticamente" (BT × GRASP, p = 1,00).**
- Não rejeitar H0 não é prova de equivalência. Aqui a igualdade é observada: as 4 células têm 100% de acerto, exceto o GRASP-0,3 no C3 com 90%.
- Basta escrever "tiveram desempenho idêntico nas amostras (teto de 100%)".

**5.5 OK — demais afirmações.** "A BT nunca terminou pior que o SA a partir do mesmo ponto", "SA significativamente pior nos cenários 2–5" e "Friedman sem pares acima da CD" estão sustentadas.

---

## 6. Integridade dos arquivos

**6.1 OK.** `cd /home/claude/projeto && md5sum -c /home/claude/md5_originais.txt` dá OK nos 7 arquivos.

**6.2 MENOR — artefatos regenerados.**
- `resultados/cenario_N/tabela_comparativa_cenario_N.png` (5 arquivos) diferem de `original_intocado`, porque foram regeneradas com a BT.
- Os backups `*_antes_busca_tabu.png` são **idênticos** aos originais (`cmp`).
- Os 25 logs e os Gantts originais não foram alterados.
- Também mudaram arquivos `__pycache__/*.pyc` (Python 3.13). São irrelevantes.

**6.3 Registro.** O `trabalho original.rar` continua sem ser aberto. O enunciado não foi conferido, inclusive quanto à hipótese de cronograma semiativo.
