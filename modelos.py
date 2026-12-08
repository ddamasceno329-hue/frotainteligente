"""
FrotaInteligente · Dia 8: modelos de previsão (scikit-learn).

Este arquivo só calcula; a página previsao.py mostra os resultados.

1. Risco de atraso: uma floresta aleatória (RandomForest) aprende, com o histórico,
   quais entregas costumam atrasar. Avaliação justa: treina nos primeiros 18 meses
   e testa nos últimos 6, que o modelo nunca viu.
2. Demanda: uma regressão com tendência e sazonalidade prevê os kg da empresa em cada
   semana. É comparada com um palpite simples: a média das últimas 4 semanas.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.metrics import roc_auc_score

COLUNAS_ATRASO = ["distancia_km", "peso_kg", "pedidos_do_furgao_no_dia", "chuva", "sabado",
                  "furgao_Azul", "furgao_Amarelo", "furgao_Vermelho", "furgao_Verde"]
NOMES_AMIGAVEIS = {
    "distancia_km": "Distância", "peso_kg": "Peso da carga",
    "pedidos_do_furgao_no_dia": "Pedidos do furgão no dia", "chuva": "Chuva",
    "sabado": "Sábado", "furgao_Azul": "Furgão Azul", "furgao_Amarelo": "Furgão Amarelo",
    "furgao_Vermelho": "Furgão Vermelho", "furgao_Verde": "Furgão Verde (2018)",
}
SEMANAS_TESTE = 26   # demanda: as últimas 26 semanas (6 meses) ficam para o teste


# ---------------------------------------------------------------------------
# 1. Risco de atraso
# ---------------------------------------------------------------------------
def preparar_atraso(hist):
    """Transforma o histórico em números que o modelo entende."""
    x = hist[["distancia_km", "peso_kg", "pedidos_do_furgao_no_dia"]].copy()
    x["chuva"] = (hist["chuva"] == "sim").astype(int)
    x["sabado"] = (hist["dia_semana"] == "Sáb").astype(int)
    for nome in ["Azul", "Amarelo", "Vermelho", "Verde"]:
        x[f"furgao_{nome}"] = (hist["furgao"] == nome).astype(int)
    return x[COLUNAS_ATRASO]


def treinar_atraso(hist):
    """Treina nos primeiros 18 meses e testa nos últimos 6."""
    hist = hist.sort_values("data")
    corte = (pd.to_datetime(hist["data"]).max() - pd.DateOffset(months=6)).strftime("%Y-%m-%d")
    treino, teste = hist[hist["data"] <= corte], hist[hist["data"] > corte]

    modelo = RandomForestClassifier(n_estimators=300, min_samples_leaf=20, random_state=0)
    modelo.fit(preparar_atraso(treino), treino["atrasou"])
    risco = modelo.predict_proba(preparar_atraso(teste))[:, 1]

    # As 20% entregas que o modelo acha mais arriscadas: quantas atrasaram de verdade?
    top = risco >= np.quantile(risco, 0.8)
    resultado = {
        "auc": roc_auc_score(teste["atrasou"], risco),
        "taxa_media": teste["atrasou"].mean(),
        "taxa_top20": teste.loc[top, "atrasou"].mean(),
        "n_treino": len(treino), "n_teste": len(teste), "corte": corte,
    }
    importancia = (pd.Series(modelo.feature_importances_, index=COLUNAS_ATRASO)
                   .rename(NOMES_AMIGAVEIS).sort_values(ascending=False))
    return modelo, resultado, importancia


def teste_nos_dados_do_projeto(pedidos, clientes):
    """O mesmo método nos 3 meses dos Dias 1 a 7, em que o status foi sorteado."""
    dados = pedidos.merge(clientes[["cliente_id", "distancia_base_km"]], on="cliente_id")
    hist = pd.DataFrame({
        "data": dados["data"], "distancia_km": dados["distancia_base_km"],
        "peso_kg": dados["peso_kg"],
        "pedidos_do_furgao_no_dia": dados.groupby(["data", "veiculo_id"])["pedido_id"]
                                         .transform("count"),
        "chuva": "não",
        "dia_semana": pd.to_datetime(dados["data"]).dt.day_of_week.map(
            {0: "Seg", 1: "Ter", 2: "Qua", 3: "Qui", 4: "Sex", 5: "Sáb"}),
        "furgao": dados["veiculo_id"].map({"V01": "Azul", "V02": "Amarelo",
                                           "V03": "Vermelho", "V04": "Verde"}),
        "atrasou": (dados["status"] != "entregue no prazo").astype(int),
    })
    hist = hist.sort_values("data")
    corte = int(len(hist) * 0.7)  # 70% mais antigos para treinar, 30% para testar
    treino, teste = hist.iloc[:corte], hist.iloc[corte:]
    modelo = RandomForestClassifier(n_estimators=300, min_samples_leaf=20, random_state=0)
    modelo.fit(preparar_atraso(treino), treino["atrasou"])
    return roc_auc_score(teste["atrasou"], modelo.predict_proba(preparar_atraso(teste))[:, 1])


# ---------------------------------------------------------------------------
# 2. Demanda por região
# ---------------------------------------------------------------------------
def demanda_semanal(hist):
    """Kg pedidos por região em cada semana (a semana começa na segunda)."""
    datas = pd.to_datetime(hist["data"])
    semana = datas - pd.to_timedelta(datas.dt.day_of_week, unit="D")
    tabela = (hist.assign(semana=semana).groupby(["semana", "regiao"])["peso_kg"].sum()
              .unstack(fill_value=0).stack().rename("kg").reset_index())
    return tabela


def _variaveis(semanas, inicio):
    """Tendência (semanas desde o início) e sazonalidade (seno e cosseno da época do ano)."""
    t = (semanas - inicio).dt.days / 7
    angulo = 2 * np.pi * semanas.dt.day_of_year / 365.25
    return pd.DataFrame({"t": t, "sen": np.sin(angulo), "cos": np.cos(angulo)})


def prever_demanda(demanda, semanas_a_frente=8):
    """Prevê os kg da empresa toda por semana.

    Por região, semana a semana, os números são pequenos e variam demais: no teste,
    o modelo quase não ganhava do palpite. No total da empresa, o padrão aparece.
    Devolve: semanas com o real e a linha do modelo, as semanas futuras e a avaliação.
    """
    total = demanda.groupby("semana")["kg"].sum().reset_index().sort_values("semana")
    inicio = total["semana"].min()
    treino, teste = total.iloc[:-SEMANAS_TESTE], total.iloc[-SEMANAS_TESTE:]

    # avaliação: treina sem as últimas 26 semanas e compara com o que aconteceu
    modelo = LinearRegression().fit(_variaveis(treino["semana"], inicio), treino["kg"])
    prev_teste = modelo.predict(_variaveis(teste["semana"], inicio))
    palpite = treino["kg"].tail(4).mean()  # palpite simples: média das últimas 4 semanas
    avaliacao = {"erro_modelo": np.abs(prev_teste - teste["kg"]).mean(),
                 "erro_palpite": np.abs(palpite - teste["kg"]).mean(),
                 "media_teste": teste["kg"].mean(), "inicio_teste": teste["semana"].min()}

    # previsão de verdade: treina com tudo e olha para frente
    modelo = LinearRegression().fit(_variaveis(total["semana"], inicio), total["kg"])
    total["modelo"] = modelo.predict(_variaveis(total["semana"], inicio))
    futuras = pd.Series(pd.date_range(total["semana"].max() + pd.Timedelta(weeks=1),
                                      periods=semanas_a_frente, freq="7D"))
    futuro = pd.DataFrame({"semana": futuras,
                           "modelo": modelo.predict(_variaveis(futuras, inicio))})
    return total, futuro, avaliacao
