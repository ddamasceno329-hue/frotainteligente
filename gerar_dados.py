"""
FrotaInteligente - Versão 1: gerador de dados fictícios
=======================================================

Empresa fictícia: Bom Faro Rações
- Fabrica e vende ração para cães e gatos.
- Fábrica e base logística em Contagem (MG).
- Entrega em todo o estado de Minas Gerais com 4 furgões:
  Azul, Amarelo, Vermelho e Verde.

Este script cria arquivos CSV com dados FICTÍCIOS:
  veiculos.csv, motoristas.csv, produtos.csv, clientes.csv, pedidos.csv

Os pedidos simulam a situação ATUAL da empresa: os furgões são escolhidos
quase ao acaso, sem planejamento de rota. Nas próximas semanas, a análise
vai mostrar onde está o desperdício, e a otimização vai corrigir isso.

Como rodar:  python gerar_dados.py
Usa só bibliotecas que já vêm com o Python (não precisa instalar nada).
"""

import csv
import math
import os
import random
from datetime import date, timedelta

# ---------------------------------------------------------------
# CONFIGURAÇÕES (mude aqui para gerar cenários diferentes)
# ---------------------------------------------------------------
NOME_EMPRESA = "Bom Faro Rações"
SEMENTE = 42                 # mesma semente = mesmos dados toda vez
DATA_INICIO = date(2026, 9, 1)
DIAS = 90                    # 3 meses de operação
PEDIDOS_POR_DIA = (4, 9)     # mínimo e máximo de pedidos por dia útil
PASTA_SAIDA = "dados"
PRECO_DIESEL = 6.20          # R$ por litro (valor fictício)
FATOR_ESTRADA = 1.3          # estrada é ~30% mais longa que a linha reta

random.seed(SEMENTE)

# Base da empresa (fábrica + garagem dos furgões)
BASE = {"cidade": "Contagem", "lat": -19.93, "lon": -44.05}

# ---------------------------------------------------------------
# 1. VEÍCULOS: os 4 furgões, cada um com o nome da sua cor
# ---------------------------------------------------------------
veiculos = [
    {"veiculo_id": "V01", "nome": "Azul",     "placa": "ABC1D23", "capacidade_kg": 1500, "consumo_km_l": 8.5, "ano": 2021},
    {"veiculo_id": "V02", "nome": "Amarelo",  "placa": "DEF4G56", "capacidade_kg": 1500, "consumo_km_l": 8.0, "ano": 2019},
    {"veiculo_id": "V03", "nome": "Vermelho", "placa": "HIJ7K89", "capacidade_kg": 1200, "consumo_km_l": 9.0, "ano": 2023},
    {"veiculo_id": "V04", "nome": "Verde",    "placa": "LMN0P12", "capacidade_kg": 1500, "consumo_km_l": 7.5, "ano": 2018},
]

# ---------------------------------------------------------------
# 2. MOTORISTAS: um fixo para cada furgão
# ---------------------------------------------------------------
motoristas = [
    {"motorista_id": "M01", "nome": "Carlos Souza",    "veiculo_id": "V01", "anos_experiencia": 12},
    {"motorista_id": "M02", "nome": "Joana Ribeiro",   "veiculo_id": "V02", "anos_experiencia": 6},
    {"motorista_id": "M03", "nome": "Paulo Andrade",   "veiculo_id": "V03", "anos_experiencia": 3},
    {"motorista_id": "M04", "nome": "Renato Ferreira", "veiculo_id": "V04", "anos_experiencia": 15},
]
motorista_do_veiculo = {m["veiculo_id"]: m["motorista_id"] for m in motoristas}

