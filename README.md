# FrotaInteligente

Sistema de gestão de frotas para uma distribuidora de ração, construído em etapas como projeto de estudo em dados e IA com Python.

> Todos os dados deste projeto são **fictícios**.

🚚 **Painel online:** [frotainteligente-bomfaro.streamlit.app](https://frotainteligente-bomfaro.streamlit.app)

![Painel de entregas da Bom Faro Rações](imagens/painel.png)

## O resultado em 1 minuto

Uma fábrica de ração com 4 furgões entregava cada pedido numa viagem separada: o furgão saía com 21% da carga e voltava vazio. O projeto analisou os dados, montou rotas por região, escalou os furgões na semana e aproveitou a volta para trazer matéria-prima.

| 3 meses | Hoje | Com o plano |
| --- | --- | --- |
| Viagens | 474 | 167 rotas |
| Km rodados | 206.548 | 90.345 (**-56%**) |
| Custo (diesel + pernoites - frete de retorno) | R$ 198.543 | R$ 73.917 (**-63%**) |
| Uso da frota por semana | 181% (não cabe) | 82% |
| Rotas que voltam carregadas | 0% | 55% |

Além disso:
- **Machine learning:** um modelo aponta as entregas com mais risco de atraso (AUC 0,74), e outro prevê a carga da semana com 33% menos erro que a média simples.
- **IA para motoristas:** um chat em que o motorista pergunta "qual minha próxima entrega?" e o Claude responde com a agenda dele.

| | |
| --- | --- |
| ![Rotas por região](imagens/rotas.png) | ![Escala dos furgões](imagens/escala.png) |
| **Rotas:** dia fixo por região, carga do furgão e ordem otimizada | **Escala:** quem faz cada rota, em que dia, e a volta carregada |
| ![Previsão](imagens/previsao.png) | ![Assistente do motorista](imagens/assistente.jpg) |
| **Previsão:** risco de atraso e demanda com scikit-learn | **Assistente:** resposta real do Claude para o motorista |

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
- [x] **Versão 3:** escala dos 4 furgões e frete de retorno (página **Escala**)
- [x] Previsão de atrasos e de demanda com machine learning (página **Previsão**)
- [x] **Versão 4:** assistente com IA para motoristas (página **Assistente**)

## Como rodar

O jeito mais fácil é abrir o [painel online](https://frotainteligente-bomfaro.streamlit.app). Para rodar no computador, com o Python 3 instalado:

```bash
pip install -r requirements.txt
streamlit run app.py
```

O assistente funciona sem chave, em modo demonstração. Para ligar a IA, coloque `ANTHROPIC_API_KEY = "sua-chave"` em `.streamlit/secrets.toml` (no computador) ou nos *Secrets* do Streamlit Cloud. Nunca coloque a chave no código.

Para gerar os dados de novo:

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

O app web é feito com **Streamlit** e tem seis páginas: Painel, Rastreamento, Rotas, Escala, Previsão e Assistente. O [`app.py`](app.py) só monta o menu; cada página tem seu arquivo.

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

## Escala dos furgões e frete de retorno

A página **Escala** ([`escala.py`](escala.py)) mostra, semana a semana, qual furgão faz cada rota e em que dias, num calendário colorido por região. O cálculo fica em [`planejamento.py`](planejamento.py).

- **Frete de retorno:** depois da última entrega, a rota procura um dos 6 fornecedores fictícios ([`fornecedores.csv`](fornecedores.csv)), que vendem milho, sorgo, farelo de trigo, farinha de carne e sacos. Se o desvio for de até 80 km, o furgão volta cheio de matéria-prima em vez de voltar vazio.
- **Escala:** uma regra gulosa encaixa primeiro as rotas mais longas. Rotas de vários dias ocupam dias seguidos do mesmo furgão, com pernoite. Duas rotas curtas podem dividir um dia, e o Vermelho só leva rotas de até 1.200 kg.
- **Entregas quinzenais:** as regiões a 380 km ou mais (Triângulo, Norte de Minas, Mucuri e Alto Paranaíba) recebem a cada 2 semanas, alternando as semanas entre elas. Na página dá para testar outros limites.

| 3 meses | Hoje (1 pedido = 1 viagem) | **Plano (rotas + escala + retorno)** |
| --- | --- | --- |
| Diesel | R$ 155.883 | **R$ 60.523** |
| Pernoites do motorista | R$ 42.660 | **R$ 21.240** |
| Frete de retorno | R$ 0 | **-R$ 7.846** |
| **Total** | **R$ 198.543** | **R$ 73.917** |

Hipóteses fictícias: pernoite a R$ 180 por noite e frete de mercado a R$ 0,25 por tonelada por km.

**Achado:** o plano custa 63% menos que hoje, uma economia de cerca de R$ 125 mil em 3 meses. 55% das rotas voltam carregadas; hoje, nenhuma volta. Com os 4 furgões, 10 das 13 semanas fecham de segunda a sexta. As outras precisam do sábado, e 2 rotas em 3 meses ficam para um agregado. É o primeiro sinal de quando vai valer a pena crescer a frota.

> O plano usava o OR-Tools para a escala. Ele foi trocado por uma regra gulosa: são só umas 12 rotas por semana, a regra é fácil de explicar, e o OR-Tools pesaria 27 MB no app online.

## Previsão de atrasos e de demanda

A página **Previsão** ([`previsao.py`](previsao.py)) usa machine learning com **scikit-learn**. Os modelos ficam em [`modelos.py`](modelos.py).

**1. O teste honesto.** Nos 3 meses dos Dias 1 a 7, o status de cada entrega foi sorteado pelo gerador de dados. Um modelo treinado neles acerta quase como um sorteio (AUC 0,53, contra 0,50 de um chute), porque não há padrão para aprender. Por isso, o [`gerar_historico.py`](gerar_historico.py) cria um **histórico fictício de 2 anos** (3.631 entregas, em `historico_entregas.csv`), com padrões realistas plantados de propósito: chuva, distância, sábado, o furgão mais velho, crescimento das vendas e pico no fim do ano. Os dados dos Dias 1 a 7 não mudam.

**2. Risco de atraso.** Uma floresta aleatória (RandomForest) treina com 18 meses e é testada nos 6 meses seguintes, que ela nunca viu.

- Acerto no teste: **AUC 0,74**.
- As 20% entregas que o modelo aponta como mais arriscadas atrasam **34%** das vezes, contra 14% na média (2,4×).
- Ele descobriu sozinho os fatores plantados: distância, peso da carga, pedidos do furgão no dia, chuva e o furgão Verde.
- A página tem uma calculadora de risco. Uma entrega na região Central, de 300 kg, sem chuva, dá 4%. Uma no Triângulo, no furgão Verde, com chuva, 700 kg e 3 pedidos no dia, dá 49%.

**3. Demanda.** Uma regressão com tendência e época do ano prevê os kg da empresa por semana.

- Nos 6 meses de teste, o modelo erra em média 1.429 kg por semana (13% da carga). O palpite simples (média das últimas 4 semanas) erra 2.124 kg: o modelo erra **33% menos**.
- A previsão é de pico na semana de 04/01/2027, com cerca de **15% mais carga** que a média dos últimos 3 meses. Na Escala, algumas semanas já usam o sábado, então vale combinar um agregado para a virada do ano.
- Por região, semana a semana, os números são pequenos e variam demais para prever bem. Por isso, a previsão é da empresa toda.

## Assistente com IA para motoristas

A página **Assistente** ([`assistente.py`](assistente.py)) é um chat. O motorista pergunta, por exemplo, "qual minha próxima entrega?", "vou dormir fora?" ou "tenho coleta na volta?", e recebe a resposta com os dados dele.

- **De onde vêm as respostas:** o [`assistente_dados.py`](assistente_dados.py) monta a agenda da semana do furgão a partir das rotas (Dia 6) e da escala (Dia 7), com o dia e a hora estimados de cada entrega e a coleta na volta. Essa agenda, em texto, vai junto com a pergunta para o **Claude** (API da Anthropic), que escreve a resposta.
- **Só com os dados do motorista:** a IA é instruída a usar apenas a agenda. Se a pergunta for sobre algo que não está lá (trânsito, endereço, telefone), ela diz que não sabe e indica a logística. A página mostra a agenda que a IA lê.
- **"Agora":** na barra lateral escolhe-se o motorista, a semana, o dia e a hora, para simular o momento da pergunta.
- **Chave da API:** fica nos *Secrets* do Streamlit (`ANTHROPIC_API_KEY`), nunca no código. Sem chave, a página funciona em **modo demonstração**, com respostas prontas para as perguntas mais comuns. Se a chave não for encontrada, a página mostra o motivo (só os nomes dos Secrets, nunca os valores).

**Achado:** no primeiro teste, a IA desconfiou de duas rotas marcadas no mesmo dia. O plano estava certo: o furgão voltava de uma às 08h e saía para a outra. Mas a agenda não dizia a hora de saída e de volta. Depois que esses horários entraram na agenda, a resposta ficou certa. A IA só responde bem com os dados que recebe.

## O que aprendi

- **Teste honesto antes do modelo.** No histórico original, os atrasos eram sorteados, e o primeiro modelo acertou quase como um cara ou coroa (AUC 0,53). Isso mostrou que faltava padrão nos dados, e não um modelo melhor.
- **A solução simples primeiro.** Para a escala, a ferramenta pesada de otimização (OR-Tools) deu lugar a uma regra gulosa: ela é fácil de explicar, dá conta de umas 12 rotas por semana e deixa o app leve.
- **Conferir com o dado de verdade.** A estimativa do Dia 1 previu cerca de 51% de economia de diesel. Montando as rotas de verdade, foram 56%.
- **Segredo fica fora do código.** A chave da API fica nos *Secrets* do Streamlit, e o app explica o que falta quando não encontra a chave.

## Próximos passos

- Ligar o app a pedidos reais, no lugar dos dados fictícios.
- Usar distâncias de estrada de verdade (API de mapas), no lugar da linha reta × 1,3.
- Testar a compra de um 5º furgão ou o uso de agregados nas semanas de pico previstas.

## Tecnologias

Python · pandas · matplotlib · SQL e SQLite · folium · Streamlit · scikit-learn · Altair · Claude API (Anthropic) · Google Colab · Git e GitHub

---

Projeto de estudo de Denilson Damasceno. Todos os dados são fictícios.
