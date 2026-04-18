import json
from datetime import datetime
import streamlit as st
from api_clients import groq_client, hindsight_client, MEMORY_BANK_ID, MODEL_NAME

def run_cascadeflow(raw_intel, source_type="manual"):
    if not groq_client:
        st.error("Groq client not initialized. Check API Key.")
        return

    with st.status("CascadeFlow Pipeline Running...", expanded=True) as status:
        # STAGE 1: EXTRACTION
        st.write("⚙️ Stage 1: Extracting...")
        prompt = f"""You are an intelligence extraction engine. Extract the following fields as valid JSON only. No preamble.
        {{
          "competitor": "string (company name, or 'Unknown')",
          "category": "one of ['pricing','product','hiring','partnership','funding','legal','other']",
          "date_mentioned": "string (ISO date if found, else null)",
          "key_claims": ["list of max 3 strings, each under 15 words"],
          "sentiment": "one of ['positive','negative','neutral']",
          "threat_level": integer 1-5,
          "summary": "string under 30 words"
        }}
        Text to analyze: {raw_intel}"""

        metadata = {
            "competitor": "Unknown", "category": "other", "date_mentioned": None,
            "key_claims": [], "sentiment": "neutral", "threat_level": 1, "summary": "N/A"
        }

        try:
            chat_completion = groq_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=MODEL_NAME,
                response_format={"type": "json_object"},
                temperature=0.1
            )
            extracted = json.loads(chat_completion.choices[0].message.content)
            metadata.update(extracted)
        except Exception as e:
            st.warning(f"Extraction failed, using safe defaults. ({e})")

        # STAGE 2: ENRICHMENT
        st.write("⚡ Stage 2: Enriching...")
        metadata["ingestion_timestamp"] = datetime.utcnow().isoformat()
        metadata["source_type"] = source_type
        metadata["word_count"] = len(raw_intel.split())
        metadata["cascade_version"] = "1.0"

        # STAGE 3: ROUTING + STORAGE
        st.write("💾 Stage 3: Storing...")
        payload = f"CASCADE_METADATA::{json.dumps(metadata)}\n\nRAW_CONTENT::\n{raw_intel}"

        try:
            if hindsight_client:
                hindsight_client.retain(bank_id=MEMORY_BANK_ID, content=payload)
            else:
                raise Exception("Hindsight client is unavailable.")
        except Exception as e:
            st.session_state.backup_memory.append(payload)
            st.warning(f"Cloud overloaded. Saved to local backup memory. ({e})")

        st.session_state.cascade_log.append(metadata)
        status.update(label="CascadeFlow Complete!", state="complete", expanded=False)

    # Display Summary Card
    st.markdown(f"""
    <div class="intel-card">
        <h4 style="margin-top:0;">Extraction Summary</h4>
        <p><strong>Competitor:</strong> {metadata.get('competitor')} <span class="badge badge-{metadata.get('category', 'other')}">{metadata.get('category')}</span></p>
        <p><strong>Threat Level:</strong> {metadata.get('threat_level')}/5</p>
        <p><strong>Sentiment:</strong> {metadata.get('sentiment').capitalize()}</p>
        <p><em>{metadata.get('summary')}</em></p>
    </div>
    """, unsafe_allow_html=True)