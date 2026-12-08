"""
FrotaInteligente · Dia 8: gerador de um histórico FICTÍCIO de 2 anos de entregas.

Por que outro gerador? No gerar_dados.py (Dias 1 a 7), o status de cada entrega é sorteado
e o número de pedidos por dia também: não há padrão para um modelo aprender.
Este histórico tem padrões realistas PLANTADOS de propósito, para treinar os modelos do Dia 8:

Atraso fica mais provável com:
- distância maior          - chuva (mais comum de novembro a março)
- sábado                   - o furgão Verde, o mais velho (2018)
- carga mais pesada        - mais pedidos para o mesmo furgão no mesmo dia

Demanda (pedidos por dia):
- cresce 10% ao ano (o Sul de Minas, 25% ao ano)
- tem pico no fim do ano (dezembro) e vale em junho
- sábado tem meio período; domingo não tem entrega

Os dados dos Dias 1 a 7 (pasta dados/) não mudam.

Para rodar:
    python gerar_historico.py
Gera dados/historico_entregas.csv
"""

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

PASTA = Path(__file__).parent / "dados"
random.seed(2026)

INICIO = date(2024, 12, 2)   # uma segunda-feira
FIM = date(2026, 11, 28)     # o mesmo último dia dos dados do projeto
PEDIDOS_POR_DIA = 5.5        # média no começo do histórico


def ler(nome):
    with open(PASTA / f"{nome}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


clientes = ler("clientes")
produtos = ler("produtos")
veiculos = ler("veiculos")


def chance_de_atraso(distancia, chuva, sabado, furgao, peso, pedidos_do_furgao):
    """Regra escondida que o modelo vai tentar descobrir (uma curva logística)."""
    pontos = (-3.9 +0.0035 * distancia + 0.9 * chuva + 0.5 * sabado
              + 0.7 * (furgao == "Verde") + 0.0007 * peso + 0.3 * (pedidos_do_furgao - 1))
    return 1 / (1 + math.exp(-pontos))


linhas = []
dia = INICIO
while dia <= FIM:
    if dia.weekday() == 6:  # domingo
        dia += timedelta(days=1)
        continue
    anos = (dia - INICIO).days / 365
    estacao = 1 + 0.20 * math.cos(2 * math.pi * (dia.timetuple().tm_yday - 355) / 365)
    mes_chuvoso = dia.month in (11, 12, 1, 2, 3)
    chuva = random.random() < (0.45 if mes_chuvoso else 0.10)
    sabado = dia.weekday() == 5

    # quantos pedidos cada cliente faz hoje (o Sul de Minas cresce mais rápido)
    pedidos_do_dia = []
    for c in clientes:
        crescimento = (1.25 if c["regiao"] == "Sul de Minas" else 1.10) ** anos
        media = PEDIDOS_POR_DIA / len(clientes) * crescimento * estacao * (0.5 if sabado else 1)
        if random.random() < media:
            pedidos_do_dia.append(c)

    # cada pedido vai num furgão sorteado (o jeito de hoje)
    por_furgao = {v["veiculo_id"]: [] for v in veiculos}
    for c in pedidos_do_dia:
        por_furgao[random.choice(veiculos)["veiculo_id"]].append(c)

    for v in veiculos:
        da_vez = por_furgao[v["veiculo_id"]]
        for c in da_vez:
            produto = random.choice(produtos)
            peso = random.randint(5, 40) * float(produto["peso_saco_kg"])
            distancia = float(c["distancia_base_km"])
            p = chance_de_atraso(distancia, chuva, sabado, v["nome"], peso, len(da_vez))
            linhas.append({
                "data": dia.isoformat(),
                "dia_semana": ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"][dia.weekday()],
                "cliente_id": c["cliente_id"], "cidade": c["cidade"], "regiao": c["regiao"],
                "distancia_km": distancia, "peso_kg": peso,
                "veiculo_id": v["veiculo_id"], "furgao": v["nome"],
                "pedidos_do_furgao_no_dia": len(da_vez),
                "chuva": "sim" if chuva else "não",
                "atrasou": int(random.random() < p),
            })
    dia += timedelta(days=1)

with open(PASTA / "historico_entregas.csv", "w", newline="", encoding="utf-8") as f:
    escritor = csv.DictWriter(f, fieldnames=list(linhas[0]))
    escritor.writeheader()
    escritor.writerows(linhas)

atrasos = sum(l["atrasou"] for l in linhas) / len(linhas)
print(f"historico_entregas.csv: {len(linhas)} entregas, {atrasos:.1%} com atraso")
