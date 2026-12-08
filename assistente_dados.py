"""
FrotaInteligente · Dia 9: os dados que o assistente usa para responder o motorista.

Este arquivo não fala com a IA: só monta a agenda da semana de um furgão
(rotas do Dia 6 + escala do Dia 7) e escreve essa agenda em texto.
A página assistente.py manda esse texto para o Claude junto com a pergunta.
Sem chave da API, o modo demonstração responde com as regras simples daqui.
"""

import unicodedata
from datetime import date

import pandas as pd

from planejamento import DIAS, JORNADA_H
from roteirizacao import (CARGA_H, DESCARGA_H, FABRICA, km_estrada, horas_trecho)

ANO = 2026
SAIDA_H = 7  # os furgões saem às 7h (o mesmo do Rastreamento)


def data_do_dia(semana, dia):
    """Semana ISO + índice do dia (0 = segunda) → data de verdade."""
    return date.fromisocalendar(ANO, int(semana), int(dia) + 1)


def hora_texto(horas):
    h = int(horas)
    m = int(round((horas - h) * 60))
    if m == 60:
        h, m = h + 1, 0
    return f"{h:02d}h{m:02d}"


def agenda_do_furgao(escala, paradas, veiculo_id, semana):
    """Todas as paradas do furgão na semana, com dia e hora estimados de chegada.

    A conta é a mesma da roteirização: carrega na fábrica (30 min), anda a 60 km/h
    mais o trânsito de cada trecho, e descarrega 30 min em cada cliente.
    Depois de 10 h de trabalho, o motorista pernoita e continua no dia seguinte.
    """
    rotas = escala[(escala["veiculo_id"] == veiculo_id) & (escala["semana"] == semana)]
    rotas = rotas.sort_values(["inicio", "dias"], ascending=[True, False])
    usado = [0.0] * len(DIAS)  # horas já ocupadas em cada dia (duas rotas no mesmo dia)
    linhas, resumo = [], []
    for r in rotas.itertuples():
        inicio = int(r.inicio)
        comeco = usado[inicio]       # horas já usadas no dia por outra rota (o furgão chega e sai de novo)
        t = comeco + CARGA_H         # horas desde as 07h do primeiro dia
        anterior = (FABRICA, "Contagem")
        da_rota = paradas[paradas["rota"] == r.rota].sort_values("ordem")
        for p in da_rota.itertuples():
            ponto = (p.lat, p.lon)
            t += horas_trecho(km_estrada(anterior[0], ponto), anterior[1] == p.cidade)
            dia = inicio + int(t // JORNADA_H)
            linhas.append({
                "rota": r.rota, "regiao": r.regiao, "dia": dia,
                "hora": SAIDA_H + t % JORNADA_H, "cliente": p.nome, "cidade": p.cidade,
                "peso_kg": int(p.peso_kg), "pedidos": int(p.pedidos),
            })
            t += DESCARGA_H
            anterior = (ponto, p.cidade)
        fim_t = comeco + r.horas  # quando o furgão chega de volta à fábrica
        if r.dias == 1:
            usado[inicio] += r.horas                            # a próxima rota do dia sai depois
        else:
            usado[int(r.fim)] = r.horas - JORNADA_H * (r.dias - 1)  # sobra do último dia
        resumo.append({
            "rota": r.rota, "regiao": r.regiao, "inicio": inicio, "fim": int(r.fim),
            "hora_saida": SAIDA_H + comeco,
            "dia_volta": int(r.fim),
            "hora_volta": SAIDA_H + (fim_t - JORNADA_H * (int(r.fim) - inicio)),
            "dias": int(r.dias), "pernoites": int(r.pernoites), "km": round(r.km),
            "horas": r.horas, "carga_kg": int(r.carga_kg), "paradas": int(r.paradas),
            "fornecedor": r.fornecedor if r.com_retorno else None,
            "cidade_fornecedor": r.cidade_fornecedor if r.com_retorno else None,
            "insumo": r.insumo if r.com_retorno else None,
            "carga_retorno_kg": int(r.carga_retorno_kg),
        })
    return pd.DataFrame(resumo), pd.DataFrame(linhas)


def texto_da_agenda(motorista, furgao, capacidade, semana, rotas, entregas):
    """A agenda em texto simples: é isso que o Claude lê para responder."""
    seg = data_do_dia(semana, 0)
    partes = [f"Motorista: {motorista} · Furgão {furgao} (leva até {capacidade} kg) · "
              f"Semana {semana} (começa na segunda {seg:%d/%m/%Y})",
              "A fábrica fica em Contagem (MG). O dia de trabalho começa às 07h00 e vai até "
              "no máximo 10 h de trabalho; depois disso o motorista pernoita na estrada. "
              "Quando uma rota termina cedo, o furgão pode sair para outra rota no mesmo dia. "
              "Horários são estimativas (60 km/h + trânsito, 30 min por descarga)."]
    if rotas.empty:
        partes.append("Nesta semana o furgão não tem rotas escaladas (folga ou reserva).")
        return "\n".join(partes)
    for r in rotas.itertuples():
        dias = (f"{DIAS[r.inicio]} {data_do_dia(semana, r.inicio):%d/%m}" if r.dias == 1 else
                f"{DIAS[r.inicio]} {data_do_dia(semana, r.inicio):%d/%m} a "
                f"{DIAS[r.fim]} {data_do_dia(semana, r.fim):%d/%m}")
        partes.append(
            f"\nROTA {r.rota} · {r.regiao} · {dias} · {r.dias} dia(s), {r.pernoites} pernoite(s) · "
            f"{r.km} km · {r.horas:.1f} h de trabalho · {r.carga_kg} kg em {r.paradas} parada(s)")
        partes.append(f"  Sai da fábrica: {DIAS[r.inicio]} {data_do_dia(semana, r.inicio):%d/%m} "
                      f"às {hora_texto(r.hora_saida)} · volta à fábrica: {DIAS[r.dia_volta]} "
                      f"{data_do_dia(semana, r.dia_volta):%d/%m} por volta das "
                      f"{hora_texto(r.hora_volta)}")
        for e in entregas[entregas["rota"] == r.rota].itertuples():
            partes.append(f"  - {DIAS[e.dia]} {data_do_dia(semana, e.dia):%d/%m} por volta das "
                          f"{hora_texto(e.hora)}: {e.cliente} ({e.cidade}), {e.peso_kg} kg, "
                          f"{e.pedidos} pedido(s)")
        if pd.notna(r.fornecedor):
            partes.append(f"  Na volta: passar em {r.fornecedor} ({r.cidade_fornecedor}) e trazer "
                          f"{r.carga_retorno_kg} kg de {r.insumo} para a fábrica.")
        else:
            partes.append("  Na volta: sem coleta, volta direto para a fábrica.")
    return "\n".join(partes)


# ---------------------------------------------------------------------------
# Modo demonstração: respostas por palavra-chave, sem IA
# ---------------------------------------------------------------------------
def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower())
                   if unicodedata.category(c) != "Mn")


