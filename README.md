# FrotaInteligente

Sistema de gestão de frotas para uma distribuidora de ração, construído em etapas como projeto de estudo em dados e IA com Python.

> Todos os dados deste projeto são **fictícios**.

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
- [ ] Análise dos dados: onde está o desperdício
- [ ] **Versão 2:** painel com mapa e rastreamento simulado
- [ ] **Versão 3:** otimização de rotas e frete de retorno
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

## Primeiro resultado

A simulação da situação atual mostra o problema: os furgões saem, em média, com só **cerca de 21% da capacidade ocupada** e sempre voltam vazios.
