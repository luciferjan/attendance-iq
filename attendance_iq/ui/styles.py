"""Design system: CSS variables and component styles (Luxury Editorial x Dark Academia)."""

from __future__ import annotations

import streamlit as st

from attendance_iq import config

_FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;500;600;700"
    "&family=Manrope:wght@400;500;600;700;800"
    "&family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');"
)

_CSS = """
__FONTS__
:root{
  --bg:__bg__; --bg2:__bg2__; --card:__card__; --elevated:__elevated__;
  --gold:__gold__; --gold2:__gold2__;
  --text:__text__; --text2:__text2__; --muted:__muted__; --border:__border__;
  --success:__success__; --warning:__warning__; --danger:__danger__;
  --serif:'Playfair Display','Cormorant Garamond',Georgia,'Times New Roman',serif;
  --sans:'Inter','Manrope',-apple-system,'Segoe UI',Roboto,sans-serif;
  --mono:'JetBrains Mono',ui-monospace,'SF Mono',Menlo,Consolas,monospace;
  --radius:2px;
}
html,body,.stApp{background:var(--bg)!important;color:var(--text);font-family:var(--sans);}
.stApp{background-image:linear-gradient(color-mix(in srgb,var(--gold) 3.5%,transparent) 1px,transparent 1px),linear-gradient(90deg,color-mix(in srgb,var(--gold) 3.5%,transparent) 1px,transparent 1px);background-size:72px 72px;}
[data-testid="stHeader"]{background:transparent!important;}
[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer,[data-testid="stSidebar"],[data-testid="collapsedControl"]{display:none!important;}
.block-container{max-width:1180px;padding:2.2rem 2rem 5rem;}
h1,h2,h3,h4{font-family:var(--serif)!important;color:var(--text)!important;font-weight:500!important;letter-spacing:-.01em;}
p,li,label,span{font-family:var(--sans);}
a{color:var(--gold)!important;}
hr{border-color:var(--border)!important;}

/* wordmark + labels */
.iq-nav{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--border);padding-bottom:1rem;margin-bottom:.4rem;}
.iq-word{font-family:var(--serif);font-size:1.5rem;letter-spacing:.01em;color:var(--text);}
.iq-word b{color:var(--gold);font-weight:600;}
.iq-label{font-family:var(--mono);font-size:.68rem;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);}
.iq-eyebrow{font-family:var(--mono);font-size:.72rem;letter-spacing:.2em;text-transform:uppercase;color:var(--gold);margin-bottom:.9rem;}
.iq-hero{padding:3.2rem 0 1.6rem;}
.iq-hero h1{
  font-family:'Manrope',sans-serif!important;
  font-size:clamp(2.6rem,6vw,4.6rem);
  font-weight:700!important;
  line-height:1.08;
  letter-spacing:-.045em;
  margin:0 0 1.1rem;
}
.iq-hero h1 em{color:var(--gold);font-style:italic;}
.iq-hero p{color:var(--text2);max-width:620px;font-size:1.05rem;line-height:1.7;font-weight:300;}
.iq-section{margin:2.4rem 0 1rem;}
.iq-section h2{font-size:1.9rem;margin:.1rem 0 0;}
.iq-note{color:var(--text2);font-size:.9rem;line-height:1.65;max-width:760px;}
.iq-mono{font-family:var(--mono);}

/* cards */
.iq-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1px;background:var(--border);border:1px solid var(--border);margin:1.4rem 0;}
.iq-card{background:var(--card);padding:1.3rem 1.4rem;}
.iq-card h4{font-size:1.05rem;margin:.5rem 0 .35rem;}
.iq-card p{color:var(--text2);font-size:.88rem;line-height:1.6;margin:0;}
.iq-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:1px;background:var(--border);border:1px solid var(--border);margin:1rem 0 1.4rem;}
.iq-kpi{background:var(--card);padding:1.2rem 1.3rem 1.3rem;}
.iq-kpi .v{font-family:var(--serif);font-size:2.5rem;line-height:1.1;color:var(--text);margin-top:.5rem;}
.iq-kpi .v.gold{color:var(--gold);}
.iq-kpi .v.hero{font-size:3.6rem;}
.iq-kpi .s{font-family:var(--mono);font-size:.7rem;color:var(--text2);margin-top:.45rem;letter-spacing:.04em;}
.iq-kpi.big{grid-column:span 2;background:var(--elevated);}

/* badges */
.iq-badge{display:inline-block;font-family:var(--mono);font-size:.66rem;letter-spacing:.1em;text-transform:uppercase;padding:.22rem .55rem;border:1px solid;border-radius:var(--radius);white-space:nowrap;}
.iq-badge.ok{color:var(--success);border-color:rgba(76,175,121,.5);background:rgba(76,175,121,.08);}
.iq-badge.warn{color:var(--warning);border-color:rgba(214,164,76,.5);background:rgba(214,164,76,.08);}
.iq-badge.bad{color:var(--danger);border-color:rgba(214,108,96,.55);background:rgba(214,108,96,.08);}
.iq-badge.none{color:var(--muted);border-color:var(--border);}

/* table */
.iq-tablewrap{overflow-x:auto;border:1px solid var(--border);background:var(--card);}
table.iq{width:100%;border-collapse:collapse;font-size:.88rem;}
table.iq th{font-family:var(--mono);font-size:.64rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);text-align:left;padding:.85rem .9rem;border-bottom:1px solid var(--border);background:var(--bg2);white-space:nowrap;font-weight:400;}
table.iq td{padding:.85rem .9rem;border-bottom:1px solid rgba(57,49,38,.6);color:var(--text);vertical-align:middle;}
table.iq tr:last-child td{border-bottom:none;}
table.iq tr:hover td{background:color-mix(in srgb,var(--gold) 4%,transparent);}
table.iq td.num{font-family:var(--mono);color:var(--text2);text-align:right;}
table.iq td.subj{font-family:var(--serif);font-size:1rem;min-width:200px;}
.iq-pct{display:flex;align-items:center;gap:.6rem;min-width:150px;}
.iq-pct .mono{font-family:var(--mono);font-size:.78rem;min-width:3.6rem;text-align:right;color:var(--text);}
.iq-bar{position:relative;flex:1;height:5px;background:var(--elevated);border-radius:1px;}
.iq-bar i{position:absolute;left:0;top:0;bottom:0;background:var(--gold);border-radius:1px;}
.iq-bar i.warn{background:var(--warning);} .iq-bar i.bad{background:var(--danger);}
.iq-bar u{position:absolute;top:-3px;bottom:-3px;width:1px;background:var(--text2);opacity:.7;}
.iq-dash{color:var(--muted);font-family:var(--mono);}

/* alerts */
.iq-alert{border:1px solid var(--border);border-left:3px solid var(--warning);background:var(--card);padding:1rem 1.2rem;margin:.6rem 0;}
.iq-alert.bad{border-left-color:var(--danger);} .iq-alert.ok{border-left-color:var(--success);}
.iq-alert .t{font-family:var(--serif);font-size:1.1rem;margin-bottom:.25rem;}
.iq-alert .d{color:var(--text2);font-size:.88rem;line-height:1.6;}
.iq-calc{font-family:var(--mono);font-size:.82rem;color:var(--text2);background:var(--bg2);border:1px solid var(--border);padding:.9rem 1.1rem;margin:.5rem 0;line-height:1.9;}
.iq-calc b{color:var(--gold);font-weight:500;}

/* streamlit widgets */
[data-testid="stFileUploaderDropzone"]{background:var(--card)!important;border:1px dashed var(--gold)!important;border-radius:var(--radius)!important;padding:2.2rem 1.4rem!important;}
[data-testid="stFileUploaderDropzone"]:hover{background:var(--elevated)!important;}
[data-testid="stFileUploaderDropzone"] *{color:var(--text2)!important;}
.stButton>button,.stDownloadButton>button{font-family:var(--mono)!important;font-size:.74rem!important;letter-spacing:.14em;text-transform:uppercase;border-radius:var(--radius)!important;background:transparent!important;color:var(--gold)!important;border:1px solid var(--gold)!important;padding:.7rem 1.4rem!important;transition:all .2s ease;}
.stButton>button:hover,.stDownloadButton>button:hover{background:var(--gold)!important;color:var(--bg)!important;border-color:var(--gold)!important;}
.stButton>button:disabled{color:var(--muted)!important;border-color:var(--border)!important;background:transparent!important;}
.stButton>button[kind="primary"],.stDownloadButton>button[kind="primary"]{background:var(--gold)!important;color:var(--bg)!important;}
.stButton>button[kind="primary"]:hover{background:var(--gold2)!important;}
button[data-baseweb="tab"]{font-family:var(--mono)!important;font-size:.72rem!important;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)!important;background:transparent!important;padding:.9rem 1rem!important;}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--gold)!important;}
[data-baseweb="tab-highlight"]{background:var(--gold)!important;height:2px!important;}
[data-baseweb="tab-border"]{background:var(--border)!important;}
[data-testid="stExpander"]{border:1px solid var(--border)!important;border-radius:var(--radius)!important;background:var(--card)!important;}
[data-testid="stExpander"] summary{font-family:var(--sans);}
[data-baseweb="select"]>div,.stNumberInput input,.stTextInput input{background:var(--card)!important;border-color:var(--border)!important;border-radius:var(--radius)!important;color:var(--text)!important;}
[data-testid="stDataFrame"]{border:1px solid var(--border);}
[data-testid="stAlert"]{border-radius:var(--radius)!important;}
[data-testid="stSlider"] [role="slider"]{background:var(--gold)!important;}
::selection{background:var(--gold);color:var(--bg);}
"""


def inject() -> None:
    css = _CSS.replace("__FONTS__", _FONT_IMPORT if config.USE_GOOGLE_FONTS else "")
    for key, value in config.COLORS.items():
        css = css.replace(f"__{key}__", value)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