# ---------------------------------------------------------------
# 3. PRODUTOS: rações de fabricação própria
# ---------------------------------------------------------------
produtos = [
    {"produto_id": "P01", "nome": "Ração Cão Adulto",    "animal": "cão",  "peso_saco_kg": 15, "preco_saco": 119.90},
    {"produto_id": "P02", "nome": "Ração Cão Filhote",   "animal": "cão",  "peso_saco_kg": 10, "preco_saco": 99.90},
    {"produto_id": "P03", "nome": "Ração Cão Premium",   "animal": "cão",  "peso_saco_kg": 20, "preco_saco": 189.90},
    {"produto_id": "P04", "nome": "Ração Gato Adulto",   "animal": "gato", "peso_saco_kg": 10, "preco_saco": 109.90},
    {"produto_id": "P05", "nome": "Ração Gato Castrado", "animal": "gato", "peso_saco_kg": 10, "preco_saco": 124.90},
]

# ---------------------------------------------------------------
# 4. CIDADES de Minas Gerais (coordenadas aproximadas)
# ---------------------------------------------------------------
cidades = [
    ("Belo Horizonte", "Central", -19.92, -43.94),
    ("Betim", "Central", -19.97, -44.20),
    ("Sete Lagoas", "Central", -19.46, -44.25),
    ("Itabira", "Central", -19.62, -43.23),
    ("Ouro Preto", "Central", -20.39, -43.50),
    ("Curvelo", "Central", -18.76, -44.43),
    ("Divinópolis", "Oeste", -20.14, -44.89),
    ("Formiga", "Oeste", -20.46, -45.43),
    ("Juiz de Fora", "Zona da Mata", -21.76, -43.35),
    ("Barbacena", "Campo das Vertentes", -21.23, -43.77),
    ("Conselheiro Lafaiete", "Campo das Vertentes", -20.66, -43.79),
    ("Lavras", "Campo das Vertentes", -21.25, -45.00),
    ("Varginha", "Sul de Minas", -21.55, -45.43),
    ("Pouso Alegre", "Sul de Minas", -22.23, -45.94),
    ("Poços de Caldas", "Sul de Minas", -21.79, -46.56),
    ("Uberlândia", "Triângulo Mineiro", -18.92, -48.28),
    ("Uberaba", "Triângulo Mineiro", -19.75, -47.93),
    ("Patos de Minas", "Alto Paranaíba", -18.58, -46.52),
    ("Montes Claros", "Norte de Minas", -16.73, -43.86),
    ("Ipatinga", "Vale do Aço", -19.47, -42.54),
    ("Governador Valadares", "Vale do Rio Doce", -18.85, -41.95),
    ("Teófilo Otoni", "Vale do Mucuri", -17.86, -41.51),
]

# Cidades grandes e perto da base aparecem mais nos pedidos
pesos_cidades = [10, 5, 4, 2, 2, 2, 4, 2, 5, 2, 2, 2, 3, 2, 2, 4, 3, 2, 3, 3, 2, 1]


def distancia_km(lat1, lon1, lat2, lon2):
    """Distância em linha reta entre dois pontos (fórmula de Haversine)."""
    raio_terra = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    return raio_terra * 2 * math.asin(math.sqrt(a))


# ---------------------------------------------------------------
# 5. CLIENTES: pet shops, agropecuárias, clínicas veterinárias
# ---------------------------------------------------------------
tipos_cliente = ["Pet Shop", "Agropecuária", "Clínica Veterinária", "Casa de Ração"]
nomes_fantasia = ["Amigo Fiel", "Patinhas", "Bicho Feliz", "Quatro Patas", "Focinho",
                  "Mundo Animal", "Pet Vida", "Rabo Abanando", "Toca do Gato", "Cão Amigo",
                  "Bom Pasto", "Vila Pet", "Bichos & Cia", "Miau Au", "Pata Branca"]

clientes = []
for i in range(1, 61):  # 60 clientes
    cidade, regiao, lat, lon = random.choices(cidades, weights=pesos_cidades)[0]
    # espalha o cliente um pouco dentro da cidade (até ~3 km)
    lat_cli = round(lat + random.uniform(-0.03, 0.03), 5)
    lon_cli = round(lon + random.uniform(-0.03, 0.03), 5)
    dist = distancia_km(BASE["lat"], BASE["lon"], lat_cli, lon_cli) * FATOR_ESTRADA
    clientes.append({
        "cliente_id": f"C{i:03d}",
        "nome": f"{random.choice(tipos_cliente)} {random.choice(nomes_fantasia)}",
        "cidade": cidade,
        "regiao": regiao,
        "lat": lat_cli,
        "lon": lon_cli,
        "distancia_base_km": round(dist, 1),
    })

