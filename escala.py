"""
FrotaInteligente · Dia 7: página "Escala" do app.

Mostra a escala semanal dos 4 furgões (quem faz cada rota e em que dias) e o frete de
retorno (voltar com matéria-prima em vez de voltar vazio). O cálculo fica em planejamento.py.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from planejamento import (CUSTO_PERNOITE, DESVIO_MAX_KM, DIAS, DIAS_UTEIS, TARIFA_FRETE,
                          calendario, escalar_tudo, planejar_retornos)
from roteirizacao import custo_diesel, roteirizar, situacao_hoje

PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP

PALETA = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
          "#e377c2", "#17becf", "#bcbd22", "#7f7f7f", "#393b79", "#e6550d"]


@st.cache_data
def carregar_dados():
    return {t: pd.read_csv(PASTA_DADOS / f"{t}.csv")
            for t in ["pedidos", "clientes", "veiculos", "fornecedores"]}


@st.cache_data
def planejar(regioes_quinzenais):
    d = carregar_dados()
    rotas, paradas = roteirizar(d["pedidos"], d["clientes"], regioes_quinzenais)
    rotas = planejar_retornos(rotas, paradas, d["fornecedores"])
    return escalar_tudo(rotas, d["veiculos"])


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


def reais(valor):
    sinal = "-" if valor < 0 else ""
    return f"{sinal}R$ {numero(abs(valor))}"


d = carregar_dados()
pedidos, clientes, veiculos = d["pedidos"], d["clientes"], d["veiculos"]
regioes = sorted(clientes["regiao"].unique())
cor_da_regiao = {r: PALETA[i % len(PALETA)] for i, r in enumerate(regioes)}
distancia = clientes.groupby("regiao")["distancia_base_km"].min().sort_values(ascending=False)

# ---------------------------------------------------------------------------
# Barra lateral
# ---------------------------------------------------------------------------
opcoes = {"Nenhuma (todas semanais)": 0, "A 450 km ou mais": 450, "A 380 km ou mais": 380,
          "A 290 km ou mais": 290, "A 250 km ou mais": 250}
escolha = st.sidebar.selectbox("Regiões com entrega quinzenal", list(opcoes), index=2,
                               help="Regiões longe recebem a cada 2 semanas: as rotas saem "
                                    "mais cheias e sobram dias na escala.")
limite = opcoes[escolha]
quinzenais = tuple(distancia[distancia >= limite].index) if limite else ()
if quinzenais:
    st.sidebar.caption("Quinzenais: " + ", ".join(quinzenais))

escala = planejar(quinzenais)
semanas = sorted(escala["semana"].unique())
semana = st.sidebar.selectbox("Semana", semanas, format_func=lambda s: f"Semana {s}")
st.sidebar.divider()
st.sidebar.caption("Dados fictícios · projeto de estudo FrotaInteligente")

# ---------------------------------------------------------------------------
# 1. Resumo dos 3 meses
# ---------------------------------------------------------------------------
st.title("Escala dos furgões e frete de retorno")
st.caption("Quem faz cada rota, em que dias, e onde dá para voltar com matéria-prima "
           "em vez de voltar vazio.")

fim_por_semana = escala.groupby("semana")["fim"].max()
sem_sabado = (fim_por_semana < DIAS_UTEIS).sum()
nao_couberam = escala["veiculo_id"].isna().sum()
com_retorno = escala["com_retorno"].sum()

hoje = situacao_hoje(pedidos)
custos = pd.DataFrame({
    "Hoje (1 pedido = 1 viagem)": [hoje["diesel"].sum(), (hoje["dias"] - 1).sum() * CUSTO_PERNOITE, 0],
    "Plano (rotas + escala + retorno)": [custo_diesel(escala["km"].sum(), veiculos, pedidos),
                                         escala["pernoites"].sum() * CUSTO_PERNOITE,
                                         -escala["frete_retorno_rs"].sum()],
}, index=["Diesel", "Pernoites do motorista", "Frete de retorno (frete que a fábrica deixa de pagar)"])
custos.loc["Total"] = custos.sum()
economia = custos.loc["Total"].iloc[0] - custos.loc["Total"].iloc[1]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Semanas só de seg a sex", f"{sem_sabado} de {len(semanas)}",
          help="As outras precisam do sábado.")
c2.metric("Rotas que não cabem", nao_couberam,
          help="Nem com sábado: ficam para um agregado (frete contratado).")
c3.metric("Voltam carregadas", f"{com_retorno / len(escala) * 100:.0f}%",
          f"{com_retorno} de {len(escala)} rotas · hoje: 0%", delta_color="off")
c4.metric("Economia em 3 meses", reais(economia),
          f"{economia / custos.loc['Total'].iloc[0] * 100:.0f}% do custo de hoje")

st.subheader("Custo em 3 meses")
st.dataframe(custos.map(reais), width="stretch")
st.caption(f"Hipóteses fictícias: pernoite a R$ {CUSTO_PERNOITE} por noite e frete de mercado "
           f"a R$ {TARIFA_FRETE:.2f}".replace(".", ",") + " por tonelada por km. A volta passa "
           f"no fornecedor se o desvio for de até {DESVIO_MAX_KM} km.")

# ---------------------------------------------------------------------------
# 2. A semana escolhida
# ---------------------------------------------------------------------------
da_semana = escala[escala["semana"] == semana]
st.subheader(f"Semana {semana}")


def colorir(celula):
    """Pinta a célula com a cor da região (a mesma da página Painel)."""
    for regiao, cor in cor_da_regiao.items():
        if celula.startswith(regiao):
            return f"background-color: {cor}; color: white"
    return ""


grade = calendario(da_semana)
st.dataframe(grade.style.map(colorir), width="stretch")
st.caption("Cada linha é um furgão. (1/3) = 1º de 3 dias da mesma rota, com pernoite. "
           "Uma célula com \"+\" tem duas rotas no mesmo dia.")

faltou = da_semana[da_semana["veiculo_id"].isna()]
if not faltou.empty:
    st.warning(f"{len(faltou)} rota(s) desta semana não cabem nos 4 furgões, nem no sábado: "
               + ", ".join(f"{r.regiao} ({r.horas:.0f} h)" for r in faltou.itertuples())
               + ". Opção: contratar um agregado para essa viagem.")

retornos = da_semana[da_semana["com_retorno"]]
st.markdown(f"**Voltas com matéria-prima nesta semana:** {len(retornos)} de {len(da_semana)} rotas")
if not retornos.empty:
    tabela = retornos.assign(
        **{"Dias": retornos.apply(lambda r: f"{DIAS[int(r.inicio)]}–{DIAS[int(r.fim)]}"
                                  if r.inicio == r.inicio else "—", axis=1),
           "Desvio (km)": retornos["desvio_km"].round(0).astype(int),
           "Carga na volta (kg)": retornos["carga_retorno_kg"].astype(int),
           "Frete (R$)": retornos["frete_retorno_rs"].round(0).astype(int)},
    ).rename(columns={"furgao": "Furgão", "regiao": "Região", "fornecedor": "Fornecedor",
                      "cidade_fornecedor": "Cidade", "insumo": "Traz"})
    st.dataframe(tabela[["Furgão", "Dias", "Região", "Fornecedor", "Cidade", "Traz",
                         "Carga na volta (kg)", "Desvio (km)", "Frete (R$)"]],
                 hide_index=True, width="stretch")

with st.expander("Como a escala e o frete de retorno são montados"):
    st.markdown(
        "**Frete de retorno:** depois da última entrega, a rota procura o fornecedor que "
        f"menos aumenta a volta. Se o desvio for de até {DESVIO_MAX_KM} km, o furgão passa lá "
        "(mais 30 min para carregar) e volta cheio, com a carga que ele aguenta. "
        "Os 6 fornecedores são fictícios (milho, sorgo, farelo de trigo, farinha de carne "
        "e sacos), no arquivo `fornecedores.csv`.\n\n"
        "**Escala da semana** (uma regra gulosa, fácil de explicar):\n"
        "1. Primeiro as rotas mais longas, que são as mais difíceis de encaixar.\n"
        "2. Uma rota de vários dias ocupa dias seguidos do mesmo furgão, com pernoite. "
        "No último dia, o furgão chega cedo e ainda pode fazer uma rota curta.\n"
        "3. Duas rotas curtas podem dividir o mesmo dia, se somarem até 10 h.\n"
        "4. O Vermelho leva só 1.200 kg; os outros, 1.500 kg.\n"
        "5. Fica a opção que termina mais cedo; no empate, o furgão menos usado na semana.\n\n"
        "**Entregas quinzenais:** as regiões longe recebem a cada 2 semanas. As rotas saem "
        "mais cheias e a escala fica mais leve, mas o cliente pode esperar até 2 semanas. "
        "As regiões se alternam entre as semanas, para não pesar tudo na mesma.")
