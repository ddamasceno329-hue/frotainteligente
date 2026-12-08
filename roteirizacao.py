"""
FrotaInteligente · Dia 6: roteirização (a "inteligência" das rotas).

Este arquivo não desenha nada: só calcula. A página rotas.py usa estas funções.

A ideia, em 4 passos:
1. Dia fixo por região: os pedidos de uma região na mesma semana saem juntos.
2. Carga: cada rota leva no máximo o que cabe no furgão (1.500 kg).
3. Montagem: começa pelo cliente mais longe e vai sempre para o mais perto
   que ainda cabe no furgão (heurística do "vizinho mais próximo").
4. Ajuste fino: troca a ordem de trechos enquanto o caminho diminuir ("2-opt").

As regras de tempo são as mesmas do gerador de dados, para comparar de igual para igual:
60 km/h na estrada, mais uns 50 min de saída e trânsito em cada trecho entre cidades.
"""

import math

import pandas as pd

FABRICA = (-19.9317, -44.0536)  # Contagem (MG)
CAPACIDADE_KG = 1500             # o Vermelho leva 1.200 kg: a escala por furgão fica para o Dia 7
FATOR_ESTRADA = 1.30             # nos dados, a estrada é 30% mais longa que a linha reta
VELOCIDADE_KMH = 60
TRANSITO_H = 0.85                # saída e trânsito em cada trecho entre cidades (média do gerador)
MESMA_CIDADE_H = 0.25            # 15 min para ir de um cliente a outro na mesma cidade
DESCARGA_H = 0.5                 # 30 min para descarregar em cada cliente
CARGA_H = 0.5                    # 30 min para carregar na fábrica antes de sair
JORNADA_H = 10                   # 8 h + 2 h extras: o limite de um dia de trabalho


