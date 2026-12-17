import streamlit as st
import yfinance as yf
import numpy as np
import pandas as pd

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def calc_atr(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(layout="wide", page_title="Painel Trader Pro")

if st.query_params.get("acesso") != "liberado":
    senha = st.text_input("Senha de acesso:", type="password")
    if st.button("Entrar"):
        if senha == "trade206":
            st.query_params["acesso"] = "liberado"
            st.rerun()
        else:
            st.error("Senha incorreta.")
    st.stop()
st.markdown("""
<style>
    header[data-testid="stHeader"], footer {display: none !important;}
    .block-container {
        padding-top: 0.6rem !important;
        padding-bottom: 1rem !important;
        padding-left: 0.6rem !important;
        padding-right: 0.6rem !important;
    }
    .stApp {
        background-color: #0e1117;
        color: #f0f2f6;
    }
    /* Força colunas a ficarem lado a lado no celular (não empilha) */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 6px !important;
    }
    [data-testid="column"] {
        min-width: 0 !important;
        flex: 1 1 auto !important;
    }
    /* Textos nítidos em branco */
    label, .stCheckbox label p, [data-testid="stMetricLabel"], .stCaption {
        color: #e6edf3 !important;
        font-weight: 600 !important;
        font-size: 13px !important;
    }
    /* Cards das métricas (Preço, Suporte, Resistência, Vol) */
    div[data-testid="metric-container"] {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 10px;
        padding: 8px 6px !important;
    }
    [data-testid="stMetricValue"] {
        color: #ffffff !important;
        font-size: 16px !important;
        font-weight: 700 !important;
    }
    /* Botões da grade 4x2 */
    div.stButton > button, div.stFormSubmitButton > button {
        background-color: #1c212b;
        color: #ffffff !important;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 0.35rem 0.1rem !important;
        font-size: 13px !important;
        font-weight: 700 !important;
    }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover, div.stButton > button[kind="primary"] {
        background-color: #2962ff !important;
        border-color: #2962ff !important;
        color: #ffffff !important;
    }
    /* Transforma Diário/Semanal/Mensal em botões modernos */
    div[role="radiogroup"] {
        gap: 4px !important;
        background-color: #161b22;
        padding: 4px;
        border-radius: 8px;
        border: 1px solid #30363d;
    }
    div[role="radiogroup"] label {
        background-color: transparent;
        padding: 4px 8px !important;
        border-radius: 6px;
        margin: 0 !important;
    }
    div[role="radiogroup"] label p {
        color: #ffffff !important;
        font-size: 12px !important;
    }
</style>
""", unsafe_allow_html=True)

if "ticker_ativo" not in st.session_state:
    st.session_state.ticker_ativo = "PINE4"

def selecionar_papel(papel: str):
    st.session_state.ticker_ativo = papel

st.markdown("<h3 style='margin:0 0 8px 0; color:#ffffff; font-size:20px;'>📈 Painel Trade Pro</h3>", unsafe_allow_html=True)

# --- WATCHLIST RÁPIDA (GRADE 4x2 TRAVADA NA HORIZONTAL) ---
watchlist = ["PINE4", "ABEV3", "ALPA4", "BBDC4", "WEGE3", "COGN3", "JHSF3", "DIRR3"]

cols_l1 = st.columns(4)
for idx in range(4):
    papel = watchlist[idx]
    tipo = "primary" if st.session_state.ticker_ativo == papel else "secondary"
    cols_l1[idx].button(papel, key=f"wl_{papel}", type=tipo, use_container_width=True, on_click=selecionar_papel, args=(papel,))

cols_l2 = st.columns(4)
for idx in range(4, 8):
    papel = watchlist[idx]
    tipo = "primary" if st.session_state.ticker_ativo == papel else "secondary"
    cols_l2[idx - 4].button(papel, key=f"wl_{papel}", type=tipo, use_container_width=True, on_click=selecionar_papel, args=(papel,))

# --- BUSCA + TEMPO GRÁFICO COMPACTOS ---
with st.form(key="form_ticker", clear_on_submit=False):
    f_col1, f_col2 = st.columns([3, 1.2])
    digitado = f_col1.text_input(
        "Buscar ticker",
        value=st.session_state.ticker_ativo,
        placeholder="🔍 Buscar ticker (ex: PETR4)...",
        label_visibility="collapsed"
    )
    buscar_btn = f_col2.form_submit_button("Buscar", use_container_width=True)

if buscar_btn or (digitado and digitado.upper().strip() != st.session_state.ticker_ativo):
    limpo = (digitado or "").upper().strip().replace(".SA", "")
    if limpo:
        st.session_state.ticker_ativo = limpo

acao = st.session_state.ticker_ativo

# --- CONTROLES PRINCIPAIS ---
tempo = st.radio("Gráfico", ["Diário", "Semanal", "Mensal"], horizontal=True, label_visibility="collapsed")

c_qtd, c_auto = st.columns([1.5, 1.5])
qtd_acao = int(c_qtd.number_input("Qtd. de Ações", min_value=1, value=100, step=50))
auto_att = c_auto.checkbox("Auto-atualizar (60s)", value=False)

# --- FILTROS DE SINAL ---
f1, f2 = st.columns([1, 1])
exigir_vol = f1.checkbox("Exigir Volume > MM21", value=False)
exigir_espaco = f2.checkbox("Exigir espaço até Alvo 1", value=True)
# --- WATCHLIST RÁPIDA (GRADE 4x2 TRAVADA NA HORIZONTAL) ---
watchlist = ["PINE4", "ABEV3", "ALPA4", "BBDC4", "WEGE3", "COGN3", "JHSF3", "DIRR3"]

cols_l1 = st.columns(4)
for idx in range(4):
    papel = watchlist[idx]
    tipo = "primary" if st.session_state.ticker_ativo == papel else "secondary"
    cols_l1[idx].button(papel, key=f"wl_{papel}", type=tipo, use_container_width=True, on_click=selecionar_papel, args=(papel,))

cols_l2 = st.columns(4)
for idx in range(4, 8):
    papel = watchlist[idx]
    tipo = "primary" if st.session_state.ticker_ativo == papel else "secondary"
    cols_l2[idx - 4].button(papel, key=f"wl_{papel}", type=tipo, use_container_width=True, on_click=selecionar_papel, args=(papel,))

# --- BUSCA + TEMPO GRÁFICO COMPACTOS ---
with st.form(key="form_ticker", clear_on_submit=False):
    f_col1, f_col2 = st.columns([3, 1.2])
    digitado = f_col1.text_input(
        "Buscar ticker",
        value=st.session_state.ticker_ativo,
        placeholder="🔍 Buscar ticker (ex: PETR4)...",
        label_visibility="collapsed"
    )
    buscar_btn = f_col2.form_submit_button("Buscar", use_container_width=True)

if buscar_btn or (digitado and digitado.upper().strip() != st.session_state.ticker_ativo):
    limpo = (digitado or "").upper().strip().replace(".SA", "")
    if limpo:
        st.session_state.ticker_ativo = limpo

acao = st.session_state.ticker_ativo

# --- CONTROLES PRINCIPAIS ---
tempo = st.radio("Gráfico", ["Diário", "Semanal", "Mensal"], horizontal=True, label_visibility="collapsed")

c_qtd, c_auto = st.columns([1.5, 1.5])
qtd_acao = int(c_qtd.number_input("Qtd. de Ações", min_value=1, value=100, step=50))
auto_att = c_auto.checkbox("Auto-atualizar (60s)", value=False)

# --- FILTROS DE SINAL ---
f1, f2 = st.columns([1, 1])
exigir_vol = f1.checkbox("Exigir Volume > MM21", value=False)
exigir_espaco = f2.checkbox("Exigir espaço até Alvo 1", value=True)

intervalo, periodo = {
    "Diário": ("1d", "2y"),
    "Semanal": ("1wk", "10y"),
    "Mensal": ("1mo", "max")
}[tempo]
# --- RASTREADOR AUTOMÁTICO (COMPRA E VENDA) ---
with st.expander("🔍 Rastreador de Sinais (Compra e Venda)", expanded=False):
    st.caption("Varre uma lista de ações da B3 usando exatamente os filtros marcados acima e o tempo gráfico selecionado.")
    if st.button("🚀 Escanear Mercado Agora", use_container_width=True):
        lista_vip = {"PINE4", "BBDC4", "JHSF3", "BBAS3"}
        lista_scan = [
            "PINE4", "ABEV3", "ALPA4", "BBDC4", "WEGE3", "COGN3", "JHSF3", "DIRR3",
            "BBAS3", "PETR4", "VALE3", "ITUB4", "PRIO3", "RENT3", "SUZB3", "B3SA3",
            "MGLU3", "LREN3", "EQTL3", "SBSP3", "ELET3", "GGBR4", "CSNA3", "RAIL3",
            "ITSA4", "BBSE3", "BPAC11", "SANB11", "CXSE3", "BRSR6", "EMBR3", "VBBR3",
            "UGPA3", "CSAN3", "RAIZ4", "BRAV3", "RECV3", "PETR3", "USIM5", "GOAU4",
            "CMIN3", "KLBN11", "CPFE3", "EGIE3", "CMIG4", "TAEE11", "ENGI11", "ENEV3",
            "CYRE3", "MRVE3", "EZTC3", "CURY3", "TEND3", "RDOR3", "HAPV3", "FLRY3",
            "RADL3", "HYPE3", "VIVA3", "ASAI3", "CRFB3", "MULT3", "IGTI11", "TIMS3", "VIVT3"
        ]
        compras, vendas = [], []
        barra = st.progress(0, text="Analisando ações...")
        for i, tk in enumerate(lista_scan):
            barra.progress((i + 1) / len(lista_scan), text=f"Analisando {tk} ({i+1}/{len(lista_scan)})...")
            try:
                d = yf.download(tk + ".SA", period=periodo, interval=intervalo, multi_level_index=False, progress=False)
                d = d[d["Volume"] > 0].dropna()
                if len(d) < 55:
                    continue
                giro_medio = float((d["Close"] * d["Volume"]).iloc[-21:-1].mean())
                if tk not in lista_vip and giro_medio < 15_000_000:
                    continue
                for n in (9, 21, 50):
                    d[f"MM{n}"] = d["Close"].rolling(n).mean()
                d["RSI"] = calc_rsi(d["Close"], 14)
                d["ATR"] = calc_atr(d["High"], d["Low"], d["Close"], 14)
                ult = d.iloc[-1]
                p_atual = float(ult["Close"])
                p_fech = float(d["Close"].iloc[-2])
                s_21 = float(d["Low"].iloc[-21:-1].min())
                r_21 = float(d["High"].iloc[-21:-1].max())
                v_med = float(d["Volume"].iloc[-21:-1].mean())
                v_rat = float(ult["Volume"]) / v_med if v_med > 0 else 0.0
                rsi_v = float(ult["RSI"])
                atr_v = float(ult["ATR"])

                if ult["MM9"] > ult["MM21"] > ult["MM50"] and rsi_v < 70 and p_atual > ult["MM21"]:
                    risco = min(max(atr_v * 1.5, p_atual - s_21), p_atual * 0.06)
                    a1 = p_fech + risco
                    if (not exigir_vol or v_rat >= 1.0) and (not exigir_espaco or a1 <= r_21):
                        compras.append((tk, p_fech, p_fech - risco, a1))

                elif ult["MM9"] < ult["MM21"] < ult["MM50"] and rsi_v > 30 and p_atual < ult["MM21"]:
                    risco = min(max(atr_v * 1.5, r_21 - p_atual), p_atual * 0.06)
                    a1 = p_fech - risco
                    if (not exigir_vol or v_rat >= 1.0) and (not exigir_espaco or a1 >= s_21):
                        vendas.append((tk, p_fech, p_fech + risco, a1))
            except Exception:
                continue
        barra.empty()

        c_comp, c_vend = st.columns(2)
        with c_comp:
            st.markdown("### 🟢 Sinais de COMPRA")
            if not compras:
                st.caption("Nenhuma ação com compra ativada nos filtros atuais.")
            for tk, ent, stp, a1 in compras:
                st.button(
                    f"🟢 {tk} | Ent: R$ {ent:.2f} | Stop: R$ {stp:.2f} | Alvo 1: R$ {a1:.2f}",
                    key=f"scan_c_{tk}",
                    use_container_width=True,
                    on_click=selecionar_papel,
                    args=(tk,)
                )
        with c_vend:
            st.markdown("### 🔴 Sinais de VENDA")
            if not vendas:
                st.caption("Nenhuma ação com venda ativada nos filtros atuais.")
            for tk, ent, stp, a1 in vendas:
                st.button(
                    f"🔴 {tk} | Ent: R$ {ent:.2f} | Stop: R$ {stp:.2f} | Alvo 1: R$ {a1:.2f}",
                    key=f"scan_v_{tk}",
                    use_container_width=True,
                    on_click=selecionar_papel,
                    args=(tk,)
                )

@st.fragment(run_every=60 if auto_att else None)
def render_painel(
    ticker: str,
    interval_str: str,
    period_str: str,
    tf_label: str,
    qtd_acoes: int,
    filtro_vol: bool,
    filtro_espaco: bool,
):
    df = yf.download(
        ticker + ".SA",
        period=period_str,
        interval=interval_str,
        multi_level_index=False,
        progress=False,
    )
    df = df[df["Volume"] > 0].dropna()

    if len(df) < 55:
        st.error(f"Não achei dados suficientes para '{ticker}'. Confira se o código existe na B3.")
        return

    for n in (9, 21, 50):
        df[f"MM{n}"] = df["Close"].rolling(n).mean()
    df["RSI"] = calc_rsi(df["Close"], 14)
    df["ATR"] = calc_atr(df["High"], df["Low"], df["Close"], 14)
    df["VOL_MA21"] = df["Volume"].rolling(21).mean()
    h = df.iloc[-1]
    preco = float(h["Close"])
    preco_fechado = float(df["Close"].iloc[-2])
    sup = float(df["Low"].iloc[-21:-1].min())
    res = float(df["High"].iloc[-21:-1].max())
    vol_medio = float(df["Volume"].iloc[-21:-1].mean())
    vol_ratio = float(h["Volume"] / vol_medio) if vol_medio > 0 else 0.0
    rsi = float(h["RSI"])
    atr = float(h["ATR"])

    alta = h["MM9"] > h["MM21"] > h["MM50"]
    baixa = h["MM9"] < h["MM21"] < h["MM50"]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Preço", f"R$ {preco:.2f}")
    m2.metric("Suporte (21p)", f"R$ {sup:.2f}")
    m3.metric("Resistência (21p)", f"R$ {res:.2f}")
    m4.metric("Volume x Média", f"{vol_ratio:.1f}x")

    sinal = "AGUARDAR"
    motivo_bloqueio = ""
    entrada = stop = alvo1 = alvo2 = alvo3 = risco_unit = 0.0

    if alta and rsi < 70 and preco > h["MM21"]:
        entrada = preco_fechado
        risco_unit = min(max(atr * 1.5, preco - sup), preco * 0.06)
        stop = entrada - risco_unit
        alvo1 = entrada + risco_unit * 1.0
        alvo2 = entrada + risco_unit * 2.0
        alvo3 = entrada + risco_unit * 2.618

        if filtro_vol and vol_ratio < 1.0:
            motivo_bloqueio = "Tendência de alta, mas aguardando volume acima da média (MM21)."
        elif filtro_espaco and alvo1 > res:
            motivo_bloqueio = f"Tendência de alta, mas Alvo 1 (R$ {alvo1:.2f}) bate antes na Resistência (R$ {res:.2f})."
        else:
            sinal = "COMPRA"

    elif baixa and rsi > 30 and preco < h["MM21"]:
        entrada = preco_fechado
        risco_unit = min(max(atr * 1.5, res - preco), preco * 0.06)
        stop = entrada + risco_unit
        alvo1 = entrada - risco_unit * 1.0
        alvo2 = entrada - risco_unit * 2.0
        alvo3 = entrada - risco_unit * 2.618

        if filtro_vol and vol_ratio < 1.0:
            motivo_bloqueio = "Tendência de baixa, mas aguardando volume acima da média (MM21)."
        elif filtro_espaco and alvo1 < sup:
            motivo_bloqueio = f"Tendência de baixa, mas Alvo 1 (R$ {alvo1:.2f}) bate antes no Suporte (R$ {sup:.2f})."
        else:
            sinal = "VENDA"

    g = df.tail(70)
    x_ini = g.index[0]
    x_fim = g.index[-1]

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.78, 0.22]
    )

    fig.add_trace(go.Candlestick(
        x=g.index,
        open=g["Open"],
        high=g["High"],
        low=g["Low"],
        close=g["Close"],
        name=ticker,
        increasing_line_color="#26a69a",
        increasing_fillcolor="#26a69a",
        decreasing_line_color="#ef5350",
        decreasing_fillcolor="#ef5350",
        showlegend=False
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=g.index, y=g["MM9"],
        mode="lines", name="MM9",
        line=dict(color="#29b6f6", width=1.4)
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=g.index, y=g["MM21"],
        mode="lines", name="MM21",
        line=dict(color="#ffca28", width=1.6)
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=g.index, y=g["MM50"],
        mode="lines", name="MM50",
        line=dict(color="#ab47bc", width=1.8)
    ), row=1, col=1)

    fig.add_shape(
        type="line", x0=x_ini, x1=x_fim, y0=sup, y1=sup,
        line=dict(color="#26a69a", width=1.4, dash="dash"),
        row=1, col=1
    )
    fig.add_shape(
        type="line", x0=x_ini, x1=x_fim, y0=res, y1=res,
        line=dict(color="#ef5350", width=1.4, dash="dash"),
        row=1, col=1
    )

    fig.add_annotation(
        x=x_fim, y=sup, text=f"Sup {sup:.2f}",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(color="#26a69a", size=10), row=1, col=1
    )
    fig.add_annotation(
        x=x_fim, y=res, text=f"Res {res:.2f}",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(color="#ef5350", size=10), row=1, col=1
    )

    cores_vol = []
    for c, o, v, vm in zip(g["Close"], g["Open"], g["Volume"], g["VOL_MA21"]):
        acima_media = vm is not None and v >= vm
        if c >= o:
            cores_vol.append("rgba(38, 166, 154, 0.85)" if acima_media else "rgba(38, 166, 154, 0.35)")
        else:
            cores_vol.append("rgba(239, 83, 80, 0.85)" if acima_media else "rgba(239, 83, 80, 0.35)")

    fig.add_trace(go.Bar(
        x=g.index, y=g["Volume"],
        marker_color=cores_vol,
        name="Volume",
        showlegend=False
    ), row=2, col=1)

    fig.add_trace(go.Scatter(
        x=g.index, y=g["VOL_MA21"],
        mode="lines", name="Média Vol (21)",
        line=dict(color="#ffffff", width=1.6)
    ), row=2, col=1)

    fig.update_layout(
        height=550,
        plot_bgcolor="#131722",
        paper_bgcolor="#131722",
        font=dict(color="#ffffff", size=13),
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
        margin=dict(l=5, r=45, t=25, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0)
    )
    fig.update_xaxes(
        showgrid=True, gridcolor="#1e222d", zeroline=False, fixedrange=True,
        rangebreaks=[dict(bounds=["sat", "mon"])] if interval_str == "1d" else []
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#1e222d", zeroline=False, side="right", fixedrange=True
    )
    @st.dialog(f"Gráfico Completo — {ticker} ({tf_label})", width="large")
    def abrir_tela_cheia():
        fig_cheia = go.Figure(fig)
        fig_cheia.update_layout(height=600, dragmode="pan", margin=dict(l=5, r=45, t=20, b=20))
        st.plotly_chart(fig_cheia, use_container_width=True, config={"displayModeBar": True, "scrollZoom": True})

    col_vazio, col_btn_cheia = st.columns([3, 1.4])
    with col_btn_cheia:
        if st.button("⛶ Tela Cheia", use_container_width=True):
            abrir_tela_cheia()

    # Mantém o gráfico principal FIXO para não travar a rolagem da tela no celular
    st.plotly_chart(fig, use_container_width=True, config={"staticPlot": True})
       # --- BLOCO DE ANÁLISE ABAIXO DO GRÁFICO ---
    st.subheader(f"Análise ({tf_label})")

    tendencia_txt = "ALTA 📈" if alta else ("BAIXA 📉" if baixa else "LATERAL / INDEFINIDA ⚖️")
    dist_sup = ((preco - sup) / sup) * 100
    dist_res = ((res - preco) / preco) * 100

    col_esq, col_dir = st.columns(2)

    with col_esq:
        st.markdown(f"**{ticker}** está em tendência de **{tendencia_txt}**")
        st.write(f"• **Suporte:** R$ {sup:.2f} (preço {dist_sup:.1f}% acima)")
        st.write(f"• **Resistência:** R$ {res:.2f} (preço {dist_res:.1f}% abaixo)")
        st.write(f"• **Volume:** {vol_ratio:.1f}x da média de 21 períodos")
        st.write(f"• **RSI (14):** {rsi:.0f}")

    with col_dir:
        if sinal in ("COMPRA", "VENDA") and entrada > 0 and risco_unit > 0:
            pct_stop = abs(stop - entrada) / entrada * 100
            pct_a1 = abs(alvo1 - entrada) / entrada * 100
            pct_a2 = abs(alvo2 - entrada) / entrada * 100
            pct_a3 = abs(alvo3 - entrada) / entrada * 100
            rr_real = abs(alvo3 - entrada) / risco_unit

            capital_total = qtd_acoes * entrada
            perda_estimada = qtd_acoes * risco_unit
            parcial1 = max(1, int(qtd_acoes * 0.5)) if qtd_acoes >= 2 else qtd_acoes
            parcial2 = int(qtd_acoes * 0.3)
            parcial3 = max(0, qtd_acoes - parcial1 - parcial2)

            cabecalho = "🟢 **COMPRA**" if sinal == "COMPRA" else "🔴 **VENDA**"
            box_fn = st.success if sinal == "COMPRA" else st.error

            box_fn(f"""
{cabecalho}

**Entrada:** R$ {entrada:.2f}  
**Stop:** R$ {stop:.2f} ({pct_stop:.1f}%)  

🎯 **Alvo 1:** R$ {alvo1:.2f} ({pct_a1:.1f}%) — *sair com {parcial1} ações*  
🎯 **Alvo 2:** R$ {alvo2:.2f} ({pct_a2:.1f}%) — *sair com {parcial2} ações*  
🎯 **Alvo 3 (Fibonacci):** R$ {alvo3:.2f} ({pct_a3:.1f}%) — *sair com {parcial3} ações*  

**Risco/Retorno:** 1:{rr_real:.1f}
""")
            st.markdown("**🧮 Simulação pela Quantidade de Ações:**")
            st.write(f"• Quantidade definida: **{qtd_acoes} ações**")
            st.write(f"• Capital aproximado na operação: **R$ {capital_total:,.2f}**")
            st.write(f"• Risco por ação: **R$ {risco_unit:.2f}** | Perda estimada no stop: **~R$ {perda_estimada:,.2f}**")

        else:
            if motivo_bloqueio:
                st.info(f"🛡️ **Filtro ativo:** {motivo_bloqueio}")
                st.caption("Evita entrar com pouco espaço para o alvo antes de uma barreira técnica importante.")
            else:
                st.warning("⏳ **NÃO tem entrada clara agora. Aguarde alinhamento das médias.**")

            risco_sim = max(atr * 1.5, preco * 0.02)
            cap_sim = qtd_acoes * preco
            perda_sim = qtd_acoes * risco_sim

            st.markdown("**🧮 Simulação pela Quantidade de Ações (referência atual):**")
            st.write(f"• Quantidade definida: **{qtd_acoes} ações**")
            st.write(f"• Capital aproximado: **R$ {cap_sim:,.2f}**")
            st.write(f"• Risco estimado por ação (1,5 × ATR): **R$ {risco_sim:.2f}** | Perda no stop: **~R$ {perda_sim:,.2f}**")


render_painel(acao, intervalo, periodo, tempo, qtd_mão, exigir_vol, exigir_espaco)
