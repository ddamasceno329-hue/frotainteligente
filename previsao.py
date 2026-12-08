"""
FrotaInteligente · Dia 8: página "Previsão" do app.

1. O teste honesto: nos dados do projeto, o status é sorteado e o modelo não aprende nada.
2. Risco de atraso: treinado num histórico fictício de 2 anos com padrões realistas.
3. Demanda: previsão dos kg da empresa nas próximas semanas.
Os modelos ficam em modelos.py; o histórico é criado pelo gerar_historico.py.
"""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from modelos import (demanda_semanal, prever_demanda, preparar_atraso,
                     teste_nos_dados_do_projeto, treinar_atraso)

PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP
AZUL, CINZA = "#1f77b4", "#9a9a9a"


@st.cache_data
def carregar():
    return {t: pd.read_csv(PASTA_DADOS / f"{t}.csv")
            for t in ["historico_entregas", "pedidos", "clientes"]}


@st.cache_resource
def treinar():
    d = carregar()
    modelo, resultado, importancia = treinar_atraso(d["historico_entregas"])
    auc_projeto = teste_nos_dados_do_projeto(d["pedidos"], d["clientes"])
    total, futuro, avaliacao = prever_demanda(demanda_semanal(d["historico_entregas"]))
    return modelo, resultado, importancia, auc_projeto, total, futuro, avaliacao


def numero(valor):
    return f"{valor:,.0f}".replace(",", ".")


def virgula(texto):
    return texto.replace(".", ",")


d = carregar()
hist = d["historico_entregas"]
modelo, resultado, importancia, auc_projeto, total, futuro, avaliacao = treinar()

st.title("Previsão de atrasos e de demanda")
st.caption("Modelos de machine learning com scikit-learn. Todos os dados são fictícios.")

# ---------------------------------------------------------------------------
# 1. O teste honesto
# ---------------------------------------------------------------------------
st.subheader("1. Primeiro, o teste honesto")
a, b = st.columns([1, 2])
a.metric("Acerto do modelo nos dados do projeto (AUC)", virgula(f"{auc_projeto:.2f}"),
         help="AUC vai de 0,5 (igual a um sorteio) a 1,0 (acerta sempre).")
b.markdown(
    "Nos 3 meses usados nos Dias 1 a 7, o status de cada entrega foi **sorteado** pelo "
    "gerador de dados: 85% no prazo, sem relação com distância, furgão ou dia. "
    "O modelo fica perto de **0,5, o mesmo que tirar no cara ou coroa**. "
    "Não é defeito do modelo: não existe padrão nesses dados. "
    "Por isso, os modelos abaixo usam um **histórico de 2 anos** com padrões realistas "
    "(veja no fim da página como ele foi criado).")

# ---------------------------------------------------------------------------
# 2. Risco de atraso
# ---------------------------------------------------------------------------
st.subheader("2. Risco de atraso de cada entrega")
st.caption(f"Floresta aleatória (RandomForest) treinada com {numero(resultado['n_treino'])} "
           f"entregas e testada em {numero(resultado['n_teste'])} entregas dos últimos 6 meses, "
           "que o modelo nunca viu.")
c1, c2, c3 = st.columns(3)
c1.metric("Acerto no teste (AUC)", virgula(f"{resultado['auc']:.2f}"), "0,5 seria um sorteio",
          delta_color="off")
c2.metric("Atrasos na média", virgula(f"{resultado['taxa_media'] * 100:.0f}%"))
c3.metric("Atrasos nas 20% mais arriscadas", virgula(f"{resultado['taxa_top20'] * 100:.0f}%"),
          virgula(f"{resultado['taxa_top20'] / resultado['taxa_media']:.1f}× a média"),
          delta_color="off")

