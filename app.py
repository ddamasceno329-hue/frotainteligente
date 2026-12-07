"""
FrotaInteligente · Dia 4: painel da Bom Faro Rações em Streamlit.

Para rodar no computador:
    streamlit run app.py

O painel lê os 5 CSVs (da pasta dados/ ou da mesma pasta do app), monta um banco SQLite em memória
e responde tudo com SQL, como no Dia 2. O mapa é o mesmo do Dia 3 (folium),
agora com filtros de mês, furgão e região.
"""

import math
import sqlite3
from pathlib import Path

import altair as alt
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

# Os CSVs ficam em dados/ no computador e na raiz do repositório no GitHub
PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP
TABELAS = ["veiculos", "motoristas", "produtos", "clientes", "pedidos"]
FABRICA = (-19.9317, -44.0536)  # Contagem (MG)

MESES = {"01": "Jan", "02": "Fev", "03": "Mar", "04": "Abr", "05": "Mai", "06": "Jun",
         "07": "Jul", "08": "Ago", "09": "Set", "10": "Out", "11": "Nov", "12": "Dez"}

PALETA = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b",
          "#e377c2", "#17becf", "#bcbd22", "#7f7f7f", "#393b79", "#e6550d"]

st.set_page_config(page_title="Painel Bom Faro", page_icon="🚚", layout="wide")


# ---------------------------------------------------------------------------
# 1. Banco de dados
# ---------------------------------------------------------------------------
@st.cache_resource
def abrir_banco():
    """Cria o banco SQLite em memória a partir dos CSVs (só na 1ª vez)."""
    conexao = sqlite3.connect(":memory:", check_same_thread=False)
    for tabela in TABELAS:
        pd.read_csv(PASTA_DADOS / f"{tabela}.csv").to_sql(tabela, conexao, index=False)
    return conexao


def sql(consulta, parametros=()):
    return pd.read_sql(consulta, abrir_banco(), params=parametros)


def nome_do_mes(ano_mes):
    """'2026-09' -> 'Set/2026'"""
    ano, mes = ano_mes.split("-")
    return f"{MESES[mes]}/{ano}"


def reais(valor):
    """1234.5 -> 'R$ 1.235'"""
    return "R$ " + f"{valor:,.0f}".replace(",", ".")


def reais_curto(valor):
    """1434567 -> 'R$ 1,43 mi' · 155883 -> 'R$ 156 mil' (cabe no indicador)"""
    if valor >= 1_000_000:
        return f"R$ {valor / 1_000_000:.2f} mi".replace(".", ",")
    if valor >= 1_000:
        return f"R$ {valor / 1_000:.0f} mil"
    return f"R$ {valor:.0f}"


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


# ---------------------------------------------------------------------------
# 2. Filtros (barra lateral)
# ---------------------------------------------------------------------------
st.sidebar.title("🚚 Bom Faro Rações")
st.sidebar.caption("Filtre os pedidos de set a nov/2026")

meses = sql("SELECT DISTINCT strftime('%Y-%m', data) AS mes FROM pedidos ORDER BY mes")["mes"].tolist()
furgoes = sql("SELECT veiculo_id, nome FROM veiculos ORDER BY veiculo_id")
regioes = sql("SELECT DISTINCT regiao FROM clientes ORDER BY regiao")["regiao"].tolist()
cor_da_regiao = {r: PALETA[i % len(PALETA)] for i, r in enumerate(regioes)}

meses_escolhidos = st.sidebar.multiselect("Mês", meses, default=meses, format_func=nome_do_mes)
furgoes_escolhidos = st.sidebar.multiselect(
    "Furgão", furgoes["veiculo_id"].tolist(), default=furgoes["veiculo_id"].tolist(),
    format_func=dict(zip(furgoes["veiculo_id"], furgoes["nome"])).get)
regioes_escolhidas = st.sidebar.multiselect("Região", regioes, default=regioes)

st.sidebar.divider()
st.sidebar.caption("Dados fictícios · projeto de estudo FrotaInteligente")

if not (meses_escolhidos and furgoes_escolhidos and regioes_escolhidas):
    st.warning("Escolha pelo menos um mês, um furgão e uma região na barra lateral.")
    st.stop()


def lista(valores):
    """Gera '?, ?, ?' para usar dentro de IN (...) com parâmetros."""
    return ", ".join("?" * len(valores))


