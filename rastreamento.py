"""
FrotaInteligente · Dia 5: rastreamento simulado dos furgões.

Página aberta pelo app.py. Escolha um dia e um horário e veja onde cada furgão estava.

Como a simulação funciona (regras simples, fáceis de explicar):
- Cada furgão sai da fábrica às 07:00 e faz os pedidos do dia um depois do outro.
- Cada pedido é uma viagem: fábrica → cliente → fábrica (o jeito de trabalhar de hoje).
- A ida e a volta duram o tempo registrado no pedido (coluna horas_ida).
- Descarregar no cliente leva 30 min; carregar de novo na fábrica, mais 30 min.
- O furgão anda em linha reta no mapa (não segue as estradas, é só uma simulação).
"""

from datetime import datetime, time, timedelta
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from folium.plugins import BeautifyIcon
from streamlit_folium import st_folium

PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP
FABRICA = (-19.9317, -44.0536)  # Contagem (MG)

SAIDA = time(7, 0)                 # horário de saída dos furgões
DESCARGA = timedelta(minutes=30)   # tempo para descarregar no cliente
CARGA = timedelta(minutes=30)      # tempo para carregar de novo na fábrica
JORNADA = timedelta(hours=10)      # 8 h de trabalho + 2 h extras: o limite de um dia

# Cada furgão é desenhado com a cor do seu nome
CORES = {"Azul": "#1f77b4", "Amarelo": "#e6b400", "Vermelho": "#d62728", "Verde": "#2ca02c"}


# ---------------------------------------------------------------------------
# 1. Dados
# ---------------------------------------------------------------------------
@st.cache_data
def carregar_pedidos():
    """Pedidos com o nome e as coordenadas do cliente, o furgão e o motorista."""
    pedidos = pd.read_csv(PASTA_DADOS / "pedidos.csv")
    clientes = pd.read_csv(PASTA_DADOS / "clientes.csv")
    veiculos = pd.read_csv(PASTA_DADOS / "veiculos.csv")
    motoristas = pd.read_csv(PASTA_DADOS / "motoristas.csv")
    return (pedidos
            .merge(clientes[["cliente_id", "nome", "lat", "lon"]], on="cliente_id")
            .rename(columns={"nome": "cliente"})
            .merge(veiculos[["veiculo_id", "nome"]], on="veiculo_id")
            .rename(columns={"nome": "furgao"})
            .merge(motoristas[["motorista_id", "nome"]], on="motorista_id")
            .rename(columns={"nome": "motorista"}))


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


def hora(momento, dia):
    """Mostra '14:30', ou '05:10 (+1 dia)' se já passou da meia-noite."""
    dias_depois = (momento.date() - dia).days
    return f"{momento:%H:%M}" + (f" (+{dias_depois} dia)" if dias_depois else "")


