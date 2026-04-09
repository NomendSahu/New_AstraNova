import streamlit as st
import os, json, time, re
from env import CyberCrimeInvestigatorEnv
from models import Action
from baseline.run_baseline import call_huggingface_fallback
from openai import OpenAI

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Fraud Case Analysis Engine",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg:          #0d1117;
    --card:        #161b22;
    --card2:       #1c2128;
    --border:      #30363d;
    --border-sub:  #21262d;
    --t1:          #e6edf3;
    --t2:          #8b949e;
    --t3:          #484f58;
    --blue:        #2f81f7;
    --blue-bg:     rgba(47,129,247,0.1);
    --green:       #3fb950;
    --green-bg:    rgba(63,185,80,0.1);
    --red:         #f85149;
    --red-bg:      rgba(248,81,73,0.1);
    --amber:       #d29922;
    --amber-bg:    rgba(210,153,34,0.12);
    --purple:      #a371f7;
    --purple-bg:   rgba(163,113,247,0.1);
}

html, body, .stApp { background: var(--bg) !important; font-family: 'Inter', sans-serif !important; color: var(--t1) !important; }
#MainMenu, footer, header, .stDeployButton { display: none !important; }
.block-container { padding: 1.25rem 2rem 2rem !important; max-width: 1380px !important; }
::-webkit-scrollbar { width: 4px; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

/* sidebar */
[data-testid="stSidebar"] { background: #0d1117 !important; border-right: 1px solid var(--border) !important; }
[data-testid="stSidebar"] * { color: var(--t1) !important; }
[data-testid="stSidebarContent"] { padding: 0 !important; }

/* inputs */
[data-testid="stTextInput"] label,
[data-testid="stSelectbox"] label,
[data-testid="stSlider"] label,
[data-testid="stTextArea"] label { font-size: 0.755rem !important; font-weight: 500 !important; color: var(--t2) !important; margin-bottom: 4px !important; }

[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: var(--card2) !important; border: 1px solid var(--border) !important;
    border-radius: 6px !important; color: var(--t1) !important;
    font-family: 'Inter', sans-serif !important; font-size: 0.85rem !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: var(--blue) !important; box-shadow: 0 0 0 3px rgba(47,129,247,0.12) !important;
}
[data-testid="stSelectbox"] > div > div {
    background: var(--card2) !important; border: 1px solid var(--border) !important;
    border-radius: 6px !important; color: var(--t1) !important; font-size: 0.85rem !important;
}

/* buttons */
.stButton > button[kind="primary"] {
    background: var(--blue) !important; border: none !important; border-radius: 6px !important;
    color: #fff !important; font-weight: 600 !important; font-size: 0.84rem !important;
    padding: 0.5rem 1.25rem !important; transition: background 0.15s !important;
}
.stButton > button[kind="primary"]:hover { background: #1a6fe9 !important; }
.stButton > button:not([kind="primary"]) {
    background: var(--card2) !important; border: 1px solid var(--border) !important;
    border-radius: 6px !important; color: var(--t2) !important; font-size: 0.84rem !important;
    font-weight: 500 !important; transition: border-color 0.15s, color 0.15s !important;
}
.stButton > button:not([kind="primary"]):hover { border-color: var(--t3) !important; color: var(--t1) !important; }

/* Sliders */
.stSlider > div[data-baseweb="slider"] > div > div > div:first-child { background: var(--blue) !important; }
.stSlider > div[data-baseweb="slider"] > div > div > div > div { background: var(--blue) !important; border-color: var(--blue) !important; }

/* misc */
.stAlert { border-radius: 6px !important; font-size: 0.82rem !important; }
.stSpinner > div { border-top-color: var(--blue) !important; }

/* ── Custom components ────────────────────────────────────────── */

/* Page header */
.pg-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 1rem 0 0.875rem; border-bottom: 1px solid var(--border); margin-bottom: 1.5rem;
}
.pg-title { font-size: 0.95rem; font-weight: 600; color: var(--t1); letter-spacing: -0.01em; }
.pg-sub   { font-size: 0.72rem; color: var(--t3); margin-top: 2px; }
.status-pill {
    display: flex; align-items: center; gap: 6px;
    background: var(--green-bg); border: 1px solid rgba(63,185,80,0.2);
    border-radius: 4px; padding: 0.22rem 0.65rem;
    font-size: 0.7rem; font-weight: 600; color: var(--green);
}
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--green); }

/* Step indicator */
.steps {
    display: flex; align-items: center; gap: 0; margin-bottom: 1.5rem;
    border: 1px solid var(--border); border-radius: 8px; overflow: hidden;
}
.step {
    flex: 1; display: flex; align-items: center; gap: 0.5rem;
    padding: 0.6rem 0.875rem; font-size: 0.75rem; font-weight: 500;
    color: var(--t3); background: var(--card); border-right: 1px solid var(--border);
}
.step:last-child { border-right: none; }
.step-active { color: var(--t1); background: var(--card2); }
.step-done   { color: var(--green); }
.step-num {
    width: 20px; height: 20px; border-radius: 50%; border: 1.5px solid currentColor;
    display: flex; align-items: center; justify-content: center;
    font-size: 0.65rem; font-weight: 700; flex-shrink: 0;
}

