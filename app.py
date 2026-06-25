import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

# ──────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────
st.set_page_config(
    page_title="Probstat Saham IDX",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ──────────────────────────────────────────
# STYLE – gelap, bersih, mobile-friendly
# ──────────────────────────────────────────
st.markdown("""
<style>
  /* Base */
  html, body, [class*="css"] { font-family: 'Inter', 'Segoe UI', sans-serif; }

  /* Judul utama */
  .title-block {
    background: linear-gradient(135deg, #0f2027, #203a43, #2c5364);
    border-radius: 12px;
    padding: 20px 20px 14px 20px;
    margin-bottom: 20px;
    text-align: center;
  }
  .title-block h1 { color: #e2f0fb; font-size: 1.5rem; margin: 0; letter-spacing: -.5px; }
  .title-block p  { color: #8ab4cc; font-size: .82rem; margin: 6px 0 0 0; }

  /* Card hasil */
  .card {
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 12px;
  }
  .card-header {
    background: #1c2b38;
    border-radius: 10px 10px 0 0;
    padding: 12px 16px;
    border-left: 4px solid #3a9fd6;
  }
  .card-header h3 { color: #e2f0fb; margin: 0; font-size: 1rem; }
  .card-header p  { color: #7aa0b8; margin: 2px 0 0 0; font-size: .78rem; }

  /* Stat boxes */
  .stat-row { display: flex; gap: 10px; margin-bottom: 12px; }
  .stat-naik {
    flex: 1; background: #0d2e1a; border: 1px solid #1a6636;
    border-radius: 10px; padding: 14px; text-align: center;
  }
  .stat-turun {
    flex: 1; background: #2e0d0d; border: 1px solid #7a1c1c;
    border-radius: 10px; padding: 14px; text-align: center;
  }
  .stat-stagnan {
    flex: 1; background: #1a1a2e; border: 1px solid #3a3a6a;
    border-radius: 10px; padding: 14px; text-align: center;
  }
  .stat-label  { color: #aaa; font-size: .7rem; text-transform: uppercase; letter-spacing: .8px; margin-bottom: 4px; }
  .stat-pct    { font-size: 1.7rem; font-weight: 700; line-height: 1.1; }
  .stat-sub    { font-size: .72rem; margin-top: 2px; }
  .green { color: #2ecc71; } .red { color: #e74c3c; } .gray { color: #95a5a6; }

  /* Kejadian badge */
  .badge {
    display: inline-block;
    background: #1c3a52; color: #7ec8e3;
    border-radius: 20px; padding: 4px 14px;
    font-size: .8rem; font-weight: 600;
    margin-bottom: 14px;
  }

  /* Tabel */
  .data-table { font-size: .78rem; }

  /* Hilangkan padding default streamlit biar lebih kompak di HP */
  .block-container { padding-top: 1rem; padding-bottom: 1rem; }

  /* Tombol */
  div.stButton > button {
    width: 100%; background: linear-gradient(90deg, #1a6ed8, #0f9b6e);
    color: white; border: none; border-radius: 8px;
    padding: 12px; font-size: 1rem; font-weight: 600;
    transition: opacity .2s;
  }
  div.stButton > button:hover { opacity: .85; }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────
# HEADER
# ──────────────────────────────────────────
st.markdown("""
<div class="title-block">
  <h1>📈 Probstat Saham IDX</h1>
  <p>Kalau hari ini naik X%, besok gimana?</p>
</div>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────
# FORM INPUT
# ──────────────────────────────────────────
with st.form("input_form"):
    col1, col2 = st.columns([2, 1])
    with col1:
        ticker_raw = st.text_input("Kode Saham", placeholder="bbca / tlkm / goto", value="BBCA").upper()
    with col2:
        tahun_mulai = st.text_input("Mulai Tahun", value="2021")

    col3, col4 = st.columns(2)
    with col3:
        min_pct = st.number_input("Naik minimal (%)", min_value=0.1, max_value=50.0, value=5.0, step=0.5)
    with col4:
        max_pct_input = st.number_input("Batas atas (%) — 0 = tanpa batas", min_value=0.0, max_value=50.0, value=0.0, step=0.5)

    submitted = st.form_submit_button("🚀 Analisis Sekarang")

# ──────────────────────────────────────────
# HELPER
# ──────────────────────────────────────────
def parse_start(val):
    val = val.strip()
    if len(val) == 4 and val.isdigit():
        return f"{val}-01-01"
    return val

def get_kondisi_teks(min_p, max_p):
    if max_p:
        return f"{min_p}% ≤ return hari ini < {max_p}%"
    return f"return hari ini ≥ {min_p}%"

# ──────────────────────────────────────────
# LOGIKA ANALISIS
# ──────────────────────────────────────────
if submitted:
    if not ticker_raw:
        st.error("Kode saham nggak boleh kosong!")
        st.stop()

    ticker = ticker_raw if ticker_raw.endswith(".JK") else f"{ticker_raw}.JK"
    start_date = parse_start(tahun_mulai)
    end_date = datetime.today().strftime('%Y-%m-%d')
    max_pct = max_pct_input if max_pct_input > 0 else None

    with st.spinner(f"Ngambil data {ticker}..."):
        df = yf.download(ticker, start=start_date, end=end_date, progress=False, auto_adjust=False)

    if df is None or df.empty:
        st.error(f"❌ Data **{ticker}** nggak ketemu. Cek kode sahamnya.")
        st.stop()

    # ── Flatten MultiIndex kalau ada ──
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df['Return_Today'] = df['Close'].pct_change() * 100
    df['Return_Tomorrow'] = df['Return_Today'].shift(-1)
    df = df.dropna(subset=['Return_Today', 'Return_Tomorrow'])

    # ── Filter ──
    mask = df['Return_Today'] >= min_pct
    if max_pct:
        mask = mask & (df['Return_Today'] < max_pct)
    filtered = df[mask].copy()

    total = len(filtered)
    if total == 0:
        cond_txt = get_kondisi_teks(min_pct, max_pct)
        st.warning(f"Nihil — tidak ada kejadian **{ticker}** dengan kondisi *{cond_txt}* sejak {start_date}.")
        st.stop()

    # ── Statistik ──
    naik    = filtered[filtered['Return_Tomorrow'] > 0]
    turun   = filtered[filtered['Return_Tomorrow'] < 0]
    stagnan = filtered[filtered['Return_Tomorrow'] == 0]

    n_naik, n_turun, n_stagnan = len(naik), len(turun), len(stagnan)
    p_naik    = n_naik    / total * 100
    p_turun   = n_turun   / total * 100
    p_stagnan = n_stagnan / total * 100

    avg_naik  = naik['Return_Tomorrow'].mean()    if n_naik  > 0 else 0
    avg_turun = turun['Return_Tomorrow'].mean()   if n_turun > 0 else 0
    avg_all   = filtered['Return_Tomorrow'].mean()

    cond_txt = get_kondisi_teks(min_pct, max_pct)

    # ──────────────────────────────────────
    # OUTPUT: HEADER CARD
    # ──────────────────────────────────────
    st.markdown(f"""
    <div class="card-header">
      <h3>📊 {ticker}</h3>
      <p>{cond_txt} &nbsp;·&nbsp; {start_date} s/d hari ini</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f'<div class="badge">🔍 {total} kejadian ditemukan</div>', unsafe_allow_html=True)

    # ──────────────────────────────────────
    # OUTPUT: STAT BOXES
    # ──────────────────────────────────────
    st.markdown(f"""
    <div class="stat-row">
      <div class="stat-naik">
        <div class="stat-label">Besok Naik</div>
        <div class="stat-pct green">{p_naik:.1f}%</div>
        <div class="stat-sub green">{n_naik}× &nbsp;|&nbsp; rata +{avg_naik:.2f}%</div>
      </div>
      <div class="stat-turun">
        <div class="stat-label">Besok Turun</div>
        <div class="stat-pct red">{p_turun:.1f}%</div>
        <div class="stat-sub red">{n_turun}× &nbsp;|&nbsp; rata {avg_turun:.2f}%</div>
      </div>
      <div class="stat-stagnan">
        <div class="stat-label">Stagnan</div>
        <div class="stat-pct gray">{p_stagnan:.1f}%</div>
        <div class="stat-sub gray">{n_stagnan}×</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Rata-rata keseluruhan ──
    color_avg = "#2ecc71" if avg_all > 0 else "#e74c3c"
    sign = "+" if avg_all >= 0 else ""
    st.markdown(f"""
    <div style="background:#111d27; border-radius:8px; padding:10px 16px; margin-bottom:16px;
                border-left:3px solid {color_avg}; font-size:.84rem; color:#ccc;">
      Rata-rata return besok (semua kejadian):&nbsp;
      <span style="color:{color_avg}; font-weight:700;">{sign}{avg_all:.2f}%</span>
    </div>
    """, unsafe_allow_html=True)

    # ──────────────────────────────────────
    # OUTPUT: CHART DISTRIBUSI (Plotly)
    # ──────────────────────────────────────
    st.markdown("**📉 Distribusi Return Besok**")

    returns = filtered['Return_Tomorrow'].values
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=returns,
        nbinsx=25,
        marker_color=[
            '#2ecc71' if v > 0 else '#e74c3c' if v < 0 else '#95a5a6'
            for v in np.histogram(returns, bins=25)[0]
        ],
        marker_line_color='rgba(0,0,0,0.3)',
        marker_line_width=0.5,
        opacity=0.85,
        name='Frekuensi'
    ))
    fig.add_vline(x=0, line_dash="dash", line_color="#f39c12", line_width=2)
    fig.update_layout(
        plot_bgcolor='#0f1922',
        paper_bgcolor='#0f1922',
        font=dict(color='#cdd5de', size=11),
        margin=dict(l=10, r=10, t=10, b=10),
        height=220,
        xaxis=dict(
            title="Return Besok (%)",
            gridcolor='#1e2d3d',
            zerolinecolor='#2d4a62'
        ),
        yaxis=dict(
            title="Frekuensi",
            gridcolor='#1e2d3d'
        ),
        showlegend=False
    )
    st.plotly_chart(fig, use_container_width=True)

    # ──────────────────────────────────────
    # OUTPUT: TABEL DETAIL (collapsible)
    # ──────────────────────────────────────
    with st.expander("📋 Lihat semua tanggal kejadian"):
        tabel = filtered[['Return_Today', 'Return_Tomorrow']].copy()
        tabel.index = pd.to_datetime(tabel.index).strftime('%Y-%m-%d')
        tabel.columns = ['Return Hari Ini (%)', 'Return Besok (%)']
        tabel['Status'] = tabel['Return Besok (%)'].apply(
            lambda v: '✅ NAIK' if v > 0 else '❌ TURUN' if v < 0 else '➖ STAGNAN'
        )
        tabel = tabel.sort_index(ascending=False)

        def style_row(row):
            c = '#0d2e1a' if '✅' in row['Status'] else '#2e0d0d' if '❌' in row['Status'] else '#1a1a2e'
            return [f'background-color: {c}'] * len(row)

        st.dataframe(
            tabel.style
                .apply(style_row, axis=1)
                .format({'Return Hari Ini (%)': '{:.2f}', 'Return Besok (%)': '{:.2f}'}),
            use_container_width=True,
            height=300
        )

# ── Footer ──
st.markdown("""
<div style="text-align:center; color:#334455; font-size:.7rem; margin-top:30px; padding-top:10px;
            border-top:1px solid #1a2535;">
  Probstat IDX · Data: yfinance · Bukan rekomendasi investasi
</div>
""", unsafe_allow_html=True)