def duracao(intervalo):
    """timedelta(hours=12, minutes=30) -> '12h30'"""
    minutos = int(intervalo.total_seconds() // 60)
    return f"{minutos // 60}h{minutos % 60:02d}"


# ---------------------------------------------------------------------------
# 2. Simulação
# ---------------------------------------------------------------------------
def montar_agenda(pedidos_do_furgao, dia):
    """Transforma os pedidos de um furgão numa lista de trechos com início e fim.

    Tipos de trecho: 'ida', 'descarga', 'volta' e 'carga'.
    """
    agora = datetime.combine(dia, SAIDA)
    trechos = []
    for i, p in enumerate(pedidos_do_furgao.sort_values("pedido_id").itertuples()):
        cliente = (p.lat, p.lon)
        viagem = timedelta(hours=p.horas_ida)
        km = p.km_ida_volta / 2
        if i > 0:  # a partir do 2º pedido, carrega de novo antes de sair
            trechos.append(dict(tipo="carga", inicio=agora, fim=agora + CARGA,
                                de=FABRICA, para=FABRICA, km=0, pedido=None,
                                texto="Carregando na fábrica"))
            agora += CARGA
        trechos.append(dict(tipo="ida", inicio=agora, fim=agora + viagem,
                            de=FABRICA, para=cliente, km=km, pedido=p.pedido_id,
                            texto=f"Indo para {p.cliente} ({p.cidade})"))
        agora += viagem
        trechos.append(dict(tipo="descarga", inicio=agora, fim=agora + DESCARGA,
                            de=cliente, para=cliente, km=0, pedido=p.pedido_id,
                            texto=f"Descarregando em {p.cidade}"))
        agora += DESCARGA
        trechos.append(dict(tipo="volta", inicio=agora, fim=agora + viagem,
                            de=cliente, para=FABRICA, km=km, pedido=p.pedido_id,
                            texto=f"Voltando de {p.cidade} para a fábrica"))
        agora += viagem
    return trechos


def onde_esta(trechos, momento, dia):
    """Diz onde o furgão está num momento, o que está fazendo e o que já fez."""
    situacao = dict(posicao=FABRICA, texto="Na fábrica, sai às 07:00", km=0.0,
                    entregues=set(), caminho=[FABRICA])
    for t in trechos:
        if momento >= t["fim"]:  # trecho já terminou
            situacao["km"] += t["km"]
            if t["tipo"] == "descarga":
                situacao["entregues"].add(t["pedido"])
            if t["tipo"] in ("ida", "volta"):
                situacao["caminho"].append(t["para"])
            continue
        if momento >= t["inicio"]:  # trecho em andamento
            fracao = (momento - t["inicio"]) / (t["fim"] - t["inicio"])
            lat = t["de"][0] + (t["para"][0] - t["de"][0]) * fracao
            lon = t["de"][1] + (t["para"][1] - t["de"][1]) * fracao
            situacao.update(posicao=(lat, lon), texto=t["texto"])
            situacao["km"] += t["km"] * fracao
            situacao["caminho"].append((lat, lon))
        return situacao  # trecho em andamento ou ainda não começou
    situacao["texto"] = f"Encerrou o dia às {hora(trechos[-1]['fim'], dia)}"
    return situacao


def horas_por_furgao_e_dia(pedidos):
    """Horas de trabalho de cada furgão em cada dia, com as mesmas regras da simulação."""
    grupos = pedidos.groupby(["data", "veiculo_id"])
    viagens = grupos["horas_ida"].sum() * 2          # ida + volta
    n = grupos.size()
    horas = viagens + n * DESCARGA.seconds / 3600 + (n - 1) * CARGA.seconds / 3600
    return horas.rename("horas").reset_index()


# ---------------------------------------------------------------------------
# 3. Tela
# ---------------------------------------------------------------------------
pedidos = carregar_pedidos()

st.title("Rastreamento simulado · um dia de entregas")
st.caption("Os furgões saem às 07:00 e fazem os pedidos do dia um depois do outro, "
           "cada um numa viagem de ida e volta. O trajeto é em linha reta: é uma simulação.")

datas = sorted(pedidos["data"].unique())
pedidos_por_data = pedidos.groupby("data").size()
data_txt = st.sidebar.selectbox(
    "Dia", datas,
    format_func=lambda d: f"{pd.Timestamp(d):%d/%m/%Y} · {pedidos_por_data[d]} pedidos")
dia = pd.Timestamp(data_txt).date()

do_dia = pedidos[pedidos["data"] == data_txt]
agendas = {vid: montar_agenda(grupo, dia) for vid, grupo in do_dia.groupby("veiculo_id")}

inicio = datetime.combine(dia, SAIDA)
ultimo_fim = max(trechos[-1]["fim"] for trechos in agendas.values())
fim = inicio + timedelta(minutes=15 * -(-(ultimo_fim - inicio).total_seconds() // 900))

momento = st.sidebar.slider(
    "Horário", min_value=inicio, max_value=fim, value=min(inicio + timedelta(hours=4), fim),
    step=timedelta(minutes=15), format="DD/MM HH:mm",
    key=f"horario_{data_txt}")  # um controle por dia, para não guardar um horário de outro dia
st.sidebar.caption("Arraste o horário para ver os furgões andando.")
st.sidebar.divider()
st.sidebar.caption("Dados fictícios · projeto de estudo FrotaInteligente")

situacoes = {vid: onde_esta(trechos, momento, dia) for vid, trechos in agendas.items()}
entregues = set().union(*(s["entregues"] for s in situacoes.values()))
em_rota = sum(s["texto"].startswith(("Indo", "Voltando", "Descarregando")) for s in situacoes.values())

st.subheader(f"{momento:%d/%m/%Y} às {hora(momento, dia)}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Pedidos do dia", len(do_dia))
c2.metric("Entregas feitas", f"{len(entregues)} de {len(do_dia)}")
c3.metric("Furgões na estrada agora", f"{em_rota} de {len(agendas)}")
c4.metric("Km rodados até agora", numero(sum(s["km"] for s in situacoes.values())))

# --- Mapa ---------------------------------------------------------------------
esri = "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
mapa = folium.Map(location=[-19.8, -45.0], zoom_start=7, scrollWheelZoom=False,
                  tiles=esri + "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", attr="Esri")
folium.TileLayer(tiles=esri + "World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
                 attr="Esri", overlay=True).add_to(mapa)
folium.Marker(FABRICA, tooltip="Fábrica Bom Faro (Contagem)",
              icon=folium.Icon(color="red", icon="industry", prefix="fa")).add_to(mapa)

# Clientes do dia: vazio = esperando, cheio = já recebeu
for p in do_dia.itertuples():
    cor = CORES[p.furgao]
    feito = p.pedido_id in entregues
    if not feito:  # rota planejada, tracejada
        folium.PolyLine([FABRICA, (p.lat, p.lon)], color=cor, weight=2, opacity=0.35,
                        dash_array="6 8").add_to(mapa)
    folium.CircleMarker(
        (p.lat, p.lon), radius=8, color=cor, weight=2,
        fill=True, fill_color=cor if feito else "white", fill_opacity=0.9,
        tooltip=(f"<b>{p.cliente}</b><br>{p.cidade} · furgão {p.furgao}<br>"
                 f"{p.sacos} sacos · {numero(p.peso_kg)} kg<br>"
                 + ("✅ entregue" if feito else "⏳ esperando")),
    ).add_to(mapa)

# Furgões: o caminho já feito (linha cheia) e a posição agora (ícone)
for vid, s in situacoes.items():
    furgao = do_dia.loc[do_dia["veiculo_id"] == vid, "furgao"].iloc[0]
    cor = CORES[furgao]
    if len(s["caminho"]) > 1:
        folium.PolyLine(s["caminho"], color=cor, weight=4, opacity=0.9).add_to(mapa)
    folium.Marker(
        s["posicao"],
        tooltip=f"<b>Furgão {furgao}</b><br>{s['texto']}<br>{numero(s['km'])} km no dia",
        icon=BeautifyIcon(icon="truck", icon_shape="marker", border_color=cor,
                          background_color=cor, text_color="white"),
    ).add_to(mapa)

pontos = do_dia[["lat", "lon"]].values.tolist() + [list(FABRICA)]
mapa.fit_bounds([[min(p[0] for p in pontos), min(p[1] for p in pontos)],
                 [max(p[0] for p in pontos), max(p[1] for p in pontos)]])

st_folium(mapa, height=520, use_container_width=True, returned_objects=[])
st.caption("Linha cheia = caminho já feito · tracejado = entrega que falta · "
           "círculo cheio = cliente já atendido")

# --- Situação de cada furgão ----------------------------------------------------
linhas = []
for vid, trechos in agendas.items():
    grupo = do_dia[do_dia["veiculo_id"] == vid]
    s = situacoes[vid]
    trabalho = trechos[-1]["fim"] - inicio
    linhas.append({
        "Furgão": grupo["furgao"].iloc[0],
        "Motorista": grupo["motorista"].iloc[0],
        "Agora": s["texto"],
        "Entregas": f"{len(s['entregues'])} de {len(grupo)}",
        "Km até agora": round(s["km"]),
        "Volta à fábrica": hora(trechos[-1]["fim"], dia),
        "Horas de trabalho": duracao(trabalho) + (" ⚠️" if trabalho > JORNADA else ""),
    })
st.subheader("Situação de cada furgão")
st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")

passou = [l for l in linhas if "⚠️" in l["Horas de trabalho"]]
if passou:
    nomes = ", ".join(f"{l['Furgão']} ({l['Horas de trabalho'].replace(' ⚠️', '')})" for l in passou)
    st.warning(f"Neste dia, {len(passou)} de {len(linhas)} furgões passam de 10 horas de trabalho: "
               f"{nomes}. Com 1 pedido = 1 viagem, as entregas do dia não cabem na jornada.")

# --- Isso é comum? --------------------------------------------------------------
with st.expander("Isso acontece em todos os dias?"):
    horas = horas_por_furgao_e_dia(pedidos)
    a, b, c = st.columns(3)
    a.metric("Dias de trabalho de um furgão", len(horas))
    b.metric("Passam de 10 h", f"{(horas['horas'] > 10).mean() * 100:.0f}%")
    c.metric("Passam de 24 h", f"{(horas['horas'] > 24).mean() * 100:.0f}%")
    st.markdown(
        "Na maioria dos dias, as viagens que um furgão recebe não cabem numa jornada. "
        "Na prática, isso vira atraso, hora extra ou entrega empurrada para o dia seguinte. "
        "**É isso que o Dia 6 ataca:** juntar entregas da mesma região numa rota só, "
        "em vez de uma viagem de ida e volta para cada pedido.")