/* Cards */
.card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 8px; padding: 1.125rem 1.25rem; margin-bottom: 0.875rem;
}
.card-blue   { border-left: 3px solid var(--blue); }
.card-green  { border-left: 3px solid var(--green); }
.card-amber  { border-left: 3px solid var(--amber); }
.card-red    { border-left: 3px solid var(--red); }
.card-purple { border-left: 3px solid var(--purple); }

/* Section heading */
.sh {
    font-size: 0.67rem; font-weight: 600; letter-spacing: 0.07em;
    text-transform: uppercase; color: var(--t3); margin-bottom: 0.625rem;
    padding-bottom: 0.5rem; border-bottom: 1px solid var(--border-sub);
}

/* Tag */
.tag { display: inline-block; padding: 0.18rem 0.6rem; border-radius: 4px; font-size: 0.67rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; }
.tag-blue   { background: var(--blue-bg);   color: var(--blue);  border: 1px solid rgba(47,129,247,0.25); }
.tag-green  { background: var(--green-bg);  color: var(--green); border: 1px solid rgba(63,185,80,0.25); }
.tag-amber  { background: var(--amber-bg);  color: var(--amber); border: 1px solid rgba(210,153,34,0.3); }
.tag-red    { background: var(--red-bg);    color: var(--red);   border: 1px solid rgba(248,81,73,0.25); }
.tag-purple { background: var(--purple-bg); color: var(--purple);border: 1px solid rgba(163,113,247,0.25); }
.tag-slate  { background: var(--card2);     color: var(--t2);    border: 1px solid var(--border); }

/* KV row */
.kv { display: flex; align-items: baseline; gap: 0.75rem; padding: 0.38rem 0; border-bottom: 1px solid var(--border-sub); }
.kv:last-child { border-bottom: none; }
.kk { font-size: 0.7rem; font-weight: 500; color: var(--t3); min-width: 140px; flex-shrink: 0; letter-spacing: 0.02em; }
.kv-val { font-size: 0.8rem; color: var(--t1); font-family: 'JetBrains Mono', monospace; word-break: break-all; }
.kv-hl  { color: var(--blue); }

/* Evidence */
.ev-item { background: var(--card2); border: 1px solid var(--border-sub); border-radius: 6px; padding: 0.6rem 0.75rem; margin-top: 0.4rem; }
.ev-tool { font-size: 0.67rem; font-weight: 600; color: var(--green); letter-spacing: 0.06em; text-transform: uppercase; margin-bottom: 0.2rem; }
.ev-text { font-size: 0.78rem; color: var(--t2); line-height: 1.5; }

/* Progress */
.prog-wrap { background: var(--card2); border-radius: 99px; height: 4px; overflow: hidden; margin-top: 0.75rem; }
.prog-fill { height: 100%; border-radius: 99px; background: var(--blue); transition: width 0.4s ease; }
.prog-lbl  { display: flex; justify-content: space-between; font-size: 0.67rem; color: var(--t3); margin-top: 3px; }

/* Timeline */
.tl-item { display: flex; gap: 0.7rem; padding: 0.55rem 0; }
.tl-left { display: flex; flex-direction: column; align-items: center; flex-shrink: 0; }
.tl-dot  { width: 26px; height: 26px; border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 0.72rem; font-weight: 700; flex-shrink: 0; }
.tl-tool  { background: var(--blue-bg);   color: var(--blue);  border: 1px solid rgba(47,129,247,0.25); }
.tl-final { background: var(--green-bg);  color: var(--green); border: 1px solid rgba(63,185,80,0.25); }
.tl-warn  { background: var(--amber-bg);  color: var(--amber); border: 1px solid rgba(210,153,34,0.3); }
.tl-line  { width: 1px; flex: 1; background: var(--border-sub); margin-top: 3px; min-height: 12px; }
.tl-body  { flex: 1; padding-bottom: 0.2rem; }
.tl-title { font-size: 0.8rem; font-weight: 600; color: var(--t1); }
.tl-detail{ font-size: 0.72rem; color: var(--t2); margin-top: 2px; font-family: 'JetBrains Mono', monospace; line-height: 1.5; }
.tl-badge { display: inline-block; font-size: 0.67rem; font-weight: 600; padding: 0.1rem 0.45rem; border-radius: 4px; margin-top: 0.2rem; font-family: 'JetBrains Mono', monospace; }
.b-pos { background: var(--green-bg); color: var(--green); border: 1px solid rgba(63,185,80,0.2); }
.b-neg { background: var(--red-bg);   color: var(--red);   border: 1px solid rgba(248,81,73,0.2); }

