"""
FrotaInteligente · Dia 7: escala semanal dos furgões e frete de retorno.

Este arquivo só calcula; a página escala.py mostra os resultados.
Ele parte das rotas do Dia 6 (roteirizacao.py) e responde duas perguntas:

1. Frete de retorno: na volta, o furgão pode passar num fornecedor e trazer
   matéria-prima para a fábrica, em vez de voltar vazio?
2. Escala: qual furgão faz cada rota, e em que dias da semana?

Valores marcados como HIPÓTESE são estimativas fictícias, como os dados do projeto.
"""

import math

import pandas as pd

from roteirizacao import FABRICA, JORNADA_H, VELOCIDADE_KMH, km_estrada

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]  # sábado só se não couber na semana
DIAS_UTEIS = 5

DESVIO_MAX_KM = 80          # aceita passar no fornecedor se aumentar a volta em até 80 km
COLETA_H = 0.5              # 30 min para carregar a matéria-prima no fornecedor
TARIFA_FRETE = 0.25         # HIPÓTESE: R$ por tonelada por km pago a uma transportadora
CUSTO_PERNOITE = 180        # HIPÓTESE: R$ por noite fora (hotel e alimentação do motorista)


# ---------------------------------------------------------------------------
# 1. Frete de retorno
# ---------------------------------------------------------------------------
def planejar_retornos(rotas, paradas, fornecedores):
    """Para cada rota, procura o fornecedor que menos aumenta a volta.

    Desvio = (última parada → fornecedor → fábrica) − (última parada → fábrica).
    Se o desvio for de até DESVIO_MAX_KM, a rota passa a voltar carregada.
    """
    ultimas = paradas.sort_values("ordem").groupby("rota").last()
    linhas = []
    for r in rotas.itertuples():
        ultima = (ultimas.loc[r.rota, "lat"], ultimas.loc[r.rota, "lon"])
        volta_direta = km_estrada(ultima, FABRICA)
        melhor = None
        for f in fornecedores.itertuples():
            ponto = (f.lat, f.lon)
            desvio = km_estrada(ultima, ponto) + km_estrada(ponto, FABRICA) - volta_direta
            if desvio <= DESVIO_MAX_KM and (melhor is None or desvio < melhor["desvio_km"]):
                melhor = {"rota": r.rota, "fornecedor": f.nome, "cidade_fornecedor": f.cidade,
                          "insumo": f.insumo, "desvio_km": max(desvio, 0),
                          "km_ate_fabrica": km_estrada(ponto, FABRICA)}
        if melhor:
            linhas.append(melhor)
    retornos = pd.DataFrame(linhas, columns=["rota", "fornecedor", "cidade_fornecedor", "insumo",
                                             "desvio_km", "km_ate_fabrica"])

    # A rota fica um pouco maior: o desvio e o tempo de carregar no fornecedor
    rotas = rotas.merge(retornos, on="rota", how="left")
    rotas["com_retorno"] = rotas["fornecedor"].notna()
    extra_h = rotas["desvio_km"].fillna(0) / VELOCIDADE_KMH + rotas["com_retorno"] * COLETA_H
    rotas["km"] = rotas["km"] + rotas["desvio_km"].fillna(0)
    rotas["horas"] = rotas["horas"] + extra_h
    rotas["dias"] = (rotas["horas"] / JORNADA_H).apply(math.ceil)
    return rotas


# ---------------------------------------------------------------------------
# 2. Escala da semana
# ---------------------------------------------------------------------------
def escalar_semana(rotas_da_semana, veiculos):
    """Encaixa as rotas de uma semana nos furgões, de segunda a sexta (sábado se precisar).

    Regra (gulosa, fácil de explicar):
    - Primeiro as rotas mais longas, que são as mais difíceis de encaixar.
    - Uma rota de vários dias ocupa dias seguidos do mesmo furgão (com pernoite).
      No último dia ela só usa as horas que sobram: o furgão chega cedo e ainda
      pode fazer uma rota curta à tarde.
    - Rotas de 1 dia podem dividir o dia com outra, se as duas somarem até 10 h.
    - O furgão precisa aguentar a carga (o Vermelho leva só 1.200 kg).
    - Entre as opções possíveis, fica a que termina mais cedo; no empate,
      o furgão menos usado na semana, para dividir o trabalho.
    """
    horas_usadas = {v: [0.0] * len(DIAS) for v in veiculos["veiculo_id"]}
    capacidade = dict(zip(veiculos["veiculo_id"], veiculos["capacidade_kg"]))
    escala = []
    ordem = rotas_da_semana.sort_values(["dias", "horas"], ascending=False)
    for r in ordem.itertuples():
        opcoes = []
        for v, uso in horas_usadas.items():
            if r.carga_kg > capacidade[v]:
                continue
            for inicio in range(len(DIAS) - r.dias + 1):
                dias = range(inicio, inicio + r.dias)
                if r.dias == 1:
                    cabe = uso[inicio] + r.horas <= JORNADA_H
                else:
                    cabe = all(uso[d] == 0 for d in dias)
                if cabe:
                    opcoes.append((inicio + r.dias - 1, sum(uso), inicio, v))
                    break  # o primeiro início possível desse furgão já é o mais cedo
        if not opcoes:
            escala.append({"rota": r.rota, "veiculo_id": None, "inicio": None, "fim": None})
            continue
        fim, _, inicio, v = min(opcoes)
        for d in range(inicio, fim):
            horas_usadas[v][d] = JORNADA_H                              # dias inteiros na estrada
        horas_usadas[v][fim] += r.horas - JORNADA_H * (r.dias - 1)      # o que sobra no último dia
        escala.append({"rota": r.rota, "veiculo_id": v, "inicio": inicio, "fim": fim})
    return pd.DataFrame(escala)


def escalar_tudo(rotas, veiculos):
    """Roda a escala semana a semana e junta tudo numa tabela só."""
    partes = []
    for semana, grupo in rotas.groupby("semana"):
        partes.append(escalar_semana(grupo, veiculos))
    escala = rotas.merge(pd.concat(partes), on="rota")
    escala = escala.merge(veiculos[["veiculo_id", "nome", "capacidade_kg"]], on="veiculo_id",
                          how="left").rename(columns={"nome": "furgao"})
    escala["pernoites"] = escala["dias"] - 1
    # o que volta na caçamba: a capacidade do furgão escalado
    escala["carga_retorno_kg"] = escala["capacidade_kg"].where(escala["com_retorno"], 0).fillna(0)
    escala["frete_retorno_rs"] = (escala["carga_retorno_kg"] / 1000
                                  * escala["km_ate_fabrica"].fillna(0) * TARIFA_FRETE)
    return escala


def calendario(escala_da_semana):
    """Tabela furgão × dia, com a região de cada rota (para desenhar a semana)."""
    tabela = {f: {d: "" for d in DIAS} for f in ["Azul", "Amarelo", "Vermelho", "Verde"]}
    for r in escala_da_semana.dropna(subset=["furgao"]).itertuples():
        for d in range(int(r.inicio), int(r.fim) + 1):
            texto = r.regiao + (f" ({d - int(r.inicio) + 1}/{r.dias})" if r.dias > 1 else "")
            atual = tabela[r.furgao][DIAS[d]]
            tabela[r.furgao][DIAS[d]] = f"{atual} + {texto}" if atual else texto
    return pd.DataFrame(tabela).T
