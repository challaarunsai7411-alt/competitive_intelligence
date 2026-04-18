import json
from datetime import datetime, timedelta
import streamlit as st
import pandas as pd
import plotly.express as px

# Import from our modular files
from config import init_session_state, inject_css
from api_clients import groq_client, hindsight_client, MEMORY_BANK_ID, MODEL_NAME
from cascadeflow import run_cascadeflow
from helpers import scrape_url, get_competitor_profile, build_battlecard, send_slack_digest

st.set_page_config(page_title="IntelCore — Competitive Intelligence", page_icon="🕵️", layout="wide", initial_sidebar_state="expanded")

# Initialize state and inject CSS
init_session_state()
inject_css()

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("""
    <div style="background:var(--bg-elevated); padding:10px; border-radius:10px; border:1px solid var(--border-subtle); display:flex; align-items:center; gap:10px; margin-bottom:15px;">
        <div style="background:linear-gradient(135deg, #6C63FF, #00D4AA); color:white; font-family:'Syne'; font-weight:800; padding:5px 10px; border-radius:6px;">IC</div>
        <div>
            <div style="font-family:'Syne'; font-weight:700; color:var(--text-primary);">IntelCore v2.0</div>
            <div style="font-size:0.7rem; color:var(--text-secondary);">Powered by CascadeFlow</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.divider()
    st.subheader("Memory Status")
    n_items = len(st.session_state.cascade_log)
    comps = len(set(x.get("competitor") for x in st.session_state.cascade_log if x.get("competitor") != "Unknown"))
    
    status_color = "#00D4AA" if hindsight_client else "#FFB800"
    status_text = "Hindsight Cloud Connected" if hindsight_client else "Local Fallback Active"
    
    st.markdown(f"""
    <div style="display:flex; align-items:center; gap:8px; margin-bottom:10px;">
        <div style="width:10px; height:10px; border-radius:50%; background:{status_color}; box-shadow:0 0 10px {status_color};"></div>
        <span style="font-size:0.8rem; color:var(--text-secondary);">{status_text}</span>
    </div>
    <ul style="color:var(--text-primary); font-size:0.85rem; padding-left:20px;">
        <li>{n_items} intel items stored</li>
        <li>{comps} unique competitors tracked</li>
    </ul>
    """, unsafe_allow_html=True)
    
    st.divider()
    st.subheader("CascadeFlow Log")
    if not st.session_state.cascade_log:
        st.markdown("<p style='font-size:0.8rem; color:var(--text-secondary);'>No intel ingested yet.</p>", unsafe_allow_html=True)
    else:
        for log in reversed(st.session_state.cascade_log[-5:]):
            pct = (log.get("threat_level", 1) / 5) * 100
            st.markdown(f"""
            <div style="margin-bottom:12px;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <span style="font-size:0.85rem; font-weight:600;">{log.get('competitor')}</span>
                    <span class="badge badge-{log.get('category')}">{log.get('category')}</span>
                </div>
                <div class="threat-bar-container"><div class="threat-bar-fill" style="width:{pct}%;"></div></div>
            </div>
            """, unsafe_allow_html=True)
            
    st.divider()
    st.markdown("<div style='text-align:center; font-size:0.7rem; color:var(--text-secondary);'>Built for Hackathon 2025<br>Powered by Groq & Vectorize</div>", unsafe_allow_html=True)

# --- HEADER & METRICS ---
st.markdown('''
  <div class="intelcore-header">IntelCore</div>
  <div class="intelcore-sub">Competitive Intelligence · Powered by CascadeFlow</div>
''', unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
logs = st.session_state.cascade_log

tot_items = len(logs)
uni_comps = len(set(x.get("competitor") for x in logs if x.get("competitor") != "Unknown"))
max_threat = max([x.get("threat_level", 0) for x in logs]) if logs else 0
week_ago = datetime.utcnow() - timedelta(days=7)
week_count = sum(1 for x in logs if datetime.fromisoformat(x.get("ingestion_timestamp")) > week_ago)

m1.markdown(f'<div class="metric-card"><div class="metric-value">{tot_items}</div><div class="metric-label">Total Items</div></div>', unsafe_allow_html=True)
m2.markdown(f'<div class="metric-card"><div class="metric-value">{uni_comps}</div><div class="metric-label">Competitors</div></div>', unsafe_allow_html=True)
m3.markdown(f'<div class="metric-card"><div class="metric-value">{max_threat}/5</div><div class="metric-label">Max Threat</div></div>', unsafe_allow_html=True)
m4.markdown(f'<div class="metric-card"><div class="metric-value">{week_count}</div><div class="metric-label">Intel This Week</div></div>', unsafe_allow_html=True)

st.write("")

# --- TABS ---
t_feed, t_prof, t_battle, t_trends, t_alerts = st.tabs(["🧠 Intel Feed", "📊 Profiles", "⚔️ Battlecards", "📈 Trends", "🔔 Alerts"])

# 1. INTEL FEED
with t_feed:
    col_ingest, col_chat = st.columns([1, 2], gap="large")
    with col_ingest:
        st.markdown("### Ingest Intelligence")
        url_input = st.text_input("Auto-Ingest from URL:")
        if st.button("Scrape URL"):
            if url_input:
                with st.spinner("Scraping..."):
                    text = scrape_url(url_input)
                    if text:
                        st.session_state.scraped_text_buffer = text
                        st.success("Scraped successfully! Ready for CascadeFlow.")
                        
        raw_intel = st.text_area("Raw Intel Content:", value=st.session_state.scraped_text_buffer, height=200)
        if st.button("Process via CascadeFlow", use_container_width=True):
            if raw_intel:
                source = "url" if st.session_state.scraped_text_buffer and st.session_state.scraped_text_buffer in raw_intel else "manual"
                run_cascadeflow(raw_intel, source_type=source)
                st.session_state.scraped_text_buffer = ""
            else:
                st.warning("Please provide text to process.")
                
    with col_chat:
        st.markdown("### Agent Chat")
        deep_mode = st.toggle("🎯 Deep Analysis Mode (Multi-Agent Bull/Bear)")
        chat_container = st.container(height=400)
        with chat_container:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]): st.markdown(msg["content"])
        
        col_clear, _ = st.columns([1, 4])
        if col_clear.button("Clear Conversation"):
            st.session_state.messages = []
            st.rerun()

        if question := st.chat_input("Ask IntelCore..."):
            st.session_state.messages.append({"role": "user", "content": question})
            with chat_container:
                with st.chat_message("user"): st.markdown(question)
                with st.chat_message("assistant"):
                    with st.spinner("Recalling memory..."):
                        recall_results = []
                        if hindsight_client:
                            try: recall_results = hindsight_client.recall(bank_id=MEMORY_BANK_ID, query=question)
                            except: pass
                                
                        st.session_state.last_recall_results = recall_results
                        memory_context = "\n".join([str(r) for r in recall_results]) if recall_results else "\n\n".join(st.session_state.backup_memory)
                        if not memory_context.strip(): memory_context = "No intel available."

                        if not deep_mode:
                            system_prompt = f"You are IntelCore, an elite Competitive Intelligence Agent. Use this memory to answer: {memory_context}. Do not use $ symbol, use USD."
                            messages = [{"role": "system", "content": system_prompt}] + st.session_state.messages
                            try:
                                comp = groq_client.chat.completions.create(messages=messages, model=MODEL_NAME)
                                response = comp.choices[0].message.content.replace("$", "USD")
                                st.markdown(response)
                                st.session_state.messages.append({"role": "assistant", "content": response})
                            except Exception as e: st.error(f"Chat failed: {e}")
                        else:
                            st.write("*Running Multi-Agent Synthesis...*")
                            try:
                                bull_sys = f"You are an optimistic analyst. Argue why this competitor is a SERIOUS THREAT. 3 bullets max. Memory: {memory_context}"
                                bull_comp = groq_client.chat.completions.create(messages=[{"role":"system","content":bull_sys},{"role":"user","content":question}], model=MODEL_NAME)
                                bear_sys = f"You are a skeptical analyst. Argue why this competitor is WEAK. 3 bullets max. Memory: {memory_context}"
                                bear_comp = groq_client.chat.completions.create(messages=[{"role":"system","content":bear_sys},{"role":"user","content":question}], model=MODEL_NAME)
                                
                                bull_res = bull_comp.choices[0].message.content
                                bear_res = bear_comp.choices[0].message.content
                                
                                synth_sys = f"You are a Chief Strategy Officer. Synthesize a balanced recommendation. State: net threat level (1-5), key action item."
                                user_synth = f"Bull:\n{bull_res}\n\nBear:\n{bear_res}\n\nQuestion: {question}"
                                synth_comp = groq_client.chat.completions.create(messages=[{"role":"system","content":synth_sys},{"role":"user","content":user_synth}], model=MODEL_NAME)
                                synth_res = synth_comp.choices[0].message.content
                                
                                c1, c2, c3 = st.columns(3)
                                with c1: st.markdown("##### 🟢 Bull Case\n" + bull_res)
                                with c2: st.markdown("##### 🔴 Bear Case\n" + bear_res)
                                with c3: st.markdown("##### ⚖️ Synthesis\n" + synth_res)
                                
                                st.session_state.messages.append({"role": "assistant", "content": f"**Bull Case:**\n{bull_res}\n\n**Bear Case:**\n{bear_res}\n\n**Synthesis:**\n{synth_res}"})
                            except Exception as e: st.error(f"Deep Analysis failed: {e}")

                    num_results = len(st.session_state.last_recall_results)
                    conf = "🟢 High Confidence" if num_results >= 3 else ("🟡 Medium Confidence" if num_results == 2 else "🔴 Low Confidence — limited intel available")
                    with st.expander(f"📎 Sources Used ({conf})"):
                        for res in st.session_state.last_recall_results:
                            r_str = str(res)
                            if "CASCADE_METADATA::" in r_str:
                                try:
                                    meta_str = r_str.split("CASCADE_METADATA::")[1].split("RAW_CONTENT::")[0].strip()
                                    meta = json.loads(meta_str)
                                    st.markdown(f"**{meta.get('competitor')}** <span class='badge badge-{meta.get('category')}'>{meta.get('category')}</span> — {meta.get('ingestion_timestamp')[:10]}", unsafe_allow_html=True)
                                except: st.caption(r_str[:100])
                            else: st.caption(r_str[:100])

# 2. PROFILES
with t_prof:
    st.markdown("### Competitor Profiles")
    all_comps = list(set(x.get("competitor") for x in st.session_state.cascade_log if x.get("competitor") != "Unknown"))
    if not all_comps: st.info("No competitors tracked yet. Feed intel to CascadeFlow first.")
    else:
        sel_comp = st.selectbox("View Profile For:", all_comps)
        if sel_comp:
            with st.spinner(f"Generating profile for {sel_comp}..."):
                profile = get_competitor_profile(sel_comp)
            if profile:
                c1, c2, c3 = st.columns(3)
                c1.metric("Threat Level", f"{profile.get('threat_level', 0)}/5")
                c2.metric("Recent Moves", len(profile.get("recent_moves", [])))
                c3.metric("Key Strengths", len(profile.get("strengths", [])))
                
                pt1, pt2, pt3, pt4 = st.tabs(["Overview", "Recent Moves", "SWOT", "Playbook"])
                with pt1:
                    st.markdown(f"**Overview:** {profile.get('overview', 'N/A')}\n\n**Pricing:** {profile.get('current_pricing', 'N/A')}")
                with pt2:
                    for move in profile.get("recent_moves", []): st.markdown(f"- {move}")
                with pt3:
                    sc1, sc2 = st.columns(2)
                    with sc1:
                        st.markdown("#### 💪 Strengths")
                        for s in profile.get("strengths", []): st.markdown(f"- {s}")
                    with sc2:
                        st.markdown("#### 📉 Weaknesses")
                        for w in profile.get("weaknesses", []): st.markdown(f"- {w}")
                with pt4:
                    st.markdown("#### 🎯 Recommended Response")
                    st.info(profile.get("recommended_response", "N/A"))

# 3. BATTLECARDS
with t_battle:
    st.markdown("### Battlecard Generator")
    if not all_comps: st.info("No competitors available.")
    else:
        target_comp = st.selectbox("Target Competitor:", all_comps, key="battle_comp")
        if st.button("Generate Battlecard", type="primary"):
            with st.spinner("Synthesizing battlecard..."):
                card = build_battlecard(target_comp)
                if card:
                    st.markdown(f"## ⚔️ {card.get('competitor')} Battlecard")
                    st.caption(f"**Pitch:** {card.get('one_line_pitch')}")
                    bc1, bc2 = st.columns(2)
                    with bc1:
                        st.markdown("### Our Strengths")
                        for s in card.get("our_strengths", []): st.markdown(f"✅ {s}")
                    with bc2:
                        st.markdown("### Their Weaknesses")
                        for w in card.get("their_weaknesses", []): st.markdown(f"❌ {w}")
                        
                    st.markdown("### 🛡️ Objection Handling")
                    for obj in card.get("objection_responses", []):
                        st.markdown(f"**They say:** {obj.get('objection')}\n\n**We say:** {obj.get('response')}\n\n---")
                    
                    st.markdown("### ⚠️ Deal Killers")
                    for dk in card.get("deal_killers", []): st.error(dk)
                    st.markdown("### 🏆 Win Themes")
                    for wt in card.get("win_themes", []): st.success(wt)
                    
                    md_text = f"# Battlecard: {card.get('competitor')}\n\n**Pitch:** {card.get('one_line_pitch')}\n\n## Our Strengths\n"
                    md_text += "".join([f"- {s}\n" for s in card.get("our_strengths", [])])
                    md_text += "\n## Their Weaknesses\n"
                    md_text += "".join([f"- {w}\n" for w in card.get("their_weaknesses", [])])
                    st.download_button("Download .MD", data=md_text, file_name=f"battlecard_{target_comp}.md", mime="text/markdown")

# 4. TRENDS
# 4. TRENDS
with t_trends:
    st.markdown("### Intelligence Trends")
    if not logs: st.info("No data to plot.")
    else:
        df = pd.DataFrame(logs)
        df['date'] = pd.to_datetime(df['ingestion_timestamp']).dt.date
        
        # FIX 1: Force sentiment text to lowercase so the AI's capitalization doesn't break the math!
        df['sentiment_score'] = df['sentiment'].astype(str).str.lower().map({"positive": 1, "neutral": 0, "negative": -1}).fillna(0)
        
        # Ensure word_count has a fallback size so dots never render invisibly small
        df['word_count'] = df['word_count'].fillna(20)
        
        min_date, max_date = df['date'].min(), df['date'].max()
        dates = st.date_input("Date Range:", [min_date, max_date], min_value=min_date, max_value=max_date)
        
        if len(dates) == 2:
            f_df = df.loc[(df['date'] >= dates[0]) & (df['date'] <= dates[1])]
            if not f_df.empty:
                tc1, tc2 = st.columns(2)
                with tc1:
                    # FIX 2: Added markers=True so single-day test data actually shows up as dots!
                    fig1 = px.line(f_df.groupby(['date','competitor'])['threat_level'].mean().reset_index(), 
                                   x='date', y='threat_level', color='competitor', 
                                   title='Threat Level over Time', markers=True)
                    fig1.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color='#F0EFF8')
                    st.plotly_chart(fig1, use_container_width=True)
                with tc2:
                    fig2 = px.bar(f_df['competitor'].value_counts().reset_index(), 
                                  x='competitor', y='count', title='Intel Volume', color='count')
                    fig2.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color='#F0EFF8')
                    st.plotly_chart(fig2, use_container_width=True)
                    
                # The Scatter Plot
                fig3 = px.scatter(f_df, x='sentiment_score', y='threat_level', size='word_count', 
                                  color='category', hover_data=['competitor', 'summary'], 
                                  title='Sentiment vs Threat Level')
                fig3.update_xaxes(range=[-1.5, 1.5], tickvals=[-1, 0, 1], ticktext=["Negative", "Neutral", "Positive"])
                fig3.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color='#F0EFF8')
                st.plotly_chart(fig3, use_container_width=True)
            else: st.warning("No data in selected date range.")
# 5. ALERTS
with t_alerts:
    st.markdown("### Proactive Alerts")
    if st.button("🔍 Analyze What Changed This Week"):
        if not groq_client: st.error("Groq client not initialized.")
        else:
            with st.spinner("Analyzing 7-day delta..."):
                week_ago = datetime.utcnow() - timedelta(days=7)
                this_week = [str(log) for log in logs if datetime.fromisoformat(log["ingestion_timestamp"]) > week_ago]
                prior = [str(log) for log in logs if datetime.fromisoformat(log["ingestion_timestamp"]) <= week_ago]
                        
                sys_prompt = f"""
                Identify: 1. NEW this week 2. CHANGED 3. SURPRISING 4. Actions
                JSON: {{"new":["..."],"changed":["..."],"surprising":["..."],"actions":["..."]}}
                This week: {" | ".join(this_week)} | Prior: {" | ".join(prior)}
                """
                try:
                    comp = groq_client.chat.completions.create(messages=[{"role": "user", "content": sys_prompt}], model=MODEL_NAME, response_format={"type": "json_object"})
                    delta = json.loads(comp.choices[0].message.content)
                    
                    st.markdown("#### 🟢 New Findings")
                    for x in delta.get("new", []): st.info(x)
                    st.markdown("#### 🟡 Changed Context")
                    for x in delta.get("changed", []): st.warning(x)
                    st.markdown("#### 🔴 Surprising / Urgent")
                    for x in delta.get("surprising", []): st.error(x)
                    st.markdown("#### 🔵 48-Hour Action Plan")
                    for x in delta.get("actions", []): st.success(x)
                except Exception as e: st.error(f"Analysis failed: {e}")
                    
    st.divider()
    st.markdown("### Send Weekly Digest")
    webhook = st.text_input("Slack Webhook URL:", value=st.session_state.slack_webhook)
    if webhook: st.session_state.slack_webhook = webhook
    if st.button("📤 Send to Slack"):
        if webhook:
            with st.spinner("Sending..."): send_slack_digest(webhook)
        else: st.warning("Enter a valid Webhook URL first.")

    digest_text = "WEEKLY DIGEST\n\n"
    for log in [l for l in logs if datetime.fromisoformat(l["ingestion_timestamp"]) > datetime.utcnow() - timedelta(days=7)]:
        digest_text += f"{log.get('competitor')} - Threat: {log.get('threat_level')}\n{log.get('summary')}\n\n"
        
    st.download_button("Download Digest (.txt)", data=digest_text, file_name=f"digest_{datetime.utcnow().date()}.txt")