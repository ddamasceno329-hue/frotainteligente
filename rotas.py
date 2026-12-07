"""
FrotaInteligente · Dia 6: página "Rotas" do app.

Mostra as rotas montadas pelo roteirizacao.py (dia fixo por região, carga do furgão,
vizinho mais próximo + 2-opt) e compara com o jeito de hoje (1 pedido = 1 viagem).
"""

from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from roteirizacao import FABRICA, JORNADA_H, custo_diesel, roteirizar, situacao_hoje

PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP

# Mesmas cores de região da página Painel
PALETA = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
          "#e377c2", "#17becf", "#bcbd22", "#7f7f7f", "#393b79", "#e6550d"]

# Estimativa do cenário B feita no notebook do Dia 1 (analise_bom_faro.ipynb)
DIA1 = {"viagens": 166, "km": 100_633, "diesel": 75_634, "ocupacao": 58}

HORAS_FROTA_SEMANA = 4 * 5 * JORNADA_H  # 4 furgões × 5 dias × 10 h


@st.cache_data
def carregar():
    pedidos = pd.read_csv(PASTA_DADOS / "pedidos.csv")
    clientes = pd.read_csv(PASTA_DADOS / "clientes.csv")
    veiculos = pd.read_csv(PASTA_DADOS / "veiculos.csv")
    rotas, paradas = roteirizar(pedidos, clientes)
    return pedidos, clientes, veiculos, rotas, paradas


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


def reais(valor):
    return "R$ " + numero(valor)


def porcento(valor):
    return f"{valor:.0f}%"


pedidos, clientes, veiculos, rotas, paradas = carregar()
hoje = situacao_hoje(pedidos)
semanas = pedidos.assign(semana=pd.to_datetime(pedidos["data"]).dt.isocalendar().week.astype(int))
n_semanas = semanas["semana"].nunique()
cor_da_regiao = {r: PALETA[i % len(PALETA)] for i, r in enumerate(sorted(clientes["regiao"].unique()))}

st.title("Rotas por região · dia fixo de entrega")
st.caption("Os pedidos de uma região na mesma semana saem juntos, em rotas que cabem no furgão "
           "(1.500 kg) e com a ordem das paradas otimizada.")

# ---------------------------------------------------------------------------
# 1. Comparação geral (3 meses)
# ---------------------------------------------------------------------------
diesel_rotas = custo_diesel(rotas["km"].sum(), veiculos, pedidos)
economia = hoje["diesel"].sum() - diesel_rotas

c1, c2, c3, c4 = st.columns(4)
c1.metric("Viagens", numero(len(rotas)), f"{len(rotas) - len(hoje)} vs hoje", delta_color="inverse")
c2.metric("Km rodados", numero(rotas["km"].sum()),
          f"{(rotas['km'].sum() / hoje['km'].sum() - 1) * 100:.0f}%", delta_color="inverse")
c3.metric("Diesel economizado", reais(economia),
          f"{economia / hoje['diesel'].sum() * 100:.0f}% a menos")
c4.metric("Uso da frota por semana",
          porcento(rotas["horas"].sum() / n_semanas / HORAS_FROTA_SEMANA * 100),
          f"hoje: {hoje['horas'].sum() / n_semanas / HORAS_FROTA_SEMANA * 100:.0f}%",
          delta_color="off")

comparacao = pd.DataFrame({
    "Hoje (1 pedido = 1 viagem)": [
        numero(len(hoje)), numero(hoje["km"].sum()), reais(hoje["diesel"].sum()),
        numero(hoje["horas"].sum()), porcento(hoje["ocupacao_pct"].mean()),
        porcento(hoje["horas"].sum() / n_semanas / HORAS_FROTA_SEMANA * 100)],
    "Dia 1: estimativa": [
        numero(DIA1["viagens"]), numero(DIA1["km"]), reais(DIA1["diesel"]),
        "—", porcento(DIA1["ocupacao"]), "—"],
    "Dia 6: rotas montadas": [
        numero(len(rotas)), numero(rotas["km"].sum()), reais(diesel_rotas),
        numero(rotas["horas"].sum()), porcento(rotas["ocupacao_pct"].mean()),
        porcento(rotas["horas"].sum() / n_semanas / HORAS_FROTA_SEMANA * 100)],
}, index=["Viagens", "Km rodados", "Diesel", "Horas de trabalho", "Ocupação média",
          "Uso da frota por semana (de 200 h)"])
st.subheader("Hoje × rotas, em 3 meses")
st.dataframe(comparacao, width="stretch")
st.caption("Uso da frota: horas de trabalho por semana divididas pelas 200 h que os 4 furgões "
           "têm (5 dias × 10 h). Acima de 100%, o trabalho não cabe na frota.")

# ---------------------------------------------------------------------------
# 2. As rotas de uma semana
# ---------------------------------------------------------------------------
datas_da_semana = semanas.groupby("semana")["data"].agg(["min", "max"])
semana = st.sidebar.selectbox(
    "Semana", datas_da_semana.index.tolist(),
    format_func=lambda s: (f"Semana {s} · {pd.Timestamp(datas_da_semana.loc[s, 'min']):%d/%m} "
                           f"a {pd.Timestamp(datas_da_semana.loc[s, 'max']):%d/%m}"))
