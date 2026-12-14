# Registro de Passos — Etapa Final (Busca Tabu + Testes de Hipótese)

Data: 13/12/2026. Este registro documenta, em ordem, tudo o que foi feito nesta etapa, para auditoria e para o Apêndice de transparência no uso de IA.

## Pedido (prompt literal)

> precisamos continuar o trabalho. Utilize todos os arquivos para fazer uma revisão caso necessário(disponha um agente somente para isso). Agora a ultima parte é fazer a adição do método de metaheuristica busca tabu. Não edite o código já feito, quero adicionar mais esse método de busca a após fazer todas as verificações necessárias, fazer comparações entre os resultados já obtidos. Faça testes de hipótese para todos os métodos para que seja possível verificar estatisticamente qual seria mais efetivo. Leve o tempo necessário, preciso que tudo seja verificado nos mínimos detalhes.

## Passo a passo

| # | Passo | Resultado / evidência |
| :-: | :--- | :--- |
| 1 | Extração do zip e leitura de todo o código, logs, relatório e apêndice | 7 arquivos `.py` originais, 5 cenários, 25 logs. O `trabalho original.rar` não pôde ser aberto (não há extrator RAR no ambiente). |
| 2 | Registro do hash MD5 dos 7 arquivos originais, para garantir que não seriam editados | Conferido no fim (passo 17): todos idênticos. |
| 3 | Disparo de um **agente revisor independente**, só leitura, com relatório em `revisao/RELATORIO_REVISAO.md` | Achados resumidos no §2 do relatório. Críticos: cronograma semiativo, orçamento desigual GRASP × SA, afirmações estatísticas com uma única execução. Importante: bug latente do cache por `id(dados)`. |
| 4 | Criação de `_compat_gurobi.py` | Permite importar `heuristicas.py` sem o Gurobi; não faz nada se o Gurobi existir. |
| 5 | Implementação de `busca_tabu.py`, reaproveitando `_compilar_instancia` e `_avaliar_indices` | Mesma função objetivo dos outros métodos. |
| 6 | Escrita de `verifica_busca_tabu.py` (V1–V5) | Todas passaram: erro incremental 0, vizinhanças idênticas, trajetória igual à da referência ingênua, força bruta no C1. |
| 7 | **1º piloto** de duração tabu (sementes 101–103) | Resultados insensíveis à duração tabu, sinal de defeito. |
| 8 | Diagnóstico | Ciclo de período 2 no C2 (R$ 21.390 ↔ 21.210) e platô no C5. Causa: o atributo tabu marcava só a OP "principal", e movimentos equivalentes desfaziam o passo anterior. |
| 9 | **Correção:** o atributo passa a valer para toda OP que muda de posição; a referência ingênua da verificação foi reescrita com a mesma regra | Verificações V1–V5 passaram de novo. |
| 10 | **2º piloto** (sementes 101–105; C3, C4 e C5; 5 durações) | U[n/4, n/2] e U[5, 10] com 100% de acerto. Escolhida U[n/4, n/2], que escala com n. Arquivos em `resultados_estatisticos/piloto/`. |
| 11 | Proteção contra o bug do cache (`_instancia_segura`) | Testada com o cache adulterado: detecta e recompila. |
| 12 | `executa_busca_tabu.py`: execução única nos 5 cenários (semente 1), com logs e Gantts e as tabelas PNG regeneradas (versão anterior guardada como `*_antes_busca_tabu.png`) | Ótimo nas 10 execuções. Tabela e Gantt conferidos visualmente. |
| 13 | `experimento_estatistico.py`: 6 métodos × 5 cenários × 30 sementes = 900 execuções; custo de toda execução reconferido por `avaliar_sequencia` | Concluído (~35 min, 2 processos), sem nenhuma falha de conferência. |
| 14 | `analise_estatistica.py`: implementações próprias de Dunn, Holm, A12 e Nemenyi, validadas | Para 2 grupos, Dunn z² = H de Kruskal-Wallis (erro 4 × 10⁻¹⁴); Holm e A12 conferidos em casos conhecidos; q de Nemenyi = 2,850 (tabela de Demšar). Script testado antes com dados sintéticos. |
| 15 | `experimento_orcamento_igual.py`: tempo igual (C3–C5, 540 execuções), calibrado com as sementes 201–205 | Tempos medidos equivalentes entre os métodos. A BT segue com 100% de acerto. |
| 16 | Gráficos revisados visualmente (rótulos sobrepostos corrigidos; paleta validada para daltonismo) | 5 figuras por experimento em `resultados_estatisticos/**/figuras`. |
| 17 | Relatório `relatorio_busca_tabu_estatistica.md`, com números gerados direto dos CSV e conferidos | Corrigidos 4 trechos imprecisos encontrados na conferência. |
| 18 | Verificação final independente pelo agente revisor (código novo + números do relatório); relatório em `revisao/verificacao_final/VERIFICACAO_FINAL.md` | Nenhum achado crítico. BT ingênua escrita do zero pelo revisor: 42/42 trajetórias idênticas. 10/10 linhas reproduzidas. Todos os testes recalculados sem divergência. 3 achados importantes de interpretação (abaixo). |
| 19 | Resposta aos achados: (a) limite de tempo opcional na BT (`tempo_limite`) e experimento com T/2 e T/4; (b) BT a partir de 30 permutações aleatórias por cenário e contagem de trajetórias distintas (`experimento_bt_robustez.py`); (c) ressalva do ajuste de parâmetros na conclusão; (d) Wilcoxon exato (validado contra a enumeração de 2ᵐ sinais, erro 0); (e) família incluída em `_instancia_segura`; (f) correções de redação e de números (iterações, avaliações, "inverte") | Com T/2, a BT ainda vence os 4 concorrentes no C3 e no C4; no C5 não há diferença significativa. Partida aleatória: 150/150 no ótimo. A conclusão do relatório foi ajustada. Após as mudanças, `verifica_busca_tabu.py` passou e 8/8 linhas de BT do experimento principal foram reproduzidas com o código atual. |

