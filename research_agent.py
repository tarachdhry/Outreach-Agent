"""
Research Agent - Component 2 of Outreach Agent

Purpose: Research a company and find personalization hooks
Pattern: Hybrid (Parallel for known queries + ReAct for hooks)
Tool: Perplexity API for web search
"""

import os
import json
import requests
from dataclasses import dataclass


@dataclass
class CompanyResearch:
    company_name: str
    website: str
    what_they_do: str
    recent_news: list[str]
    hiring_signals: str
    tech_stack: str
    personalization_hooks: list[str]
    sources: list[str]
    confidence: float


def search_perplexity(query: str) -> dict:
    url = "https://api.perplexity.ai/chat/completions"
    headers = {
        "Authorization": f"Bearer {os.getenv('PERPLEXITY_API_KEY')}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "sonar",
        "messages": [{"role": "user", "content": query + " Provide source URLs."}]
    }
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code != 200:
        return {"content": f"Error: {response.status_code}", "sources": []}
    data = response.json()
    return {
        "content": data["choices"][0]["message"]["content"],
        "sources": data.get("citations", [])
    }


SYNTHESIS_PROMPT = """
Synthesize these search results about {company_name} into structured data.

## SEARCH RESULTS

### Company Overview:
{result_overview}

### Recent News:
{result_news}

### Hiring/Careers:
{result_hiring}

### Tech Stack:
{result_tech}

## TASK
Return JSON:
{{
    "company_name": "{company_name}",
    "website": "main website URL",
    "what_they_do": "2-3 sentence summary",
    "recent_news": ["news item 1", "news item 2"],
    "hiring_signals": "summary of hiring activity",
    "tech_stack": "technologies they use/build",
    "sources": ["url1", "url2"]
}}
"""


HOOK_DISCOVERY_PROMPT = """
You are finding personalization hooks - specific connections between a user and a company.

## USER PROFILE
Headline: {headline}
Skills: {skills}
Looking for: {looking_for}
Proof points: {proof_points}

## COMPANY INFO
Company: {company_name}
What they do: {what_they_do}
Tech stack: {tech_stack}
Recent news: {recent_news}

## PREVIOUS SEARCH RESULTS (for hooks)
{previous_searches}

## YOUR TASK
Think: What specific connection exists between this user and this company?

If you have enough info to write 2-3 strong hooks, return:
{{
    "status": "done",
    "hooks": ["specific hook 1", "specific hook 2"],
    "reasoning": "why these hooks work"
}}

If you need more info, return:
{{
    "status": "search",
    "query": "specific search query to find connection",
    "reasoning": "what you're looking for"
}}

Strong hooks are:
- Specific (not generic like "you both care about AI")
- Evidence-based (tied to real facts)
- Relevant to user's goals

Think step by step, then return JSON.
"""


def run_research_agent(company_name: str, profile_context: dict, llm_client) -> CompanyResearch:
    all_sources = []
    
    # ===========================================
    # PHASE 1: Parallel searches (known queries)
    # ===========================================
    print("\n--- Phase 1: Parallel searches ---")
    
    queries = {
        "overview": f"{company_name} company what they do products services",
        "news": f"{company_name} funding news announcements 2024 2025",
        "hiring": f"{company_name} careers hiring open positions",
        "tech": f"{company_name} tech stack technology AI engineering"
    }
    
    results = {}
    for key, query in queries.items():
        print(f"  Searching: {key}")
        result = search_perplexity(query)
        results[key] = result["content"]
        all_sources.extend(result["sources"])
    
    # Synthesize base info
    print("\n--- Synthesizing base info ---")
    synthesis_prompt = SYNTHESIS_PROMPT.format(
        company_name=company_name,
        result_overview=results["overview"],
        result_news=results["news"],
        result_hiring=results["hiring"],
        result_tech=results["tech"]
    )
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=1500,
        messages=[{"role": "user", "content": synthesis_prompt}]
    )
    
    company_info = parse_json(response.choices[0].message.content)
    print(f"  Got: {company_info.get('what_they_do', 'N/A')[:50]}...")
    
    # ===========================================
    # PHASE 2: ReAct loop for hooks
    # ===========================================
    print("\n--- Phase 2: ReAct for personalization hooks ---")
    
    hook_searches = []
    max_hook_iterations = 3
    hooks = []
    
    for i in range(max_hook_iterations):
        print(f"\n  Iteration {i+1}:")
        
        hook_prompt = HOOK_DISCOVERY_PROMPT.format(
            headline=profile_context.get('headline', ''),
            skills=', '.join(profile_context.get('technical_skills', [])),
            looking_for=profile_context.get('looking_for', ''),
            proof_points=json.dumps(profile_context.get('proof_points', [])[:2]),
            company_name=company_name,
            what_they_do=company_info.get('what_they_do', ''),
            tech_stack=company_info.get('tech_stack', ''),
            recent_news=company_info.get('recent_news', []),
            previous_searches=json.dumps(hook_searches) if hook_searches else "None yet"
        )
        
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo",
            max_tokens=800,
            messages=[{"role": "user", "content": hook_prompt}]
        )
        
        hook_result = parse_json(response.choices[0].message.content)
        
        if hook_result.get("status") == "done":
            hooks = hook_result.get("hooks", [])
            print(f"  ✅ Found hooks: {hooks}")
            break
        
        elif hook_result.get("status") == "search":
            query = hook_result.get("query", "")
            print(f"  🔍 Searching: {query}")
            print(f"     Reasoning: {hook_result.get('reasoning', 'N/A')}")
            
            search_result = search_perplexity(query)
            all_sources.extend(search_result["sources"])
            
            hook_searches.append({
                "query": query,
                "result": search_result["content"][:500]
            })
        
        else:
            print(f"  ⚠️ Unexpected response, continuing...")
    
    if not hooks:
        hooks = ["No strong hooks found - consider generic outreach"]
    
    # ===========================================
    # FINAL OUTPUT
    # ===========================================
    unique_sources = list(set(all_sources))[:10]
    
    return CompanyResearch(
        company_name=company_info.get("company_name", company_name),
        website=company_info.get("website", ""),
        what_they_do=company_info.get("what_they_do", ""),
        recent_news=company_info.get("recent_news", []),
        hiring_signals=company_info.get("hiring_signals", ""),
        tech_stack=company_info.get("tech_stack", ""),
        personalization_hooks=hooks,
        sources=unique_sources,
        confidence=0.8 if hooks else 0.4
    )


def parse_json(text: str) -> dict:
    try:
        if "```json" in text:
            json_str = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            json_str = text.split("```")[1].split("```")[0]
        else:
            start = text.find("{")
            end = text.rfind("}") + 1
            json_str = text[start:end]
        return json.loads(json_str.strip())
    except:
        return {}


if __name__ == "__main__":
    print("Research Agent module loaded.")