regioes = sorted(rotas["regiao"].unique())
escolhidas = st.sidebar.multiselect("Região", regioes, default=regioes)
st.sidebar.divider()
st.sidebar.caption("Dados fictícios · projeto de estudo FrotaInteligente")

da_semana = rotas[(rotas["semana"] == semana) & (rotas["regiao"].isin(escolhidas))]
st.subheader(f"Rotas da semana {semana}")
if da_semana.empty:
    st.info("Nenhuma rota com esses filtros.")
    st.stop()

esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
mapa = folium.Map(location=[-19.8, -45.0], zoom_start=7, scrollWheelZoom=False,
                  tiles=esri + "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", attr="Esri")
folium.TileLayer(tiles=esri + "World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
                 attr="Esri", overlay=True).add_to(mapa)
folium.Marker(FABRICA, tooltip="Fábrica Bom Faro (Contagem)",
              icon=folium.Icon(color="red", icon="industry", prefix="fa")).add_to(mapa)

pontos = [list(FABRICA)]
for r in da_semana.itertuples():
    cor = cor_da_regiao[r.regiao]
    da_rota = paradas[paradas["rota"] == r.rota].sort_values("ordem")
    caminho = [FABRICA] + list(zip(da_rota["lat"], da_rota["lon"])) + [FABRICA]
    folium.PolyLine(caminho, color=cor, weight=4, opacity=0.8,
                    tooltip=f"Rota {r.rota} · {r.regiao} · {numero(r.km)} km · {r.horas:.1f} h").add_to(mapa)
    for p in da_rota.itertuples():
        folium.Marker(
            (p.lat, p.lon),
            tooltip=(f"<b>{p.ordem}ª parada da rota {r.rota}</b><br>{p.nome}<br>"
                     f"{p.cidade} · {numero(p.peso_kg)} kg"),
            icon=folium.DivIcon(
                icon_size=(22, 22), icon_anchor=(11, 11),
                html=(f"<div style='background:{cor};color:white;border:2px solid white;"
                      f"border-radius:50%;width:22px;height:22px;text-align:center;"
                      f"font:bold 12px/18px sans-serif'>{p.ordem}</div>")),
        ).add_to(mapa)
        pontos.append([p.lat, p.lon])

mapa.fit_bounds([[min(p[0] for p in pontos), min(p[1] for p in pontos)],
                 [max(p[0] for p in pontos), max(p[1] for p in pontos)]])
st_folium(mapa, height=520, use_container_width=True, returned_objects=[])
st.caption("Cada cor é uma região · o número é a ordem da parada na rota · "
           "toda rota sai e volta para a fábrica em Contagem")

tabela = da_semana.assign(
    **{"Ocupação": da_semana["ocupacao_pct"].round(0).astype(int).astype(str) + "%",
       "Km": da_semana["km"].round(0).astype(int),
       "Horas": da_semana["horas"].round(1),
       "Dias": da_semana["dias"].map(lambda d: "1 dia" if d == 1 else f"{d} dias (pernoite)")},
).rename(columns={"rota": "Rota", "regiao": "Região", "cidades": "Cidades (na ordem)",
                  "paradas": "Paradas", "carga_kg": "Carga (kg)"})
st.dataframe(tabela[["Rota", "Região", "Cidades (na ordem)", "Paradas", "Carga (kg)",
                     "Ocupação", "Km", "Horas", "Dias"]], hide_index=True, width="stretch")

longas = (rotas["dias"] > 1).mean() * 100
st.info(f"**Atenção:** {longas:.0f}% das rotas passam de {JORNADA_H} h e precisam de pernoite. "
        "Acima de uns 250 km da fábrica (Sul de Minas, Zona da Mata, Rio Doce, Alto Paranaíba, "
        "Norte, Mucuri e Triângulo), nem uma entrega sozinha cabe num dia de ida e volta. "
        "Escalar os 4 furgões e os dias da semana para essas rotas é o Dia 7.")

with st.expander("Como as rotas são montadas"):
    st.markdown(
        "1. **Dia fixo por região:** os pedidos de uma região na mesma semana saem juntos. "
        "Pedidos do mesmo cliente na semana viram uma parada só.\n"
        "2. **Carga:** cada rota leva no máximo 1.500 kg.\n"
        "3. **Vizinho mais próximo:** a rota começa pelo cliente mais longe da fábrica e vai "
        "sempre para o cliente mais perto que ainda cabe no furgão.\n"
        "4. **2-opt:** testa inverter pedaços da rota e fica com a ordem quando o caminho "
        "diminui, até não melhorar mais.\n\n"
        "Tempo: 60 km/h, mais 50 min de saída e trânsito em cada trecho entre cidades "
        "(15 min dentro da mesma cidade), 30 min para descarregar em cada cliente e "
        "30 min para carregar na fábrica. As regras são as mesmas do gerador de dados, "
        "para comparar com hoje de igual para igual.")
