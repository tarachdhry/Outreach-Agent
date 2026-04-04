# Outreach Agent

🔗 **[Try it live](https://outreach-agent-fujmubf57chwwtpuhblkn2.streamlit.app/)**

An AI-powered tool that generates personalized job outreach emails.
The problem: Writing cold emails is tedious. You have to research each company, figure out what's relevant about your background, and craft a message that doesn't sound generic. Most people either send the same template everywhere or spend 30+ minutes per email.
What this does: Takes your resume + a target company → outputs a personalized email in ~2 minutes.


## Architecture

Multi-agentic orchestration system with three specialized agents.

![Orchestrator Flow](outreach_agent_orchestrator_flow.png)

## Features

### 1. Profile Extractor
- **Purpose:** Extract structured profile context from resume + brief
- **Pattern:** One-shot LLM call
- **Output:** Skills, proof points (tagged by source), unique angles, search angles

### 2. Research Agent
- **Purpose:** Research a company and find personalization hooks
- **Pattern:** Hybrid (Parallel for known queries + ReAct for hooks)
- **Tool:** Perplexity API for web search
- **Output:** Company info, recent news, hiring signals, personalization hooks

### 3. Compose Agent
- **Purpose:** Write personalized outreach email
- **Pattern:** Reasoning → Draft → So What Filter → Revise
- **Output:** Subject line + email body with confidence score

## Tech Stack

- **Language:** Python
- **LLM:** OpenAI GPT-4 Turbo
- **Search:** Perplexity API
- **UI:** Streamlit
- **Deployment:** Streamlit Cloud

## How to Run

### Prerequisites
- Python 3.10+
- OpenAI API key
- Perplexity API key

### Local Setup
```bash
git clone https://github.com/tarachdhry/Outreach-Agent.git
cd Outreach-Agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Set API Keys
```bash
export OPENAI_API_KEY="sk-your-key"
export PERPLEXITY_API_KEY="pplx-your-key"
```

### Run

**Terminal version:**
```bash
python main.py
```

**Streamlit UI:**
```bash
streamlit run app.py
```

## Files

| File | Description |
|------|-------------|
| `main.py` | Orchestrator - runs all 3 agents in sequence |
| `profile_extractor.py` | Extracts structured profile from resume |
| `research_agent.py` | Researches company using Perplexity |
| `compose_agent.py` | Writes personalized email with self-critique |
| `app.py` | Streamlit UI |

## License

MIT