/* Result metrics */
.metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; margin-bottom: 1rem; }
.metric-c { background: var(--card); border: 1px solid var(--border); border-radius: 8px; padding: 1rem; text-align: center; }
.metric-c .lbl { font-size: 0.67rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--t3); margin-bottom: 0.35rem; }
.metric-c .val { font-size: 1.75rem; font-weight: 700; line-height: 1; letter-spacing: -0.02em; }
.metric-c .sub { font-size: 0.68rem; color: var(--t3); margin-top: 0.3rem; }

/* GT grid */
.gt-grid { display: grid; grid-template-columns: repeat(3,1fr); gap: 0.75rem; margin-top: 0.75rem; }
.gt-cell { background: var(--card2); border: 1px solid var(--border); border-radius: 6px; padding: 0.75rem; }
.gt-lbl  { font-size: 0.67rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--t3); margin-bottom: 0.35rem; }

/* Sidebar */
.sb-header { padding: 1.125rem 1rem 0.875rem; border-bottom: 1px solid var(--border); }
.sb-title  { font-size: 0.88rem; font-weight: 600; color: var(--t1); display: flex; align-items: center; gap: 0.5rem; }
.sb-sub    { font-size: 0.68rem; color: var(--t3); margin-top: 3px; }
.sb-sec    { padding: 0.75rem 1rem; border-bottom: 1px solid var(--border-sub); }
.sb-lbl    { font-size: 0.65rem; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--t3); margin-bottom: 0.6rem; }

/* Score history row */
.hist-row { display: flex; align-items: center; justify-content: space-between; padding: 0.35rem 0; border-bottom: 1px solid var(--border-sub); }
.hist-row:last-child { border-bottom: none; }
.hist-n   { font-size: 0.68rem; color: var(--t3); min-width: 44px; }
.hist-type{ font-size: 0.72rem; color: var(--t2); flex: 1; padding: 0 0.5rem; }
.hist-s   { font-size: 0.75rem; font-weight: 700; font-family: 'JetBrains Mono', monospace; }

/* Input area hint */
.hint { font-size: 0.75rem; color: var(--t3); line-height: 1.65; margin-bottom: 1rem; }
.hint strong { color: var(--t2); font-weight: 500; }

/* Divider */
.divider { height: 1px; background: var(--border); margin: 1.25rem 0; }
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────────────────────────
def h(s): st.markdown(s, unsafe_allow_html=True)

TAG_MAP = {
    "phishing":        "tag-amber",  "otp_fraud":       "tag-red",
    "fake_loan_app":   "tag-red",    "investment_scam":  "tag-purple",
    "low":             "tag-green",  "medium":           "tag-amber",
    "high":            "tag-red",    "critical":         "tag-red",
    "freeze_account":  "tag-red",    "block_phone":      "tag-amber",
    "alert_bank":      "tag-amber",  "report_cybercrime":"tag-purple",
    "monitor":         "tag-blue",   "Easy":             "tag-green",
    "Medium":          "tag-amber",  "Hard":             "tag-red",
}
def tag(v): return f'<span class="tag {TAG_MAP.get(v, "tag-slate")}">{v}</span>'

VALID_FRAUD   = {"phishing", "otp_fraud", "fake_loan_app", "investment_scam"}
VALID_RISK    = {"low", "medium", "high", "critical"}
VALID_ACTIONS = {"freeze_account", "block_phone", "alert_bank", "report_cybercrime", "monitor"}
VALID_TOOLS   = {"lookup_phone_reputation","trace_transaction","ip_geolocation",
                 "domain_whois","check_previous_reports","detect_fraud_network"}

# ── Classifier ────────────────────────────────────────────────────────────────
CLASSIFIER_PROMPT = """You are a senior cybercrime analyst. Analyze the crime description and output a structured case file as strict JSON.

Allowed values:
- fraud_type: phishing, otp_fraud, fake_loan_app, investment_scam
- risk_level: low | medium | high | critical
- recommended_action: freeze_account | block_phone | alert_bank | report_cybercrime | monitor
- difficulty: easy | medium | hard

Difficulty guide:
- easy: single clear fraud vector, obvious indicators
- medium: mixed signals, some obfuscation, 2-3 investigative steps needed
- hard: coordinated ring, multi-vector, deep forensic analysis required

Risk guide:
- low: attempted but failed / no financial loss
- medium: loss < ₹25,000 or threat contained
- high: loss ₹25,000–₹1,00,000 or active ongoing
- critical: loss > ₹1,00,000 or organised network

Output exactly this JSON (no extra keys, no markdown):
{
  "is_cybercrime": true,
  "fraud_type": "...",
  "risk_level": "...",
  "recommended_action": "...",
  "difficulty": "...",
  "description": "<one concise line summary, max 80 chars>",
  "initial_observation": {
    "complaint_text": "<clean version of the user complaint, max 250 chars>",
    "phone_number": null,
    "transaction_amount": null,
    "upi_id": null,
    "ip_address": null,
    "victim_age": null,
    "digital_literacy_level": "medium",
    "previous_reports": 0
  },
  "hidden_evidence": {
    "lookup_phone_reputation": "...",
    "check_previous_reports": "..."
  }
}
Rules:
- Include in hidden_evidence only tools that make sense for this crime (min 2, max 5).
- trace_transaction: only if amount/UPI payment present.
- ip_geolocation: only if IP address or foreign login mentioned.
- domain_whois: only if a URL or website was involved.
- detect_fraud_network: only for medium/hard difficulty.
- Generate realistic forensic findings — be specific, use realistic details.
- If this is NOT a cybercrime or is unintelligible, set is_cybercrime=false and fill only that field."""