col_grafico, col_calc = st.columns([1, 1])
with col_grafico:
    st.markdown("**O que mais pesa no risco**")
    dados_imp = importancia.rename("peso").reset_index().rename(columns={"index": "fator"})
    dados_imp["peso_pct"] = dados_imp["peso"] * 100
    grafico = alt.Chart(dados_imp).mark_bar(color=AZUL, cornerRadiusEnd=4, height=16).encode(
        x=alt.X("peso_pct:Q", title="Importância no modelo (%)"),
        y=alt.Y("fator:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)),
        tooltip=[alt.Tooltip("fator:N", title="Fator"),
                 alt.Tooltip("peso_pct:Q", title="Importância (%)", format=".1f")],
    ).properties(height=300)
    st.altair_chart(grafico, width="stretch")

with col_calc:
    st.markdown("**Calcule o risco de uma entrega**")
    distancia_regiao = d["clientes"].groupby("regiao")["distancia_base_km"].mean()
    regiao = st.selectbox("Região", distancia_regiao.sort_values().index)
    x1, x2 = st.columns(2)
    peso = x1.slider("Carga (kg)", 50, 800, 300, step=50)
    pedidos_furgao = x2.slider("Pedidos do furgão no dia", 1, 5, 2)
    furgao = x1.selectbox("Furgão", ["Azul", "Amarelo", "Vermelho", "Verde"])
    dia = x2.selectbox("Dia", ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"])
    chuva = st.toggle("Dia de chuva")

    entrega = pd.DataFrame([{"distancia_km": distancia_regiao[regiao], "peso_kg": peso,
                             "pedidos_do_furgao_no_dia": pedidos_furgao,
                             "chuva": "sim" if chuva else "não", "dia_semana": dia,
                             "furgao": furgao}])
    risco = modelo.predict_proba(preparar_atraso(entrega))[0, 1]
    st.metric("Chance de atrasar", virgula(f"{risco * 100:.0f}%"),
              virgula(f"média: {resultado['taxa_media'] * 100:.0f}%"), delta_color="off")
    if risco >= 2 * resultado["taxa_media"]:
        st.warning("Risco alto: vale sair mais cedo, dividir a carga ou trocar de furgão.")

# ---------------------------------------------------------------------------
# 3. Demanda
# ---------------------------------------------------------------------------
st.subheader("3. Quanto a empresa vai entregar nas próximas semanas")
ganho = 1 - avaliacao["erro_modelo"] / avaliacao["erro_palpite"]
media_recente = total["kg"].tail(13).mean()
pico = futuro.loc[futuro["modelo"].idxmax()]

c1, c2, c3 = st.columns(3)
c1.metric("Erro médio do modelo (por semana)", f"{numero(avaliacao['erro_modelo'])} kg",
          virgula(f"{avaliacao['erro_modelo'] / avaliacao['media_teste'] * 100:.0f}% da carga"),
          delta_color="off")
c2.metric("Erro do palpite simples", f"{numero(avaliacao['erro_palpite'])} kg",
          f"o modelo erra {ganho * 100:.0f}% menos", delta_color="off",
          help="Palpite simples: repetir a média das últimas 4 semanas.")
c3.metric("Pico previsto", f"{numero(pico['modelo'])} kg/semana",
          f"+{(pico['modelo'] / media_recente - 1) * 100:.0f}% sobre os últimos 3 meses",
          delta_color="off", help=f"Semana de {pico['semana']:%d/%m/%Y}.")

linhas = pd.concat([
    total[["semana", "kg"]].rename(columns={"kg": "valor"}).assign(serie="Real"),
    total[["semana", "modelo"]].rename(columns={"modelo": "valor"}).assign(serie="Modelo"),
    futuro.rename(columns={"modelo": "valor"}).assign(serie="Previsão"),
])
cores = alt.Scale(domain=["Real", "Modelo", "Previsão"], range=[CINZA, AZUL, AZUL])
tracos = alt.Scale(domain=["Real", "Modelo", "Previsão"], range=[[1, 0], [1, 0], [6, 4]])
grafico = alt.Chart(linhas).mark_line(strokeWidth=2).encode(
    x=alt.X("semana:T", title=None, axis=alt.Axis(format="%b/%y")),
    y=alt.Y("valor:Q", title="Kg por semana"),
    color=alt.Color("serie:N", scale=cores, title=None, legend=alt.Legend(orient="top")),
    strokeDash=alt.StrokeDash("serie:N", scale=tracos, legend=None),
    tooltip=[alt.Tooltip("semana:T", title="Semana", format="%d/%m/%Y"),
             alt.Tooltip("serie:N", title="Série"),
             alt.Tooltip("valor:Q", title="Kg", format=",.0f")],
).properties(height=340)
inicio_teste = alt.Chart(pd.DataFrame({"x": [avaliacao["inicio_teste"]]})).mark_rule(
    color=CINZA, strokeDash=[2, 2]).encode(x="x:T")
st.altair_chart(grafico + inicio_teste, width="stretch")
st.caption("Real = kg pedidos em cada semana · Modelo = tendência + época do ano · "
           "a linha pontilhada vertical marca o início dos 6 meses de teste.")

st.info(f"**O que isso muda na frota:** a carga sobe em dezembro e chega ao pico na semana de "
        f"{pico['semana']:%d/%m/%Y}, com cerca de "
        f"{(pico['modelo'] / media_recente - 1) * 100:.0f}% mais carga que a média dos últimos "
        "3 meses. Na página Escala, algumas semanas já usam o sábado: para a virada do ano, "
        "vale combinar um agregado com antecedência.")

with st.expander("Como o histórico de 2 anos foi criado"):
    st.markdown(
        "O arquivo `historico_entregas.csv` é gerado pelo `gerar_historico.py`, com "
        f"{numero(len(hist))} entregas de dez/2024 a nov/2026. Os padrões foram **plantados de "
        "propósito**, para os modelos terem o que aprender:\n\n"
        "- **Atraso** fica mais provável com mais distância, chuva (mais comum de novembro a "
        "março), sábado, o furgão Verde (o mais velho, de 2018), carga mais pesada e mais "
        "pedidos para o mesmo furgão no dia.\n"
        "- **Demanda** cresce 10% ao ano (o Sul de Minas, 25%), com pico em dezembro e vale "
        "em junho.\n\n"
        "O modelo não sabe dessas regras: ele as **descobre** olhando os dados. Repare que "
        "o gráfico de importância acerta os fatores principais. O sábado aparece fraco porque "
        "tem poucas entregas (meio período). Por região, semana a semana, os números são "
        "pequenos e variam demais para prever bem; por isso a previsão é da empresa toda.")
