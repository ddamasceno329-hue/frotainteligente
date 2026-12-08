"""
FrotaInteligente · app da Bom Faro Rações em Streamlit.

Para rodar no computador:
    streamlit run app.py

Este arquivo só monta o menu de páginas:
- painel.py        → Dia 4: indicadores, mapa e tabelas, com filtros
- rastreamento.py  → Dia 5: furgões andando no mapa ao longo de um dia
- rotas.py         → Dia 6: rotas por região (o cálculo fica em roteirizacao.py)
- escala.py        → Dia 7: escala dos furgões e frete de retorno (cálculo em planejamento.py)
- previsao.py      → Dia 8: previsão de atrasos e demanda (modelos em modelos.py)
- assistente.py    → Dia 9: chat do motorista com IA (agenda em assistente_dados.py)
"""

import streamlit as st

st.set_page_config(page_title="Bom Faro Rações", page_icon="🚚", layout="wide")

pagina = st.navigation([
    st.Page("painel.py", title="Painel", icon="📊", default=True),
    st.Page("rastreamento.py", title="Rastreamento", icon="🛰️"),
    st.Page("rotas.py", title="Rotas", icon="🗺️"),
    st.Page("escala.py", title="Escala", icon="📅"),
    st.Page("previsao.py", title="Previsão", icon="🔮"),
    st.Page("assistente.py", title="Assistente", icon="💬"),
])
pagina.run()
