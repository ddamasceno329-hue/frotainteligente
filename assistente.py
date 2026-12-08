"""
FrotaInteligente · Dia 9: página "Assistente" do app.

Um chat para o motorista perguntar sobre a própria semana ("qual minha próxima entrega?").
A agenda vem das rotas (Dia 6) e da escala (Dia 7); quem escreve a resposta é o Claude.

A chave da API NUNCA fica no código: ela é lida dos "Secrets" do Streamlit
(ANTHROPIC_API_KEY). Sem chave, a página funciona em modo demonstração,
com respostas prontas por palavra-chave.
"""

from pathlib import Path

import anthropic
import pandas as pd
import streamlit as st

from assistente_dados import (agenda_do_furgao, data_do_dia, resposta_demo, texto_da_agenda)
from planejamento import DIAS, escalar_tudo, planejar_retornos
from roteirizacao import roteirizar

PASTA_APP = Path(__file__).parent
PASTA_DADOS = PASTA_APP / "dados" if (PASTA_APP / "dados").exists() else PASTA_APP

MODELO = "claude-opus-5-5"
QUINZENAIS_KM = 380  # o mesmo padrão da página Escala

INSTRUCOES = """Você é o assistente dos motoristas da Bom Faro Rações, uma fábrica de rações \
em Contagem (MG). Quem conversa com você é o motorista descrito na agenda abaixo.

Como responder:
- Português do Brasil, simples e direto, como numa conversa de WhatsApp. Respostas curtas: \
o motorista lê no celular, parado.
- Use só a agenda abaixo. Se a resposta não estiver nela (trânsito, clima, endereço exato, \
telefone de cliente), diga que não sabe e sugira falar com a logística da fábrica.
- "Agora" é o dia e a hora informados no início da conversa. Os horários da agenda são \
estimativas: diga "por volta de".
- Se o motorista disser que está dirigindo, peça para ele parar em local seguro antes de ler.
- Os dados são fictícios (projeto de estudo), mas responda como se fossem reais.

AGENDA DA SEMANA
{agenda}"""


@st.cache_data
def carregar_dados():
    return {t: pd.read_csv(PASTA_DADOS / f"{t}.csv")
            for t in ["pedidos", "clientes", "veiculos", "fornecedores", "motoristas"]}


@st.cache_data
def planejar():
    d = carregar_dados()
    distancia = d["clientes"].groupby("regiao")["distancia_base_km"].min()
    quinzenais = tuple(distancia[distancia >= QUINZENAIS_KM].sort_values(ascending=False).index)
    rotas, paradas = roteirizar(d["pedidos"], d["clientes"], quinzenais)
    rotas = planejar_retornos(rotas, paradas, d["fornecedores"])
    return escalar_tudo(rotas, d["veiculos"]), paradas


def ler_chave():
    """A chave vem dos Secrets do Streamlit. Sem chave → modo demonstração.

    Devolve (chave, motivo). O motivo explica por que não achou a chave,
    mostrando só os NOMES dos Secrets, nunca os valores.
    """
    erro_de_formato = ("O texto dos Secrets está com erro de formato. Use uma linha assim: "
                       'ANTHROPIC_API_KEY = "sk-ant-..." (com aspas retas).')
    try:
        nomes = list(st.secrets.keys())
    except Exception as erro:
        if "pars" in str(erro).lower():  # "Error parsing secrets file"
            return None, erro_de_formato
        return None, "Nenhum Secret foi encontrado neste app."
    for nome in nomes:  # aceita o nome com letras maiúsculas ou minúsculas
        if str(nome).strip().upper() == "ANTHROPIC_API_KEY":
            valor = st.secrets[nome]
            if isinstance(valor, str) and valor.strip():
                return valor.strip(), None
            return None, "O Secret ANTHROPIC_API_KEY existe, mas está vazio."
    if not nomes:
        return None, "Nenhum Secret foi encontrado neste app."
    return None, ("Não achei ANTHROPIC_API_KEY. Nomes encontrados nos Secrets: "
                  + ", ".join(str(n) for n in nomes))


