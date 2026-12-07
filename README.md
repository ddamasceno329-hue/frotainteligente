# FrotaInteligente

Sistema de gestão de frotas para uma distribuidora de ração, construído em etapas como projeto de estudo em dados e IA com Python.

> Todos os dados deste projeto são **fictícios**.

🚚 **Painel online:** [frotainteligente-bomfaro.streamlit.app](https://frotainteligente-bomfaro.streamlit.app)

## A empresa

A **Bom Faro Rações** fabrica ração para cães e gatos em Contagem (MG). Ela vende e entrega em grandes volumes para pet shops, agropecuárias e clínicas veterinárias de todo o estado de Minas Gerais.

A frota tem 4 furgões, e cada um tem o nome da sua cor:

| Furgão | Capacidade | Motorista |
| --- | --- | --- |
| Azul | 1.500 kg | Carlos Souza |
| Amarelo | 1.500 kg | Joana Ribeiro |
| Vermelho | 1.200 kg | Paulo Andrade |
| Verde | 1.500 kg | Renato Ferreira |

## O desafio

Hoje, cada pedido vira uma viagem: o furgão sai da fábrica, entrega e volta vazio. Não existe planejamento de rotas.

O objetivo é tornar a distribuição eficiente **com os 4 furgões atuais**, para que a empresa:

1. Atenda bem os clientes, com entregas no prazo.
2. Gaste menos tempo e combustível.
3. Aproveite as viagens de volta.
4. Cresça aos poucos, com novos veículos próprios e agregados, conforme as vendas aumentam.

## Etapas do projeto

- [x] **Versão 1:** gerador de dados fictícios (veículos, motoristas, produtos, clientes e pedidos)
- [x] Análise dos dados: onde está o desperdício ([notebook](analise_bom_faro.ipynb))
- [x] Banco de dados SQL: dados no SQLite e perguntas da análise respondidas com SQL ([notebook](dia2_sql_bom_faro.ipynb))
- [x] Mapa de clientes por região ([notebook](dia3_mapa_bom_faro.ipynb) · [mapa](mapa_clientes_bom_faro.html))
- [x] **Versão 2:** painel com mapa e filtros, publicado no Streamlit Cloud ([abrir o painel](https://frotainteligente-bomfaro.streamlit.app))
- [x] Rastreamento simulado dos furgões no painel (página **Rastreamento**)
- [x] Rotas por região com dia fixo, carga do furgão e ordem otimizada (página **Rotas**)
- [ ] **Versão 3:** escala dos 4 furgões e frete de retorno
- [ ] **Versão 4:** previsão de entregas e assistente com IA para motoristas

## Como rodar

Precisa só do Python 3 instalado.

```bash
python gerar_dados.py
```

Os arquivos são criados na pasta `dados/`:

| Arquivo | Conteúdo |
| --- | --- |
| `veiculos.csv` | Os 4 furgões, com capacidade e consumo |
| `motoristas.csv` | Um motorista fixo por furgão |
| `produtos.csv` | 5 tipos de ração, com peso e preço do saco |
| `clientes.csv` | 60 clientes em 22 cidades de Minas, com coordenadas |
| `pedidos.csv` | 3 meses de pedidos, com km, diesel, ocupação e status |

Os 5 CSVs também estão na raiz do repositório, prontos para usar no notebook do Dia 2 sem rodar o gerador.

## Resultados da análise

A análise completa está no notebook [`analise_bom_faro.ipynb`](analise_bom_faro.ipynb), feito com pandas e matplotlib.

**Situação atual (3 meses):** 474 viagens, 206 mil km rodados e R$ 155 mil em diesel, o que equivale a 10,9% das vendas. Os furgões saem com só 21% da capacidade ocupada e sempre voltam vazios.

**Onde está o custo:** nas regiões distantes. No Triângulo Mineiro, o diesel consome 30% do valor vendido; na região Central, só 2,6%.

**Simulação de melhoria:**

| Cenário | Viagens | Km rodados | Diesel (R$) | Ocupação média |
| --- | --- | --- | --- | --- |
| Hoje (1 pedido = 1 viagem) | 474 | 206.548 | 155.883 | 21% |
| A: juntar entregas do mesmo dia | 322 | 189.799 | 142.650 | 30% |
| **B: dia fixo de entrega por região** | **166** | **100.633** | **75.634** | **58%** |

**Conclusão:** com um dia fixo de entrega por região, a empresa reduz as viagens em 65% e o gasto com diesel em 51% (cerca de R$ 80 mil em 3 meses). Assim, os 4 furgões atuais conseguem atender muito mais pedidos antes de ser preciso comprar novos veículos.

## Banco de dados SQL

Os 5 CSVs foram para um banco **SQLite** (`bom_faro.db`), e as perguntas da análise foram respondidas com SQL: `SELECT`, `WHERE`, `GROUP BY`, `JOIN`, `ORDER BY` e `LIMIT`. Notebook: [`dia2_sql_bom_faro.ipynb`](dia2_sql_bom_faro.ipynb).

**Validação:** o faturamento por mês calculado em SQL e em pandas bateu em todos os meses.

| Mês | Dias com dados | Pedidos por dia | Ticket médio |
|---|---|---|---|
| set/2026 | 30 | 5,6 | R\$ 3.119 |
| out/2026 | 31 | 5,2 | R\$ 3.145 |
| nov/2026 | 28 | 5,1 | R\$ 2.754 |

**Achado:** por dia, novembro faturou cerca de 13% menos que outubro. O número de pedidos se manteve; o que caiu foi o valor de cada pedido. **A queda veio de pedidos menores, não de menos pedidos.**

## Mapa de clientes

Mapa interativo ([`mapa_clientes_bom_faro.html`](mapa_clientes_bom_faro.html)) com os 60 clientes coloridos pelas 11 regiões de Minas e com tamanho pelo faturamento. Notebook: [`dia3_mapa_bom_faro.ipynb`](dia3_mapa_bom_faro.ipynb).

| Região | Clientes | Faturamento | Distância média |
|---|---|---|---|
| Central | 19 | R\$ 408.743 | 50 km |
| Sul de Minas | 10 | R\$ 245.769 | 332 km |
| Oeste | 8 | R\$ 216.921 | 126 km |
| Campo das Vertentes | 4 | R\$ 109.382 | 130 km |
| Triângulo Mineiro | 4 | R\$ 106.035 | 568 km |

**Achado:** Central, Sul de Minas e Oeste somam cerca de 61% do faturamento. O Sul de Minas é a 2ª região e fica a 332 km da fábrica: candidato a dia fixo de rota ou centro de distribuição.

> Para ver o mapa, baixe o arquivo `.html` e abra no navegador.

## Painel interativo (Streamlit)

O app web é feito com **Streamlit** e tem três páginas: Painel, Rastreamento e Rotas. O [`app.py`](app.py) só monta o menu; cada página tem seu arquivo.

A página **Painel** ([`painel.py`](painel.py)) lê os CSVs, monta um banco SQLite em memória e responde tudo com SQL, como no Dia 2.

**Abra aqui:** [frotainteligente-bomfaro.streamlit.app](https://frotainteligente-bomfaro.streamlit.app), publicado no Streamlit Community Cloud.

- **Filtros** na barra lateral: mês, furgão e região.
- **Indicadores:** pedidos, faturamento, km rodados, diesel, diesel ÷ vendas, ocupação média e entregas no prazo.
- **Mapa** (folium, como no Dia 3): clientes coloridos pela região, com tamanho pelo faturamento, e a fábrica em Contagem.
- **Tabelas:** onde o diesel pesa mais (por região) e o resumo de cada furgão.
- **Gráfico** de faturamento e diesel por mês, e a lista dos pedidos filtrados para baixar em CSV.

Se o app ficar só carregando, o dono do app pode reiniciá-lo em share.streamlit.io, em **⋮ → Reboot app**.

Para rodar no computador:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Rastreamento simulado

A página **Rastreamento** ([`rastreamento.py`](rastreamento.py)) mostra os furgões andando no mapa ao longo de um dia de entregas. Você escolhe o dia e arrasta o horário. O mapa mostra onde cada furgão está, o caminho já feito e os clientes já atendidos. Uma tabela mostra o que cada motorista está fazendo naquele momento.

**Regras da simulação:** os furgões saem às 07:00 e fazem os pedidos do dia um depois do outro, cada um numa viagem de ida e volta. Ida e volta duram o tempo registrado no pedido. Descarregar leva 30 min, e carregar de novo na fábrica, mais 30 min. O trajeto é em linha reta.

**Achado:** com 1 pedido = 1 viagem, as entregas não cabem na jornada. Dos 239 dias de trabalho de um furgão, **73% passam de 10 horas** e 28% passam de 24 horas. Na prática, isso vira atraso, hora extra ou entrega empurrada para o dia seguinte. É o problema que a roteirização vai atacar.

## Rotas por região

A página **Rotas** ([`rotas.py`](rotas.py)) mostra as rotas de cada semana no mapa, com as paradas numeradas na ordem. O cálculo fica em [`roteirizacao.py`](roteirizacao.py), em 4 passos:

1. **Dia fixo por região:** os pedidos de uma região na mesma semana saem juntos.
2. **Carga:** cada rota leva no máximo 1.500 kg.
3. **Vizinho mais próximo:** a rota começa pelo cliente mais longe e vai sempre para o mais perto que ainda cabe no furgão.
4. **2-opt:** inverte pedaços da rota enquanto o caminho diminuir.

As regras de tempo são as mesmas do gerador de dados (60 km/h, mais saída e trânsito em cada trecho), para comparar com hoje de igual para igual.

| 3 meses | Hoje (1 pedido = 1 viagem) | Dia 1: estimativa | **Dia 6: rotas montadas** |
| --- | --- | --- | --- |
| Viagens | 474 | 166 | **167** |
| Km rodados | 206.548 | 100.633 | **90.345** |
| Diesel (R$) | 155.883 | 75.634 | **67.902** |
| Horas de trabalho | 4.716 | — | **2.134** |
| Ocupação média | 21% | 58% | **57%** |
| Uso da frota por semana (de 200 h) | 181% | — | **82%** |

**Achado:** montando as rotas de verdade, o km e o diesel caem 56% (cerca de R$ 88 mil em 3 meses), e o resultado é melhor que a estimativa do Dia 1. Hoje, o trabalho precisaria de 181% da frota. Com as rotas, cabe em 82% dos 4 furgões. Mas 66% das rotas passam de 10 h e precisam de pernoite: acima de uns 250 km da fábrica, nem uma entrega sozinha cabe num dia de ida e volta. Escalar os furgões e os dias para essas rotas é o próximo passo.

## Tecnologias

Python · pandas · matplotlib · SQL e SQLite · folium · Streamlit · Google Colab · Git e GitHub