| 20 | **Próximo passo, a pedido do usuário** ("Faça as adições do próximo passo"): consolidação em `relatorio_final.md`, com o relatório anterior mantido inalterado | Hipóteses do modelo explicitadas (§2.3); descrições do Bloco, do SA e do B&B corrigidas; Busca Tabu incorporada à metodologia e às tabelas por cenário; análise estatística resumida (§5); **§5.2 do relatório anterior reescrita** com os números das replicações (§6.2); conclusões e ressalvas atualizadas. Conferida a aceitação real do SA em T₀: 53–60% (a calibração visa 45%). |

## Arquivos criados (nenhum arquivo original foi alterado)

```
REGISTRO_DE_PASSOS.md                      este arquivo
relatorio_busca_tabu_estatistica.md        relatório desta etapa
relatorio_final.md                         relatório consolidado (anterior + esta etapa + correções)
revisao/                                   relatório e scripts do agente revisor
teste/_compat_gurobi.py
teste/busca_tabu.py
teste/verifica_busca_tabu.py
teste/piloto_busca_tabu.py
teste/executa_busca_tabu.py
teste/experimento_estatistico.py
teste/experimento_bt_robustez.py
teste/experimento_orcamento_igual.py
teste/analise_estatistica.py
resultados/cenario_N/log_*busca_tabu.txt, gantt_*busca_tabu.png, tabela_comparativa_cenario_N_antes_busca_tabu.png
resultados_estatisticos/                   replicacoes.csv, testes (CSV), resumo_testes.txt, figuras/
resultados_estatisticos/orcamento_igual/   idem, para o experimento de tempo igual
resultados_estatisticos/piloto/            pilotos de parâmetros da Busca Tabu
resultados_estatisticos/robustez_bt/       BT com tempo limitado, partidas aleatórias, trajetórias distintas
```

Arquivos regenerados: `resultados/cenario_N/tabela_comparativa_cenario_N.png`, agora incluindo a BT, pelo `gera_tabela_cenario.py` original, sem alteração no código.

## Para o Apêndice A (transparência no uso de IA)

| Objetivo | Prompt literal | Resultado / validação |
| :--- | :--- | :--- |
| Busca Tabu, revisão e testes estatísticos | (prompt acima) | Revisão por agente independente; Busca Tabu em arquivo novo validada contra uma implementação de referência e contra força bruta; 900 + 540 execuções com sementes controladas; testes não paramétricos com correção de Holm. O defeito de ciclagem da 1ª versão foi detectado no piloto e corrigido antes do experimento. |

## Verificação final independente

Ver os passos 18 e 19 e `revisao/verificacao_final/VERIFICACAO_FINAL.md`. Achados importantes e o que foi feito com cada um:

1. **"Tempo igual" circular para a BT** → a BT foi reexecutada com T/2 e T/4 (§7.1 do relatório), e a frase "única que mantém 100% com tempo limitado" foi substituída pelos resultados medidos.
2. **Parâmetros da BT ajustados nas mesmas instâncias** → ressalva explícita no Resumo e na Conclusão.
3. **BT-EDD quase determinística** → tabela de trajetórias distintas e teste com partidas aleatórias (150/150) (§7.2).

---

# Etapa: Algoritmo Genético (13/12/2026)

## Pedido (prompt literal)

> Faça os mesmos passos agora adicionando a metaheuristica de algoritmo genético.

## Passo a passo