# ---------------------------------------------------------------------------
# Distância e tempo
# ---------------------------------------------------------------------------
def km_estrada(a, b):
    """Distância de estrada entre dois pontos (lat, lon): linha reta × fator de estrada."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(h)) * FATOR_ESTRADA


def horas_trecho(km, mesma_cidade):
    return km / VELOCIDADE_KMH + (MESMA_CIDADE_H if mesma_cidade else TRANSITO_H)


def medir_rota(paradas):
    """Km e horas de uma rota: fábrica → paradas na ordem → fábrica."""
    pontos = [(FABRICA, "Contagem")] + [((p["lat"], p["lon"]), p["cidade"]) for p in paradas] \
             + [(FABRICA, "Contagem")]
    km = horas = 0.0
    for (a, cidade_a), (b, cidade_b) in zip(pontos, pontos[1:]):
        d = km_estrada(a, b)
        km += d
        horas += horas_trecho(d, cidade_a == cidade_b)
    horas += CARGA_H + DESCARGA_H * len(paradas)
    return km, horas


# ---------------------------------------------------------------------------
# Montagem das rotas
# ---------------------------------------------------------------------------
def montar_rotas_do_grupo(paradas):
    """Divide as paradas de um grupo (região + semana) em rotas que cabem no furgão."""
    faltam = list(paradas)
    rotas = []
    while faltam:
        # começa pelo cliente mais longe da fábrica: ele "puxa" a rota
        atual = max(faltam, key=lambda p: km_estrada(FABRICA, (p["lat"], p["lon"])))
        rota, carga = [atual], atual["peso_kg"]
        faltam.remove(atual)
        while True:
            cabem = [p for p in faltam if carga + p["peso_kg"] <= CAPACIDADE_KG]
            if not cabem:
                break
            # vai para o mais perto de onde está agora
            atual = min(cabem, key=lambda p: km_estrada((atual["lat"], atual["lon"]),
                                                         (p["lat"], p["lon"])))
            rota.append(atual)
            carga += atual["peso_kg"]
            faltam.remove(atual)
        rotas.append(melhorar_ordem(rota))
    return rotas


def melhorar_ordem(rota):
    """2-opt: inverte um pedaço da rota sempre que isso deixa o caminho mais curto."""
    melhor_km = medir_rota(rota)[0]
    melhorou = True
    while melhorou:
        melhorou = False
        for i in range(len(rota) - 1):
            for j in range(i + 1, len(rota)):
                nova = rota[:i] + rota[i:j + 1][::-1] + rota[j + 1:]
                km = medir_rota(nova)[0]
                if km < melhor_km - 0.01:
                    rota, melhor_km, melhorou = nova, km, True
    return rota


def roteirizar(pedidos, clientes, regioes_quinzenais=()):
    """Monta todas as rotas dos 3 meses. Devolve uma tabela de rotas e outra de paradas.

    regioes_quinzenais: regiões atendidas a cada 2 semanas (Dia 7). Os pedidos das duas
    semanas saem juntos, na segunda semana do par. As regiões se alternam (uma nas
    semanas pares, outra nas ímpares) para não pesar tudo na mesma semana.
    """
    dados = pedidos.merge(clientes[["cliente_id", "nome", "lat", "lon"]], on="cliente_id")
    dados["semana"] = pd.to_datetime(dados["data"]).dt.isocalendar().week.astype(int)
    primeira, ultima = dados["semana"].min(), dados["semana"].max()
    for i, regiao in enumerate(regioes_quinzenais):
        da_regiao = dados["regiao"] == regiao
        turno = i % 2  # 0 ou 1: em qual das duas semanas a região é atendida
        semana = dados.loc[da_regiao, "semana"]
        inicio_do_par = primeira + turno + (semana - primeira - turno) // 2 * 2
        dados.loc[da_regiao, "semana"] = (inicio_do_par + 1).clip(primeira, ultima)

    # Pedidos do mesmo cliente na mesma semana viram uma parada só
    paradas = (dados.groupby(["semana", "regiao", "cliente_id", "nome", "cidade", "lat", "lon"])
               .agg(peso_kg=("peso_kg", "sum"), pedidos=("pedido_id", "count"))
               .reset_index())

    linhas_rotas, linhas_paradas = [], []
    for (semana, regiao), grupo in paradas.groupby(["semana", "regiao"]):
        for rota in montar_rotas_do_grupo(grupo.to_dict("records")):
            rota_id = len(linhas_rotas) + 1
            km, horas = medir_rota(rota)
            carga = sum(p["peso_kg"] for p in rota)
            linhas_rotas.append({
                "rota": rota_id, "semana": semana, "regiao": regiao,
                "paradas": len(rota), "pedidos": sum(p["pedidos"] for p in rota),
                "carga_kg": carga, "ocupacao_pct": carga / CAPACIDADE_KG * 100,
                "km": km, "horas": horas, "dias": math.ceil(horas / JORNADA_H),
                "cidades": " → ".join(dict.fromkeys(p["cidade"] for p in rota)),
            })
            for ordem, p in enumerate(rota, start=1):
                linhas_paradas.append({"rota": rota_id, "ordem": ordem, **p})
    return pd.DataFrame(linhas_rotas), pd.DataFrame(linhas_paradas)


def custo_diesel(km, veiculos, pedidos):
    """Diesel em R$ com o consumo médio da frota e o preço médio pago nos pedidos."""
    consumo = veiculos["consumo_km_l"].mean()
    preco = (pedidos["custo_combustivel"] / pedidos["litros_diesel"]).mean()
    return km / consumo * preco


def situacao_hoje(pedidos):
    """Os mesmos números para o jeito atual: 1 pedido = 1 viagem de ida e volta."""
    horas = 2 * pedidos["horas_ida"] + CARGA_H + DESCARGA_H
    return pd.DataFrame({
        "km": pedidos["km_ida_volta"], "horas": horas,
        "dias": (horas / JORNADA_H).apply(math.ceil),
        "ocupacao_pct": pedidos["ocupacao_furgao_pct"],
        "diesel": pedidos["custo_combustivel"],
    })