def classify_crime(client: OpenAI, complaint: str, model: str) -> dict:
    """Call the LLM to classify a free-text crime description. Returns parsed dict."""
    resp = client.chat.completions.create(
        model=model,
        temperature=0.2,   # low temperature for consistent, accurate classification
        messages=[
            {"role": "system", "content": CLASSIFIER_PROMPT},
            {"role": "user",   "content": f"Crime description:\n{complaint}"},
        ],
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content
    return json.loads(raw)


def classify_crime_hf_fallback(complaint: str) -> dict:
    """Fallback inference using Hugging Face's free tier for classification."""
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        raise ValueError("HF_TOKEN environment variable is missing. Cannot use fallback.")
        
    import requests
    api_url = "https://api-inference.huggingface.co/models/google/gemma-2-2b-it"
    headers = {"Authorization": f"Bearer {hf_token}", "Content-Type": "application/json"}
    
    prompt = f"{CLASSIFIER_PROMPT}\n\nCrime description:\n{complaint}\n\nOutput strictly valid JSON only."
    payload = {"inputs": prompt, "parameters": {"max_new_tokens": 400, "return_full_text": False, "temperature": 0.1}}
    
    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        result_text = response.json()[0].get('generated_text', '')
        
        json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(0))
        return json.loads(result_text)
    except Exception as e:
        print(f"HF classification fallback failed: {e}")
        # Graceful default so presentation won't crash
        return {
            "is_cybercrime": True,
            "fraud_type": "phishing",
            "risk_level": "medium",
            "recommended_action": "alert_bank",
            "difficulty": "medium",
            "description": "Auto-fallback classification (API Error)",
            "initial_observation": {
                "complaint_text": complaint[:250],
                "previous_reports": 0,
                "digital_literacy_level": "medium"
            },
            "hidden_evidence": {
                "lookup_phone_reputation": "No data found due to API failure.",
                "check_previous_reports": "No prior records."
            }
        }


def validate_classification(c: dict) -> tuple[bool, str]:
    """Returns (ok, error_message)."""
    if not c.get("is_cybercrime", True):
        return False, "not_cybercrime"
    if c.get("fraud_type") not in VALID_FRAUD:
        return False, f"Invalid fraud_type: {c.get('fraud_type')}"
    if c.get("risk_level") not in VALID_RISK:
        return False, f"Invalid risk_level: {c.get('risk_level')}"
    if c.get("recommended_action") not in VALID_ACTIONS:
        return False, f"Invalid action: {c.get('recommended_action')}"
    if c.get("difficulty") not in {"easy", "medium", "hard"}:
        return False, f"Invalid difficulty: {c.get('difficulty')}"
    if "initial_observation" not in c or "hidden_evidence" not in c:
        return False, "Missing initial_observation or hidden_evidence"
    return True, ""


def build_task(c: dict) -> dict:
    """Convert classifier output to the env task format."""
    obs = c["initial_observation"].copy()
    obs["complaint_text"] = obs.get("complaint_text", "")[:500]
    return {
        "description":       c.get("description", "User-reported case"),
        "initial_observation": obs,
        "hidden_evidence":   c.get("hidden_evidence", {}),
        "ground_truth": {
            "fraud_type":         c["fraud_type"],
            "risk_level":         c["risk_level"],
            "recommended_action": c["recommended_action"],
        },
    }

# ── Agent system prompt ───────────────────────────────────────────────────────
AGENT_PROMPT = """You are a cybercrime investigator. Investigate the complaint and make a final determination.

Actions:
1. "tool" — call one of: lookup_phone_reputation, trace_transaction, ip_geolocation, domain_whois, check_previous_reports, detect_fraud_network
2. "final" — submit your verdict

Final verdict options:
- fraud_type:         phishing | otp_fraud | fake_loan_app | investment_scam
- risk_level:         low | medium | high | critical
- recommended_action: freeze_account | block_phone | alert_bank | report_cybercrime | monitor

Strategy: gather evidence with 2-4 relevant tools before submitting a final decision. Do not call the same tool twice.

Output strictly valid JSON:
{"action_type": "tool", "tool_name": "..."}
or
{"action_type": "final", "fraud_type": "...", "risk_level": "...", "recommended_action": "..."}"""

