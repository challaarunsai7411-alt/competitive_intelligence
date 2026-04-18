import json
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import streamlit as st
from api_clients import groq_client, hindsight_client, MEMORY_BANK_ID, MODEL_NAME

def scrape_url(url):
    try:
        res = requests.get(url, timeout=10, headers={'User-Agent': 'Mozilla/5.0'})
        res.raise_for_status()
        soup = BeautifulSoup(res.text, 'html.parser')
        text = soup.get_text(separator='\n', strip=True)[:5000]
        return text
    except Exception as e:
        st.error(f"Failed to scrape URL: {e}")
        return None

@st.cache_data(ttl=300)
def get_competitor_profile(name):
    if not groq_client: return {}
    recall_results = []
    try:
        if hindsight_client:
            recall_results = hindsight_client.recall(bank_id=MEMORY_BANK_ID, query=f"Everything about {name}")
    except Exception:
        pass
    
    context = "\n".join([str(r) for r in recall_results]) if recall_results else "\n\n".join(st.session_state.backup_memory)
    if not context or context.isspace(): context = "No intel available yet."

    # --- THE FIX: SAFETY VALVE FOR TOKEN LIMITS ---
    max_chars = 15000 # Roughly 3,500 tokens, well under the 8k limit
    if len(context) > max_chars:
        context = context[:max_chars] + "\n...[TRUNCATED DUE TO TOKEN LIMITS]"

    prompt = f"""
    Based ONLY on the context, generate a profile for {name} as valid JSON:
    {{
      "overview": "string", "current_pricing": "string",
      "recent_moves": ["list"], "strengths": ["list"], "weaknesses": ["list"],
      "threat_level": integer 1-5, "recommended_response": "string"
    }}
    Context: {context}
    """
    try:
        comp = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}], model=MODEL_NAME, response_format={"type": "json_object"}
        )
        return json.loads(comp.choices[0].message.content)
    except Exception as e:
        st.error(f"Profile generation failed: {e}")
        return {}

def build_battlecard(competitor_name):
    if not groq_client: return {}
    context = ""
    try:
        if hindsight_client:
            res = hindsight_client.recall(bank_id=MEMORY_BANK_ID, query=competitor_name)
            context = "\n".join([str(r) for r in res])
    except Exception:
        context = "\n\n".join(st.session_state.backup_memory)
        
    if not context.strip(): context = "No data."

    # --- THE FIX: SAFETY VALVE FOR TOKEN LIMITS ---
    max_chars = 15000
    if len(context) > max_chars:
        context = context[:max_chars] + "\n...[TRUNCATED DUE TO TOKEN LIMITS]"

    prompt = f"""
    Generate a battlecard for {competitor_name} in EXACT JSON:
    {{
      "competitor": "{competitor_name}", "our_strengths": ["list 3-5"], "their_weaknesses": ["list 3-5"],
      "objection_responses": [{{"objection": "str", "response": "str"}}],
      "deal_killers": ["list 2-3"], "win_themes": ["list 3"], "one_line_pitch": "str"
    }}
    Context: {context}
    """
    try:
        comp = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}], model=MODEL_NAME, response_format={"type": "json_object"}
        )
        return json.loads(comp.choices[0].message.content)
    except Exception:
        return {}

def send_slack_digest(webhook_url):
    recent = [log for log in st.session_state.cascade_log 
              if datetime.fromisoformat(log["ingestion_timestamp"]) > datetime.utcnow() - timedelta(days=7)]
    if not recent:
        st.warning("No intel in the last 7 days to send.")
        return

    blocks = [{"type": "header", "text": {"type": "plain_text", "text": "🕵️ Weekly Competitive Intel Digest"}}, {"type": "divider"}]
    for log in recent[:5]:
        claims = "\n".join([f"• {c}" for c in log.get("key_claims", [])])
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"*{log.get('competitor')}* (Threat: {log.get('threat_level')}/5)\n{claims}"}
        })
        
    blocks.append({"type": "divider"})
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} | Powered by CascadeFlow"}]})
    
    try:
        res = requests.post(webhook_url, json={"blocks": blocks})
        res.raise_for_status()
        st.toast("✅ Digest sent to Slack successfully!")
    except Exception as e:
        st.error(f"Failed to send to Slack: {e}")