def _linha(e, semana):
    return (f"**{DIAS[e.dia]} {data_do_dia(semana, e.dia):%d/%m}, ~{hora_texto(e.hora)}** · "
            f"{e.cliente} ({e.cidade}) · {e.peso_kg} kg")


def resposta_demo(pergunta, semana, dia, hora, rotas, entregas):
    """Responde as perguntas mais comuns olhando direto a agenda."""
    p = _sem_acento(pergunta)
    if entregas.empty:
        return "Você não tem entregas escaladas nesta semana."
    agora = dia * 24 + hora
    futuras = entregas[entregas["dia"] * 24 + entregas["hora"] >= agora]

    if any(k in p for k in ["proxima", "agora", "onde vou", "para onde"]):
        if futuras.empty:
            return "Você já fez todas as entregas da semana. Bom descanso!"
        e = next(futuras.itertuples())
        return "Sua próxima entrega:\n\n" + _linha(e, semana)

    if "amanha" in p or "hoje" in p:
        alvo = dia + 1 if "amanha" in p else dia
        if alvo >= len(DIAS):
            return "Amanhã é domingo: sem entregas."
        do_dia = entregas[entregas["dia"] == alvo]
        quando = "Amanhã" if "amanha" in p else "Hoje"
        if do_dia.empty:
            return f"{quando} ({DIAS[alvo]}) você não tem entregas."
        return f"{quando} ({DIAS[alvo]}) são {len(do_dia)} entrega(s):\n\n" + \
            "\n".join(f"- {_linha(e, semana)}" for e in do_dia.itertuples())

    if any(k in p for k in ["dormir", "pernoite", "hotel", "volto", "chego"]):
        r = rotas[rotas["fim"] >= dia].head(1)
        if r.empty:
            return "Não há mais rotas nesta semana."
        r = r.iloc[0]
        if r["pernoites"] == 0:
            return f"A rota de {r['regiao']} é de um dia só: você dorme em casa."
        return (f"A rota de {r['regiao']} tem {r['pernoites']} pernoite(s): sai {DIAS[r['inicio']]} "
                f"e volta para a fábrica {DIAS[r['fim']]}.")

    if any(k in p for k in ["volta", "retorno", "fornecedor", "coleta", "trazer", "buscar"]):
        com = rotas[rotas["fornecedor"].notna()]
        if com.empty:
            return "Nesta semana você volta vazio em todas as rotas."
        return "Coletas na volta:\n\n" + "\n".join(
            f"- Rota {r.regiao}: {r.fornecedor} ({r.cidade_fornecedor}), "
            f"{r.carga_retorno_kg} kg de {r.insumo}" for r in com.itertuples())

    if any(k in p for k in ["semana", "agenda", "rotas", "escala"]):
        return "Sua semana:\n\n" + "\n".join(
            f"- **{DIAS[r.inicio]}{'–' + DIAS[r.fim] if r.dias > 1 else ''}** · {r.regiao} · "
            f"{r.paradas} parada(s), {r.carga_kg} kg, {r.km} km" for r in rotas.itertuples())

    if any(k in p for k in ["peso", "carga", "kg", "quanto levo"]):
        return "Carga de cada rota:\n\n" + "\n".join(
            f"- {r.regiao}: {r.carga_kg} kg" for r in rotas.itertuples())

    return ("No modo demonstração eu entendo poucas perguntas. Tente: *qual minha próxima "
            "entrega?*, *o que tenho amanhã?*, *vou dormir fora?*, *tenho coleta na volta?* "
            "ou *como é minha semana?*")