# ── Render: observation panel ─────────────────────────────────────────────────
def render_obs(obs, ph):
    d  = obs.model_dump()
    tr = d.pop("tool_results", {})
    sc = d.pop("step_count", 0)
    rows = ""
    for k, v in d.items():
        if v is None: continue
        hl  = "kv-hl" if k in ("phone_number","ip_address","upi_id","transaction_amount") else ""
        lbl = k.replace("_"," ").title()
        rows += f'<div class="kv"><span class="kk">{lbl}</span><span class="kv-val {hl}">{v}</span></div>'
    ev = ""
    if tr:
        items = "".join(f'<div class="ev-item"><div class="ev-tool">{t.replace("_"," ")}</div><div class="ev-text">{r}</div></div>'
                        for t, r in tr.items())
        ev = f'<div style="margin-top:0.875rem"><div class="sh">Evidence collected ({len(tr)})</div>{items}</div>'
    pct = min(100, int(sc/5*100))
    ph.markdown(f"""
    <div class="card card-blue">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.875rem">
        <div class="sh" style="margin:0;border:none">Observation State</div>
        <span class="tag tag-blue">Step {sc} / 5</span>
      </div>
      {rows}{ev}
      <div class="prog-wrap"><div class="prog-fill" style="width:{pct}%"></div></div>
      <div class="prog-lbl"><span>Investigation progress</span><span>{pct}%</span></div>
    </div>""", unsafe_allow_html=True)