| # | Passo | Resultado / evidência |
| :-: | :--- | :--- |
| AG-1 | Conferência do workspace após a pausa e registro do MD5 de **todos** os arquivos existentes, incluindo os da etapa da Busca Tabu (`md5_antes_ag.txt`), com cópia completa do projeto | Base para provar que nada anterior foi editado |
| AG-2 | Implementação de `algoritmo_genetico.py`: permutação, torneio binário, OX/PMX, mutação por inserção, elitismo, rejeição de clones, limite de tempo opcional | Reaproveita o avaliador oficial e a proteção `_instancia_segura` |
| AG-3 | `verifica_algoritmo_genetico.py` (G1–G6, 32 verificações) | Tudo passou: exemplos de livro-texto de OX e PMX; 20.000 testes de propriedade; elitismo; ausência de clones; reprodutibilidade; força bruta no C1; limite de tempo |
| AG-4 | Observação: a configuração provisória (P = 50, OX) dava RPD de 32% no C4 → piloto necessário | — |
| AG-5 | **Piloto, rodada 1** (8 combinações, 240 execuções, sementes 101–105) | PMX domina o OX (RPD de 0,9–4,8% contra 9,2–9,4%); a melhor foi P = 100, pm = 0,3, PMX |
| AG-6 | **Piloto, rodada 2** (P ∈ {100, 200} × pm ∈ {0,1; 0,3}) | P = 200 com 70% de acerto e 3,6 s; P = 100 com 60% e 1,7 s. Escolhida P = 100 (melhor relação qualidade/tempo; mesma faixa de tempo da BT) |
| AG-7 | Verificações refeitas com os parâmetros finais | 32/32 OK |
| AG-8 | `executa_algoritmo_genetico.py`: execução única, logs, Gantt e tabelas PNG (a anterior foi guardada como `*_antes_algoritmo_genetico.png`) | Ótimo em 8 das 10 execuções; RCL ficou acima do ótimo no C3 (+1,48%) e no C4 (+7,89%) |
| AG-9 | `experimento_estatistico_ag.py principal`: 300 execuções; o arquivo combinado tem as 900 anteriores (idênticas) + 300 | AG: 119/150 (EDD) e 113/150 (RCL) no ótimo |
| AG-10 | `experimento_estatistico_ag.py orcamento`: AG com limite real de tempo T, 180 execuções, 1 processo | AG: 30/90 e 26/90 → o pior com tempo igual |
| AG-11 | `analise_estatistica_com_ag.py`: os mesmos testes com 8 métodos, importando `analise_estatistica.py` sem editá-lo; diagrama CD redesenhado para 8 métodos; paleta de 8 cores validada | Figuras conferidas visualmente; títulos explicam a sigla "AG" |
| AG-12 | Comparação das decisões com 6 e com 8 métodos | Principal: 0 de 120 mudaram. Tempo igual: 10 de 90 perderam a significância (Dunn com postos conjuntos e Holm sobre 28 pares); relatado na §6.3 do relatório do AG |
| AG-13 | Relatório `relatorio_algoritmo_genetico_estatistica.md`; números conferidos contra os CSV | 4 imprecisões corrigidas (tempo do C5-EDD na tabela, faixa "12 a 34×", lista de métodos melhores que o AG com tempo igual, pares significativos da BT com 8 métodos) |
| AG-14 | Consolidado `relatorio_final.md` atualizado com o AG (versão anterior guardada em `relatorio_final_v1_sem_AG.md`) | 38 edições |
| AG-15 | Revisão independente do AG pelo agente revisor (`revisao/revisao_ag/REVISAO_AG.md`) | Nenhum achado crítico. OX/PMX conferidos contra implementações do revisor em 50.000 casos; contagem de avaliações e elitismo conferidos; 5/5 linhas do modo principal reproduzidas; testes com 8 métodos recalculados sem divergência; integridade 22/22 + 7/7 |
| AG-16 | Resposta aos achados: (a) **explicação corrigida** das 10 decisões perdidas (a causa principal são os postos conjuntos do Dunn, não o Holm); (b) teste de robustez **Mann-Whitney par a par + Holm** acrescentado ao `analise_estatistica_com_ag.py`; (c) Holm aplicado aos testes pareados; (d) ressalvas: viés de ajuste nos dois sentidos, empate pm = 0,1/0,3, limite rígido × parâmetros calibrados, não reprodutibilidade das execuções com limite de tempo, ~1/6 de avaliações repetidas; (e) docstrings corrigidas (piloto e AG) | Pelo Mann-Whitney-Holm, **nenhuma decisão anterior se perde** nos dois experimentos. Pareados: todos significativos com Holm (AG × SA no C3 no limite, p = 0,042) |

## Para o Apêndice A (transparência no uso de IA)

| Objetivo | Prompt literal | Resultado / validação |
| :--- | :--- | :--- |
| Algoritmo Genético e testes com 8 métodos | "Faça os mesmos passos agora adicionando a metaheuristica de algoritmo genético." | AG em arquivo novo, validado contra exemplos de livro-texto e força bruta; piloto em 2 rodadas; 300 + 180 execuções; testes não paramétricos com Holm; revisão independente |
