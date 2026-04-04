"""
Outreach Agent - Streamlit UI
"""

import streamlit as st
import os
import json
from openai import OpenAI
from profile_extractor import extract_profile
from research_agent import run_research_agent
from compose_agent import run_compose_agent

st.set_page_config(page_title="Outreach Agent", page_icon="📧", layout="wide")

st.title("📧 Outreach Agent")
st.markdown("Generate personalized outreach emails using AI")

# Sidebar for API keys
with st.sidebar:
    st.header("🔑 API Keys")
    openai_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
    perplexity_key = st.text_input("Perplexity API Key", type="password", value=os.getenv("PERPLEXITY_API_KEY", ""))
    
    if openai_key:
        os.environ["OPENAI_API_KEY"] = openai_key
    if perplexity_key:
        os.environ["PERPLEXITY_API_KEY"] = perplexity_key

# Check API keys
if not os.getenv("OPENAI_API_KEY") or not os.getenv("PERPLEXITY_API_KEY"):
    st.warning("⚠️ Enter your API keys in the sidebar to continue")
    st.stop()

# Initialize session state
if "step" not in st.session_state:
    st.session_state.step = 1
if "profile" not in st.session_state:
    st.session_state.profile = None
if "research" not in st.session_state:
    st.session_state.research = None
if "email" not in st.session_state:
    st.session_state.email = None

# Step indicator
col1, col2, col3 = st.columns(3)
col1.markdown(f"{'🟢' if st.session_state.step >= 1 else '⚪'} **Step 1: Profile**")
col2.markdown(f"{'🟢' if st.session_state.step >= 2 else '⚪'} **Step 2: Research**")
col3.markdown(f"{'🟢' if st.session_state.step >= 3 else '⚪'} **Step 3: Compose**")

st.divider()

# STEP 1: Profile Extractor
if st.session_state.step == 1:
    st.header("Step 1: Extract Your Profile")
    
    resume = st.text_area("📄 Paste your resume", height=300, placeholder="Paste your full resume here...")
    brief = st.text_area("📝 Your brief", height=100, placeholder="What are you looking for? How do you want to position yourself?")
    goal = st.radio("🎯 Outreach goal", ["networking", "job_inquiry", "network_for_job"], index=2)
    
    if st.button("Extract Profile", type="primary"):
        if not resume or not brief:
            st.error("Please fill in both resume and brief")
        else:
            with st.spinner("Extracting profile..."):
                client = OpenAI()
                profile = extract_profile(resume, brief, goal, client)
                
                st.session_state.profile = {
                    "headline": profile.headline,
                    "current_summary": profile.current_summary,
                    "technical_skills": profile.technical_skills,
                    "product_skills": profile.product_skills,
                    "unique_angles": profile.unique_angles,
                    "proof_points": [
                        {
                            "claim": p.claim,
                            "context": p.context,
                            "insight": p.insight,
                            "relevance": p.relevance,
                            "source_type": p.source_type,
                            "source_name": p.source_name,
                            "action_type": p.action_type
                        }
                        for p in profile.proof_points
                    ],
                    "looking_for": profile.looking_for,
                    "outreach_goal": profile.outreach_goal,
                    "search_angles": profile.search_angles
                }
                st.session_state.step = 2
                st.rerun()

# STEP 2: Research Agent
elif st.session_state.step == 2:
    st.header("Step 2: Research Company")
    
    # Show profile summary
    with st.expander("📋 Your Profile", expanded=False):
        st.json(st.session_state.profile)
    
    company = st.text_input("🏢 Company name to research", placeholder="e.g., Anthropic, Stripe, Notion")
    
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("← Back"):
            st.session_state.step = 1
            st.rerun()
    
    with col2:
        if st.button("Research Company", type="primary"):
            if not company:
                st.error("Please enter a company name")
            else:
                with st.spinner(f"Researching {company}... This may take a minute."):
                    client = OpenAI()
                    research = run_research_agent(company, st.session_state.profile, client)
                    
                    st.session_state.research = {
                        "company_name": research.company_name,
                        "website": research.website,
                        "what_they_do": research.what_they_do,
                        "recent_news": research.recent_news,
                        "hiring_signals": research.hiring_signals,
                        "tech_stack": research.tech_stack,
                        "personalization_hooks": research.personalization_hooks,
                        "sources": research.sources,
                        "confidence": research.confidence
                    }
                    st.session_state.step = 3
                    st.rerun()

# STEP 3: Compose Agent
elif st.session_state.step == 3:
    st.header("Step 3: Generate Email")
    
    # Show research summary
    with st.expander("🔍 Company Research", expanded=False):
        st.json(st.session_state.research)
    
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("← Back"):
            st.session_state.step = 2
            st.rerun()
    
    with col2:
        if st.button("Generate Email", type="primary"):
            with st.spinner("Composing email... (reasoning → drafting → filtering)"):
                client = OpenAI()
                email = run_compose_agent(
                    st.session_state.profile,
                    st.session_state.research,
                    st.session_state.profile.get("outreach_goal", "network_for_job"),
                    client
                )
                
                st.session_state.email = {
                    "subject_line": email.subject_line,
                    "body": email.body,
                    "personalization_used": email.personalization_used,
                    "confidence": email.confidence
                }
                st.rerun()
    
    # Show email if generated
    if st.session_state.email:
        st.divider()
        st.subheader("📧 Your Email")
        
        st.text_input("Subject", value=st.session_state.email["subject_line"], disabled=True)
        st.text_area("Body", value=st.session_state.email["body"], height=250, disabled=True)
        
        st.markdown(f"**Confidence:** {st.session_state.email['confidence']:.0%}")
        st.markdown(f"**Personalization used:** {', '.join(st.session_state.email['personalization_used'])}")
        
        # Copy button
        st.code(f"Subject: {st.session_state.email['subject_line']}\n\n{st.session_state.email['body']}", language=None)
        
        if st.button("🔄 Start Over"):
            st.session_state.step = 1
            st.session_state.profile = None
            st.session_state.research = None
            st.session_state.email = None
            st.rerun()