# ── Render: timeline ──────────────────────────────────────────────────────────
def render_tl(log, ph):
    if not log:
        ph.markdown('<div class="card card-blue"><div class="sh">Agent Actions</div><div style="font-size:0.8rem;color:var(--t3);padding:0.25rem 0">Waiting for first action…</div></div>',
                    unsafe_allow_html=True)
        return
    items = ""
    for i, e in enumerate(log):
        line = "" if i == len(log)-1 else '<div class="tl-line"></div>'
        if e["type"] == "tool":
            dc, ic = "tl-tool", "T"
            title  = e.get("tool_name","?").replace("_"," ").title()
            detail = e.get("reason","")
            rv     = e.get("reward", 0)
            badge  = f'<span class="tl-badge {"b-pos" if rv>=0 else "b-neg"}">{rv:+.3f}</span>'
        elif e["type"] == "final":
            dc, ic = "tl-final", "F"
            title  = "Final Verdict"
            detail = f"{e.get('fraud_type','?')} · {e.get('risk_level','?')} · {e.get('recommended_action','?')}"
            rv     = e.get("reward", 0)
            badge  = f'<span class="tl-badge {"b-pos" if rv>=0 else "b-neg"}">{rv:+.3f}</span>'
        else:
            dc, ic, title, detail, badge = "tl-warn","!","Fallback triggered",e.get("reason",""),""
        items += f"""<div class="tl-item">
          <div class="tl-left"><div class="tl-dot {dc}">{ic}</div>{line}</div>
          <div class="tl-body"><div class="tl-title">{title}</div>
          <div class="tl-detail">{detail}</div>{badge}</div></div>"""
    ph.markdown(f'<div class="card card-blue"><div class="sh">Agent Actions ({len(log)})</div><div>{items}</div></div>',
                unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
for k, v in [("phase","idle"),("clf",None),("task",None),("history",[]),("run_n",0)]:
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    h("""<div class="sb-header">
      <div class="sb-title">🛡️ Fraud Analysis Engine</div>
      <div class="sb-sub">AI Investigation System · v2.0</div>
    </div>""")

    h('<div class="sb-sec"><div class="sb-lbl">API Configuration</div></div>')
    
    # Try to load from Streamlit secrets (HF Spaces) first
    hf_token = st.secrets.get("HF_TOKEN", "")
    api_base_url = st.secrets.get("API_BASE_URL", "https://api.openai.com/v1")
    
    # Allow manual override via text input
    if not hf_token:
        hf_token = st.text_input("HuggingFace API Key", type="password", placeholder="hf_…", value="")
    else:
        st.info("✓ HF_TOKEN loaded from repository secrets")
    
    if not api_base_url or api_base_url == "https://api.openai.com/v1":
        api_base_url = st.text_input("API Base URL", value="https://api.openai.com/v1", placeholder="https://api.openai.com/v1")

    h('<div class="sb-sec"><div class="sb-lbl">Engine Settings</div></div>')
    model    = st.selectbox("Model", ["gpt-4o-mini","gpt-4o","gpt-4-turbo"], index=0)
    temp     = st.slider("Agent Temperature", 0.0, 1.2, 0.7, 0.05,
                         help="Higher values cause the agent to make different tool choices each run, producing varied scores.")
    speed    = st.slider("Step delay (s)", 0.2, 3.0, 0.8, 0.1)

    if st.session_state["phase"] != "idle":
        h('<div style="height:0.5rem"></div>')
        if st.button("← New Case", use_container_width=True):
            for k in ["phase","clf","task"]:
                st.session_state[k] = "idle" if k == "phase" else None
            st.rerun()

    if st.session_state["history"]:
        h('<div class="sb-sec"><div class="sb-lbl">Run History</div></div>')
        h('<div style="padding:0.25rem 1rem 0.75rem">')
        for rec in reversed(st.session_state["history"][-8:]):
            col = "var(--green)" if rec["score"] >= 70 else "var(--red)"
            h(f'<div class="hist-row"><span class="hist-n">#{rec["n"]}</span>'
              f'<span class="hist-type">{rec["fraud_type"]}</span>'
              f'<span class="hist-s" style="color:{col}">{rec["score"]}%</span></div>')
        h('</div>')

    h('<div style="padding:0.875rem 1rem;border-top:1px solid var(--border-sub);margin-top:auto">'
      '<div style="font-size:0.65rem;color:var(--t3);line-height:1.8">'
      'Powered by OpenAI · HuggingFace<br>Pydantic · Streamlit · RL Environment</div></div>')

# ── Page header ───────────────────────────────────────────────────────────────
h("""<div class="pg-header">
  <div>
    <div class="pg-title">Fraud Case Analysis Engine</div>
    <div class="pg-sub">Autonomous AI Investigation · CyberCrime RL Environment</div>
  </div>
  <div class="status-pill"><div class="status-dot"></div>System online</div>
</div>""")

# ── Step indicator ────────────────────────────────────────────────────────────
STEPS = ["Describe Crime","Classify","Investigate","Results"]
phase_idx = {"idle":0,"ready":1,"running":2,"complete":3}.get(st.session_state["phase"], 0)
step_html = ""
for i, s in enumerate(STEPS):
    if i < phase_idx:
        cls, num = "step step-done", "✓"
    elif i == phase_idx:
        cls, num = "step step-active", str(i+1)
    else:
        cls, num = "step", str(i+1)
    step_html += f'<div class="{cls}"><div class="step-num">{num}</div>{s}</div>'
h(f'<div class="steps">{step_html}</div>')

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE: IDLE — Case input form
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state["phase"] == "idle":
    h("""<div class="card" style="padding:1.5rem">
      <div style="font-size:0.9rem;font-weight:600;color:var(--t1);margin-bottom:0.35rem">Describe the cybercrime complaint</div>
      <div class="hint">
        Write the victim's complaint in plain language. Include details such as
        <strong>phone numbers, transaction amounts, UPI IDs, URLs, or app names</strong> if relevant.
        The system will automatically classify the crime type and difficulty, then
        run an AI agent to investigate and score the case.
      </div>
    </div>""")

    complaint = st.text_area(
        "Complaint",
        placeholder=(
            "Example: I received an SMS saying my HDFC account will be blocked. "
            "It asked me to click http://hdfc-kyc-update.com to verify my PAN card. "
            "I clicked the link and entered my details before realising it was fake."
        ),
        height=160,
        label_visibility="collapsed",
    )

    ca, cb = st.columns([2,5])
    with ca:
        analyze_btn = st.button("Analyze Case →", type="primary", use_container_width=True)
    with cb:
        h('<div style="padding:0.6rem 0;font-size:0.75rem;color:var(--t3)">Supported: phishing, OTP fraud, fake loan apps, investment scams</div>')

    if analyze_btn:
        if not hf_token:
            st.error("HF_TOKEN is required. Add it to the sidebar or set the environment variable.")
        elif not complaint or len(complaint.strip()) < 20:
            st.error("Please provide a more detailed description (at least 20 characters).")
        else:
            # Set environment variables for inference
            os.environ["HF_TOKEN"] = hf_token
            os.environ["API_BASE_URL"] = api_base_url
            os.environ["MODEL_NAME"] = model
            
            # Create OpenAI client
            client = OpenAI(api_key=hf_token, base_url=api_base_url)
            
            with st.spinner("Classifying crime type…"):
                try:
                    clf = classify_crime(client, complaint.strip(), model)
                except Exception as ex:
                    st.toast("Classification failed. Switching to HuggingFace fallback.", icon="⚠️")
                    try:
                        clf = classify_crime_hf_fallback(complaint.strip())
                    except Exception as ex2:
                        st.error(f"Both classification providers failed. Error: {ex2}")
                        st.stop()
                
                try:
                    ok, err = validate_classification(clf)
                    if not ok:
                        if err == "not_cybercrime":
                            st.warning("This doesn't appear to be a recognised cybercrime. "
                                       "Please describe a digital fraud incident.")
                        else:
                            st.error(f"Classification error: {err}. Please try again.")
                    else:
                        st.session_state["clf"]   = clf
                        st.session_state["task"]  = build_task(clf)
                        st.session_state["phase"] = "ready"
                        st.rerun()
                except Exception as ex:
                    st.error(f"Failed to process classification: {ex}")

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE: READY — Show classification, let user start
# ═══════════════════════════════════════════════════════════════════════════════
if st.session_state["phase"] == "ready":
    clf = st.session_state["clf"]
    diff_cap = clf["difficulty"].title()

    h(f"""<div class="card card-blue">
      <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:1rem;flex-wrap:wrap">
        <div>
          <div class="sh" style="margin-bottom:0.5rem">Case Classification</div>
          <div style="font-size:1rem;font-weight:600;color:var(--t1);margin-bottom:0.4rem">{clf.get("description","")}</div>
          <div style="display:flex;gap:0.4rem;flex-wrap:wrap">
            {tag(clf["fraud_type"])} {tag(clf["risk_level"])} {tag(diff_cap)} {tag(clf["recommended_action"])}
          </div>
        </div>
        <div style="text-align:right;flex-shrink:0">
          <div style="font-size:0.67rem;color:var(--t3);text-transform:uppercase;letter-spacing:0.06em;margin-bottom:0.25rem">Difficulty</div>
          <div style="font-size:1.5rem;font-weight:700;color:var(--t1)">{diff_cap}</div>
        </div>
      </div>
    </div>""")

    # Show extracted observation fields
    obs_raw = clf.get("initial_observation", {})
    field_rows = ""
    display_keys = [("complaint_text","Complaint"), ("phone_number","Phone Number"),
                    ("transaction_amount","Transaction Amount"), ("upi_id","UPI ID"),
                    ("ip_address","IP Address"), ("victim_age","Victim Age"),
                    ("digital_literacy_level","Digital Literacy")]
    for k, lbl in display_keys:
        v = obs_raw.get(k)
        if v is None: continue
        hl = "kv-hl" if k in ("phone_number","ip_address","upi_id","transaction_amount") else ""
        field_rows += f'<div class="kv"><span class="kk">{lbl}</span><span class="kv-val {hl}">{v}</span></div>'

    ev_count = len(clf.get("hidden_evidence", {}))
    h(f"""<div class="card">
      <div class="sh">Extracted Case Details</div>
      {field_rows}
      <div style="margin-top:0.75rem;padding-top:0.75rem;border-top:1px solid var(--border-sub);
                  font-size:0.75rem;color:var(--t3)">
        {ev_count} forensic evidence sources loaded · Agent will discover these via tool calls
      </div>
    </div>""")

    col1, col2 = st.columns([2, 5])
    with col1:
        start_btn = st.button("Begin Investigation →", type="primary", use_container_width=True)
    with col2:
        if st.button("← Re-describe", use_container_width=True):
            st.session_state["phase"] = "idle"
            st.rerun()

    if not start_btn:
        st.stop()

    # ── Run investigation ──────────────────────────────────────────────────────
    st.session_state["phase"] = "running"
    st.session_state["run_n"] += 1
    run_n = st.session_state["run_n"]

    # Ensure environment variables are set for inference
    os.environ["HF_TOKEN"] = hf_token
    os.environ["API_BASE_URL"] = api_base_url
    os.environ["MODEL_NAME"] = model
    
    client = OpenAI(api_key=hf_token, base_url=api_base_url)
    env    = CyberCrimeInvestigatorEnv()
    task   = st.session_state["task"]
    obs, _ = env.reset(task, randomize=False)   # preserve classifier ground truth
    done   = False
    log    = []
    total_r= 0.0

    h(f"""<div class="card card-amber" style="display:flex;align-items:center;gap:1rem">
      <div>
        <div style="font-size:0.67rem;font-weight:600;text-transform:uppercase;letter-spacing:0.08em;color:var(--amber)">Investigation · Run #{run_n}</div>
        <div style="font-size:0.9rem;font-weight:600;margin-top:0.2rem">{task["description"]}</div>
        <div style="display:flex;gap:0.4rem;margin-top:0.4rem">
          {tag(clf["fraud_type"])} <span class="tag tag-blue">Live</span>
        </div>
      </div>
    </div>""")

    c_obs, c_tl = st.columns(2, gap="large")
    with c_obs:
        obs_ph = st.empty()
        render_obs(obs, obs_ph)
    with c_tl:
        tl_ph = st.empty()
        render_tl(log, tl_ph)

    status_ph = st.empty()

    with st.spinner(f"Run #{run_n} — agent is investigating…"):
        while not done:
            render_obs(obs, obs_ph)
            status_ph.info(f"Step {obs.step_count + 1}/5 — agent reasoning…")

            try:
                if client:
                    resp = client.chat.completions.create(
                        model=model,
                        temperature=temp,
                        messages=[
                            {"role": "system", "content": AGENT_PROMPT},
                            {"role": "user",   "content": f"Current state:\n{obs.model_dump_json(indent=2)}"},
                        ],
                        response_format={"type": "json_object"},
                    )
                    action_dict = json.loads(resp.choices[0].message.content)
                else:
                    raise ValueError("No OpenAI key provided, forcing HF fallback")
            except Exception as ex:
                st.toast("Primary model unavailable — switching to HuggingFace fallback.", icon="⚠️")
                log.append({"type": "fallback", "reason": str(ex)})
                render_tl(log, tl_ph)
                try:
                    action_dict = call_huggingface_fallback(AGENT_PROMPT, obs.model_dump_json())
                except Exception as ex2:
                    st.toast(f"Inference completely failed: {ex2}. Activating raw failsafe.", icon="🚧")
                    action_dict = {"action_type": "tool", "tool_name": "lookup_phone_reputation"}

            try:
                action = Action(**action_dict)
            except Exception as ex:
                st.toast(f"Schema validation failed. Forcing generic action.", icon="🚧")
                log.append({"type": "fallback", "reason": f"Agent hallucinates: {ex}"})
                action = Action(action_type="tool", tool_name="lookup_phone_reputation")

            obs, reward, terminated, truncated, info = env.step(action)
            done = terminated or truncated
            total_r += reward.value

            if action.action_type == "tool":
                log.append({"type":"tool","tool_name":action.tool_name,
                             "reason":reward.reason,"reward":reward.value})
            elif action.action_type == "final":
                log.append({"type":"final","fraud_type":action.fraud_type,
                             "risk_level":action.risk_level,
                             "recommended_action":action.recommended_action,
                             "reason":reward.reason,"reward":reward.value})

            render_obs(obs, obs_ph)
            render_tl(log, tl_ph)

            if not done:
                status_ph.success(f"Step complete — reward {reward.value:+.3f}: {reward.reason}")
                time.sleep(speed)

    status_ph.empty()

    # ── Results ────────────────────────────────────────────────────────────────
    base_score   = info.get("base_score", 0.0)
    final_reward = info.get("final_episodic_reward", total_r)
    termination  = info.get("termination", "final_decision")
    
    # Clamp scores immediately before use to ensure they never output 0.0 or 1.0
    base_score = max(0.01, min(0.99, float(base_score)))
    final_reward = max(0.01, min(0.99, float(final_reward)))
    
    acc_pct      = int(base_score * 100)
    success      = base_score >= 0.7

    st.session_state["history"].append({
        "n": run_n, "fraud_type": clf["fraud_type"],
        "score": acc_pct, "reward": round(final_reward, 3),
    })
    st.session_state["phase"] = "complete"

    h('<div class="divider"></div>')
    h(f'<div class="sh">Investigation Results — Run #{run_n}</div>')

    result_clr  = "var(--green)" if success else "var(--red)"
    result_text = "Investigation concluded successfully — classification meets accuracy threshold." \
                  if success else "Accuracy below 70% threshold. Review agent actions for clues."
    border_cls  = "card-green" if success else "card-red"
    h(f"""<div class="card {border_cls}">
      <div style="font-size:0.85rem;font-weight:600;color:var(--t1);margin-bottom:0.25rem">
        {"✓ Case closed" if success else "✗ Review required"}
      </div>
      <div style="font-size:0.77rem;color:var(--t2)">{result_text}</div>
    </div>""")

    h(f"""<div class="metrics">
      <div class="metric-c">
        <div class="lbl">Accuracy Score</div>
        <div class="val" style="color:{result_clr}">{acc_pct}%</div>
        <div class="sub">Classification correctness</div>
      </div>
      <div class="metric-c">
        <div class="lbl">Episodic Reward</div>
        <div class="val" style="color:var(--blue)">{final_reward:.3f}</div>
        <div class="sub">Range 0.000 – 1.000</div>
      </div>
      <div class="metric-c">
        <div class="lbl">Steps Used</div>
        <div class="val" style="color:var(--t1)">{obs.step_count}/5</div>
        <div class="sub">{"Max reached" if termination=="max_steps_reached" else "Concluded early"}</div>
      </div>
    </div>""")

    if success:
        st.balloons()

    # Ground truth vs agent comparison
    gt = env.current_task["ground_truth"]
    agent_final = next((e for e in reversed(log) if e["type"] == "final"), {})
    h('<div class="sh">Ground Truth vs. Agent Decision</div>')

    comparison = [
        ("Fraud Type",         gt.get("fraud_type","—"),         agent_final.get("fraud_type","—")),
        ("Risk Level",         gt.get("risk_level","—"),         agent_final.get("risk_level","—")),
        ("Recommended Action", gt.get("recommended_action","—"), agent_final.get("recommended_action","—")),
    ]
    for lbl, gt_val, ag_val in comparison:
        match   = gt_val == ag_val
        mc      = "var(--green)" if match else "var(--red)"
        verdict = "✓ Match" if match else "✗ Mismatch"
        h(f"""<div class="kv" style="padding:0.5rem 0">
          <span class="kk">{lbl}</span>
          <span style="flex:1;display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap">
            <span class="tag {TAG_MAP.get(gt_val,'tag-slate')}">{gt_val}</span>
            <span style="color:var(--t3);font-size:0.72rem">→ agent:</span>
            <span class="tag {TAG_MAP.get(ag_val,'tag-slate')}">{ag_val}</span>
          </span>
          <span style="font-size:0.7rem;font-weight:600;color:{mc};min-width:70px;text-align:right">{verdict}</span>
        </div>""")

    h('<div style="height:1rem"></div>')
    if st.button("Re-investigate same case", use_container_width=False):
        st.session_state["phase"] = "ready"
        st.rerun()