import streamlit as st

def init_session_state():
    defaults = {
        "backup_memory": [],
        "cascade_log": [],
        "messages": [],
        "deep_analysis": False,
        "slack_webhook": "",
        "last_recall_results": [],
        "scraped_text_buffer": ""
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

def inject_css():
    css = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@400;500&family=Inter:wght@300;400;500&display=swap');

    :root {
      --bg-primary: #0A0A0F; --bg-card: #111118; --bg-elevated: #1A1A24;
      --accent-primary: #6C63FF; --accent-secondary: #00D4AA;
      --accent-danger: #FF4757; --accent-warning: #FFB800;
      --text-primary: #F0EFF8; --text-secondary: #8B8AA3;
      --border-subtle: rgba(108,99,255,0.15);
      --glow-purple: 0 0 40px rgba(108,99,255,0.12);
      --glow-teal: 0 0 40px rgba(0,212,170,0.08);
    }

    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none; }

    .stApp {
      background: var(--bg-primary);
      background-image: 
        radial-gradient(ellipse 80% 50% at 20% 0%, rgba(108,99,255,0.06) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 100%, rgba(0,212,170,0.04) 0%, transparent 50%);
    }

    .intelcore-header {
      font-family: 'Syne', sans-serif; font-size: 2.6rem; font-weight: 800;
      letter-spacing: -0.03em;
      background: linear-gradient(135deg, #F0EFF8 0%, #6C63FF 50%, #00D4AA 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
      margin-bottom: 0.2rem;
    }

    .intelcore-sub {
      font-family: 'Inter', sans-serif; font-weight: 300; font-size: 0.9rem;
      color: var(--text-secondary); letter-spacing: 0.12em; text-transform: uppercase;
    }

    .intel-card {
      background: var(--bg-card); border: 1px solid var(--border-subtle);
      border-radius: 16px; padding: 1.5rem; margin-bottom: 1rem;
      box-shadow: var(--glow-purple); transition: border-color 0.2s, box-shadow 0.2s;
    }
    .intel-card:hover {
      border-color: rgba(108,99,255,0.35); box-shadow: 0 0 60px rgba(108,99,255,0.18);
    }

    .metric-card {
      background: var(--bg-elevated); border: 1px solid var(--border-subtle);
      border-radius: 12px; padding: 1.2rem 1rem; text-align: center;
    }
    .metric-value {
      font-family: 'Syne', sans-serif; font-size: 2rem; font-weight: 700; color: var(--accent-primary);
    }
    .metric-label {
      font-family: 'Inter', sans-serif; font-size: 0.75rem; color: var(--text-secondary);
      text-transform: uppercase; letter-spacing: 0.1em; margin-top: 0.3rem;
    }

    .badge {
      display: inline-block; padding: 2px 10px; border-radius: 20px;
      font-family: 'DM Mono', monospace; font-size: 0.7rem; font-weight: 500;
      text-transform: uppercase; letter-spacing: 0.05em;
    }
    .badge-pricing   { background: rgba(108,99,255,0.15); color: #9B94FF; border: 1px solid rgba(108,99,255,0.3); }
    .badge-product   { background: rgba(0,212,170,0.12);  color: #00D4AA; border: 1px solid rgba(0,212,170,0.25); }
    .badge-hiring    { background: rgba(255,184,0,0.12);  color: #FFB800; border: 1px solid rgba(255,184,0,0.25); }
    .badge-funding   { background: rgba(255,71,87,0.1);   color: #FF4757; border: 1px solid rgba(255,71,87,0.2); }
    .badge-other     { background: rgba(139,138,163,0.15);color: #8B8AA3; border: 1px solid rgba(139,138,163,0.2);}

    .threat-bar-container {
      background: rgba(255,255,255,0.05); border-radius: 6px; height: 6px; margin-top: 4px; overflow: hidden;
    }
    .threat-bar-fill {
      height: 100%; border-radius: 6px; background: linear-gradient(90deg, #00D4AA, #FFB800, #FF4757);
    }

    [data-testid="stSidebar"] { background: var(--bg-card) !important; border-right: 1px solid var(--border-subtle); }

    .stTabs [data-baseweb="tab-list"] {
      background: var(--bg-elevated); border-radius: 12px; padding: 4px; gap: 4px; border: 1px solid var(--border-subtle);
    }
    .stTabs [data-baseweb="tab"] {
      background: transparent; border-radius: 8px; color: var(--text-secondary);
      font-family: 'Inter', sans-serif; font-size: 0.85rem; font-weight: 500; padding: 8px 20px;
    }
    .stTabs [aria-selected="true"] {
      background: rgba(108,99,255,0.2) !important; color: #9B94FF !important; border: 1px solid rgba(108,99,255,0.35) !important;
    }

    .stButton > button {
      font-family: 'Syne', sans-serif; font-weight: 600; font-size: 0.85rem; letter-spacing: 0.04em;
      background: linear-gradient(135deg, rgba(108,99,255,0.9), rgba(108,99,255,0.7));
      border: 1px solid rgba(108,99,255,0.5); color: #F0EFF8; border-radius: 10px;
    }

    .stTextInput > div > div > input, .stTextArea > div > div > textarea {
      background: var(--bg-elevated) !important; border: 1px solid var(--border-subtle) !important;
      border-radius: 10px !important; color: var(--text-primary) !important;
    }

    [data-testid="stChatMessage"] {
      background: var(--bg-elevated) !important; border: 1px solid var(--border-subtle) !important;
      border-radius: 14px !important; margin-bottom: 8px !important; padding: 12px 16px !important;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)