# ---------------------------------------------------------------
# 6. PEDIDOS: 3 meses de entregas, do jeito que é feito HOJE
# ---------------------------------------------------------------
pedidos = []
numero = 1
for d in range(DIAS):
    dia = DATA_INICIO + timedelta(days=d)
    if dia.weekday() == 6:  # domingo não tem entrega
        continue

    qtd_pedidos = random.randint(*PEDIDOS_POR_DIA)
    if dia.weekday() == 5:  # sábado: meio período
        qtd_pedidos = qtd_pedidos // 2

    for _ in range(qtd_pedidos):
        cliente = random.choice(clientes)
        produto = random.choice(produtos)
        sacos = random.randint(5, 40)
        peso = sacos * produto["peso_saco_kg"]

        # SITUAÇÃO ATUAL: o furgão é escolhido sem olhar a rota
        veiculo = random.choice(veiculos)

        # tempo de viagem: média de 60 km/h + atrasos aleatórios
        dist = cliente["distancia_base_km"]
        horas = dist / 60 + random.uniform(0.2, 1.5)

        # status da entrega
        sorteio = random.random()
        if sorteio < 0.85:
            status = "entregue no prazo"
        elif sorteio < 0.97:
            status = "entregue com atraso"
        else:
            status = "devolvido"

        # ida e volta; a volta é sempre VAZIA (é o que queremos melhorar)
        km_total = dist * 2
        litros = km_total / veiculo["consumo_km_l"]

        pedidos.append({
            "pedido_id": f"PED{numero:05d}",
            "data": dia.isoformat(),
            "cliente_id": cliente["cliente_id"],
            "cidade": cliente["cidade"],
            "regiao": cliente["regiao"],
            "produto_id": produto["produto_id"],
            "sacos": sacos,
            "peso_kg": peso,
            "valor_venda": round(sacos * produto["preco_saco"], 2),
            "veiculo_id": veiculo["veiculo_id"],
            "motorista_id": motorista_do_veiculo[veiculo["veiculo_id"]],
            "km_ida_volta": round(km_total, 1),
            "horas_ida": round(horas, 2),
            "litros_diesel": round(litros, 1),
            "custo_combustivel": round(litros * PRECO_DIESEL, 2),
            "ocupacao_furgao_pct": round(peso / veiculo["capacidade_kg"] * 100, 1),
            "volta_vazia": "sim",
            "status": status,
        })
        numero += 1


# ---------------------------------------------------------------
# 7. SALVAR TUDO EM CSV
# ---------------------------------------------------------------
def salvar_csv(nome_arquivo, linhas):
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    caminho = os.path.join(PASTA_SAIDA, nome_arquivo)
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)
    print(f"  {caminho:<25} {len(linhas):>5} linhas")


print(f"\n{NOME_EMPRESA} - gerando dados fictícios...\n")
salvar_csv("veiculos.csv", veiculos)
salvar_csv("motoristas.csv", motoristas)
salvar_csv("produtos.csv", produtos)
salvar_csv("clientes.csv", clientes)
salvar_csv("pedidos.csv", pedidos)

# Um resumo rápido para conferir
total_km = sum(p["km_ida_volta"] for p in pedidos)
total_comb = sum(p["custo_combustivel"] for p in pedidos)
total_vendas = sum(p["valor_venda"] for p in pedidos)
ocupacao_media = sum(p["ocupacao_furgao_pct"] for p in pedidos) / len(pedidos)

print("\nResumo dos 3 meses:")
print(f"  Pedidos ................... {len(pedidos)}")
print(f"  Vendas .................... R$ {total_vendas:,.2f}")
print(f"  Km rodados ................ {total_km:,.0f} km")
print(f"  Gasto com diesel .......... R$ {total_comb:,.2f}")
print(f"  Ocupação média do furgão .. {ocupacao_media:.0f}%")
print("\nPronto! Os arquivos estão na pasta 'dados'.")