# Este WHERE é usado em todas as consultas abaixo
FILTRO = f"""
    strftime('%Y-%m', p.data) IN ({lista(meses_escolhidos)})
    AND p.veiculo_id IN ({lista(furgoes_escolhidos)})
    AND p.regiao IN ({lista(regioes_escolhidas)})
"""
PARAMS = meses_escolhidos + furgoes_escolhidos + regioes_escolhidas


# ---------------------------------------------------------------------------
# 3. Indicadores
# ---------------------------------------------------------------------------
st.title("Painel de entregas · Bom Faro Rações")

resumo = sql(f"""
    SELECT COUNT(*)                                    AS pedidos,
           COALESCE(SUM(p.valor_venda), 0)             AS faturamento,
           COALESCE(SUM(p.km_ida_volta), 0)            AS km,
           COALESCE(SUM(p.custo_combustivel), 0)       AS diesel,
           AVG(p.ocupacao_furgao_pct)                  AS ocupacao,
           AVG(p.status = 'entregue no prazo') * 100   AS no_prazo
    FROM pedidos p
    WHERE {FILTRO}
""", PARAMS).iloc[0]

if resumo["pedidos"] == 0:
    st.info("Nenhum pedido com esses filtros.")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c5, c6, c7, _ = st.columns(4)
c1.metric("Pedidos (= viagens)", numero(resumo["pedidos"]))
c2.metric("Faturamento", reais_curto(resumo["faturamento"]), help=reais(resumo["faturamento"]))
c3.metric("Km rodados", numero(resumo["km"]))
c4.metric("Diesel", reais_curto(resumo["diesel"]), help=reais(resumo["diesel"]))
c5.metric("Diesel ÷ vendas", f"{resumo['diesel'] / resumo['faturamento'] * 100:.1f}%".replace(".", ","))
c6.metric("Ocupação média", f"{resumo['ocupacao']:.0f}%")
c7.metric("Entregas no prazo", f"{resumo['no_prazo']:.0f}%")


# ---------------------------------------------------------------------------
# 4. Mapa
# ---------------------------------------------------------------------------
compras = sql(f"""
    SELECT c.nome, c.cidade, c.regiao, c.lat, c.lon, c.distancia_base_km,
           COUNT(*)                  AS pedidos,
           SUM(p.valor_venda)        AS faturamento,
           SUM(p.custo_combustivel)  AS diesel
    FROM pedidos p
    JOIN clientes c ON c.cliente_id = p.cliente_id
    WHERE {FILTRO}
    GROUP BY c.cliente_id
    ORDER BY faturamento DESC
""", PARAMS)

esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
mapa = folium.Map(location=[-19.8, -45.0], zoom_start=7,
                  scrollWheelZoom=False,  # a rodinha do mouse rola a página, não o mapa
                  tiles=esri + "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", attr="Esri")
folium.TileLayer(tiles=esri + "World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
                 attr="Esri", overlay=True).add_to(mapa)

folium.Marker(FABRICA, tooltip="Fábrica Bom Faro (Contagem)",
              icon=folium.Icon(color="red", icon="industry", prefix="fa")).add_to(mapa)

maior = compras["faturamento"].max()
for _, c in compras.iterrows():
    cor = cor_da_regiao[c["regiao"]]
    folium.CircleMarker(
        [c["lat"], c["lon"]],
        radius=5 + 20 * math.sqrt(c["faturamento"] / maior),  # área proporcional ao faturamento
        color=cor, fill=True, fill_color=cor, fill_opacity=0.6, weight=1,
        tooltip=(f"<b>{c['nome']}</b><br>{c['cidade']} · {c['regiao']}<br>"
                 f"{c['pedidos']} pedidos · {reais(c['faturamento'])}<br>"
                 f"Diesel: {reais(c['diesel'])} · {c['distancia_base_km']:.0f} km da fábrica"),
    ).add_to(mapa)

pontos = compras[["lat", "lon"]].values.tolist() + [list(FABRICA)]
mapa.fit_bounds([[min(p[0] for p in pontos), min(p[1] for p in pontos)],
                 [max(p[0] for p in pontos), max(p[1] for p in pontos)]])