def responder_com_claude(chave, sistema, historico):
    """Manda a conversa para o Claude e mostra a resposta enquanto ela chega."""
    cliente = anthropic.Anthropic(api_key=chave)
    final = {}

    def pedacos():
        with cliente.beta.messages.stream(
            model=MODELO,
            max_tokens=4000,
            system=sistema,
            messages=historico,
            output_config={"effort": "low"},       # conversa simples: resposta rápida e barata
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",                   # se o modelo recusar, outro modelo tenta
        ) as stream:
            yield from stream.text_stream
            final["msg"] = stream.get_final_message()

    try:
        texto = st.write_stream(pedacos())
    except anthropic.AuthenticationError:
        return "⚠️ A chave da API não foi aceita. Confira o valor em Settings → Secrets."
    except anthropic.RateLimitError:
        return "⚠️ Muitas perguntas seguidas. Espere um minuto e tente de novo."
    except anthropic.APIConnectionError:
        return "⚠️ Sem conexão com o Claude agora. Tente de novo em instantes."
    except anthropic.APIStatusError as erro:
        return f"⚠️ O Claude respondeu com erro ({erro.status_code}). Tente de novo."
    if final.get("msg") is not None and final["msg"].stop_reason == "refusal":
        return "Não consigo responder isso. Pergunte sobre suas entregas, rotas ou a escala."
    return texto if isinstance(texto, str) else "".join(texto)


# ---------------------------------------------------------------------------
# Barra lateral: quem é o motorista e "que horas são"
# ---------------------------------------------------------------------------
d = carregar_dados()
escala, paradas = planejar()
motoristas = d["motoristas"].merge(d["veiculos"], on="veiculo_id")

nome = st.sidebar.selectbox("Motorista", motoristas["nome_x"])
m = motoristas[motoristas["nome_x"] == nome].iloc[0]
semanas = sorted(escala["semana"].unique())
semana = st.sidebar.selectbox("Semana", semanas, format_func=lambda s: f"Semana {s} "
                              f"({data_do_dia(s, 0):%d/%m})")
dia = st.sidebar.selectbox("Hoje é", range(len(DIAS)),
                           format_func=lambda i: f"{DIAS[i]} {data_do_dia(semana, i):%d/%m}")
hora = st.sidebar.slider("Agora são", 6, 20, 7, format="%dh")
st.sidebar.divider()

chave, motivo = ler_chave()
if chave:
    st.sidebar.success("IA ligada (Claude)")
else:
    st.sidebar.info("Modo demonstração: sem chave da API, respostas prontas.")
    st.sidebar.caption(motivo)
st.sidebar.caption("Dados fictícios · projeto de estudo FrotaInteligente")

rotas, entregas = agenda_do_furgao(escala, paradas, m["veiculo_id"], semana)
agenda = texto_da_agenda(nome, m["nome_y"], int(m["capacidade_kg"]), semana, rotas, entregas)

# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------
st.title("Assistente do motorista")
st.caption(f"{nome} · Furgão {m['nome_y']} · {DIAS[dia]} {data_do_dia(semana, dia):%d/%m}, "
           f"{hora}h. Pergunte sobre suas entregas, rotas, pernoites e coletas na volta.")

# Trocar de motorista ou de semana começa uma conversa nova
conversa = f"{nome}-{semana}"
if st.session_state.get("conversa") != conversa:
    st.session_state.conversa = conversa
    st.session_state.mensagens = []

if not st.session_state.mensagens:
    st.markdown("**Sugestões:** qual minha próxima entrega? · o que tenho amanhã? · "
                "vou dormir fora? · tenho coleta na volta? · como é minha semana?")

for msg in st.session_state.mensagens:
    with st.chat_message(msg["role"]):
        st.markdown(msg["texto"])

pergunta = st.chat_input("Escreva sua pergunta")
if pergunta:
    st.session_state.mensagens.append({"role": "user", "texto": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    with st.chat_message("assistant"):
        if chave:
            # O "agora" vai junto com cada pergunta, porque o motorista pode mudar a hora
            agora = f"[Agora: {DIAS[dia]} {data_do_dia(semana, dia):%d/%m}, {hora}h00]\n"
            historico = [{"role": msg["role"],
                          "content": (agora if i == len(st.session_state.mensagens) - 1 else "")
                          + msg["texto"]}
                         for i, msg in enumerate(st.session_state.mensagens)]
            resposta = responder_com_claude(chave, INSTRUCOES.format(agenda=agenda), historico)
            if resposta.startswith("⚠️") or resposta.startswith("Não consigo"):
                st.markdown(resposta)
        else:
            resposta = resposta_demo(pergunta, semana, dia, hora, rotas, entregas)
            st.markdown(resposta)
    st.session_state.mensagens.append({"role": "assistant", "texto": resposta})

with st.expander("O que o assistente sabe (a agenda que ele lê)"):
    st.code(agenda, language=None)
    st.caption("A IA recebe só este texto e a conversa. A chave da API fica nos Secrets do "
               "Streamlit, nunca no código.")