col_mapa, col_legenda = st.columns([3, 1])
with col_mapa:
    st.subheader("Clientes no mapa")
    st.caption("Cor = região · tamanho = faturamento no período")
    st_folium(mapa, height=520, use_container_width=True, returned_objects=[])  # parâmetro do streamlit-folium
with col_legenda:
    st.subheader("Regiões")
    for regiao in regioes_escolhidas:
        st.markdown(f"<span style='color:{cor_da_regiao[regiao]}'>●</span> {regiao}",
                    unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 5. Tabelas e gráfico
# ---------------------------------------------------------------------------
por_regiao = sql(f"""
    SELECT p.regiao                                              AS "Região",
           COUNT(*)                                              AS "Pedidos",
           ROUND(SUM(p.valor_venda), 0)                          AS "Faturamento (R$)",
           ROUND(SUM(p.custo_combustivel), 0)                    AS "Diesel (R$)",
           ROUND(SUM(p.custo_combustivel) / SUM(p.valor_venda) * 100, 1) AS "Diesel / venda (%)"
    FROM pedidos p
    WHERE {FILTRO}
    GROUP BY p.regiao
    ORDER BY "Diesel / venda (%)" DESC
""", PARAMS)

por_furgao = sql(f"""
    SELECT v.nome                              AS "Furgão",
           m.nome                              AS "Motorista",
           COUNT(*)                            AS "Viagens",
           ROUND(SUM(p.km_ida_volta), 0)       AS "Km",
           ROUND(SUM(p.custo_combustivel), 0)  AS "Diesel (R$)",
           ROUND(AVG(p.ocupacao_furgao_pct), 0) AS "Ocupação (%)"
    FROM pedidos p
    JOIN veiculos v   ON v.veiculo_id = p.veiculo_id
    JOIN motoristas m ON m.motorista_id = p.motorista_id
    WHERE {FILTRO}
    GROUP BY v.veiculo_id
    ORDER BY v.veiculo_id
""", PARAMS)

por_mes = sql(f"""
    SELECT strftime('%Y-%m', p.data)   AS mes,
           SUM(p.valor_venda)          AS "Faturamento",
           SUM(p.custo_combustivel)    AS "Diesel"
    FROM pedidos p
    WHERE {FILTRO}
    GROUP BY mes
    ORDER BY mes
""", PARAMS)
por_mes["Mês"] = por_mes["mes"].map(nome_do_mes)

st.subheader("Onde o diesel pesa mais")
st.dataframe(por_regiao, hide_index=True, width="stretch")

st.subheader("Furgões")
st.dataframe(por_furgao, hide_index=True, width="stretch")

st.subheader("Faturamento e diesel por mês")
# formato "longo": uma linha por mês e por tipo de valor, como o Altair gosta
longo = por_mes.melt(id_vars="Mês", value_vars=["Faturamento", "Diesel"],
                     var_name="Tipo", value_name="Valor (R$)")
grafico = alt.Chart(longo).mark_bar().encode(
    x=alt.X("Mês:N", sort=por_mes["Mês"].tolist(), axis=alt.Axis(labelAngle=0)),
    xOffset="Tipo:N",
    y=alt.Y("Valor (R$):Q"),
    color=alt.Color("Tipo:N", scale=alt.Scale(domain=["Faturamento", "Diesel"],
                                               range=["#1f77b4", "#d62728"])),
    tooltip=["Mês", "Tipo", alt.Tooltip("Valor (R$):Q", format=",.0f")],
).properties(height=320)
st.altair_chart(grafico, width="stretch")

with st.expander("Ver os pedidos filtrados"):
    pedidos = sql(f"""
        SELECT p.pedido_id, p.data, c.nome AS cliente, p.cidade, p.regiao,
               v.nome AS furgao, p.sacos, p.peso_kg, p.valor_venda,
               p.km_ida_volta, p.custo_combustivel, p.ocupacao_furgao_pct, p.status
        FROM pedidos p
        JOIN clientes c ON c.cliente_id = p.cliente_id
        JOIN veiculos v ON v.veiculo_id = p.veiculo_id
        WHERE {FILTRO}
        ORDER BY p.data
    """, PARAMS)
    st.dataframe(pedidos, hide_index=True, width="stretch")
    st.download_button("Baixar CSV", pedidos.to_csv(index=False).encode("utf-8"),
                       "pedidos_filtrados.csv", "text/csv")
