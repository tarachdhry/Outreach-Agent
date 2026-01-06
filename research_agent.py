"""
Research Agent - Component 2 of Outreach Agent

Purpose: Research a company and find personalization hooks
Pattern: ReAct (Think → Act → Observe → Loop)
Tool: Perplexity API for web search
"""

import os
import json
import requests
from dataclasses import dataclass


# ============================================================
# SCHEMAS
# ============================================================

@dataclass
class CompanyResearch:
    """Output from Research Agent."""
    company_name: str
    website: str
    what_they_do: str
    recent_news: list[str]
    hiring_signals: str
    tech_stack: str
    personalization_hooks: list[str]  # Connections to user's profile
    sources: list[str]
    confidence: float  # 0-1


# ============================================================
# PERPLEXITY SEARCH TOOL
# ============================================================

def search_perplexity(query: str) -> dict:
    """Call Perplexity API and return response with citations."""
    
    url = "https://api.perplexity.ai/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {os.getenv('PERPLEXITY_API_KEY')}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "sonar",
        "messages": [
            {"role": "user", "content": query + " Provide source URLs for your claims."}
        ]
    }
    
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code != 200:
        return {"content": f"Error: {response.status_code}", "sources": []}
    
    data = response.json()
    content = data["choices"][0]["message"]["content"]
    citations = data.get("citations", [])
    
    return {
        "content": content,
        "sources": citations
    }
# ============================================================
# REACT PROMPT
# ============================================================

REACT_SYSTEM_PROMPT = """
You are a research agent. Your goal is to gather information about a company to help write a personalized outreach email.

You have access to a SEARCH tool. Use it to find information.

## USER PROFILE CONTEXT
{profile_context}

## TARGET COMPANY
{company_name}

## YOUR TASK
Research this company and find:
1. What they do (products, services)
2. Recent news (funding, launches, announcements)
3. Hiring signals (open roles, growth)
4. Tech/product focus (what are they building)
5. Personalization hooks (connections to the user's profile - use the search_angles)

## HOW TO WORK

Use this format for each step:

THOUGHT: What do I need to find out next?
ACTION: SEARCH["your search query here"]
OBSERVATION: (I will provide the search results)

When you have enough information, use:

THOUGHT: I have enough information.
ACTION: FINISH
OUTPUT: (provide your final JSON output)

## OUTPUT FORMAT (when finishing)

Return this JSON structure:
{{
    "company_name": "string",
    "website": "string",
    "what_they_do": "string (2-3 sentences)",
    "recent_news": ["string", "string"],
    "hiring_signals": "string",
    "tech_stack": "string",
    "personalization_hooks": ["string", "string"],
    "sources": ["url1", "url2"],
    "confidence": 0.0 to 1.0
}}

## RULES
- Maximum 5 searches
- Focus searches on finding connections to user's profile
- Be specific in search queries
- Always cite sources

Begin!
"""


# ============================================================
# REACT LOOP
# ============================================================

def run_research_agent(company_name: str, profile_context: dict, llm_client) -> CompanyResearch:
    """
    Run ReAct loop to research a company.
    
    Args:
        company_name: Name of company to research
        profile_context: Dict from Profile Extractor (includes search_angles)
        llm_client: OpenAI client
    
    Returns:
        CompanyResearch object
    """
    
    # Format profile context for prompt
    profile_str = f"""
    Headline: {profile_context.get('headline', '')}
    Looking for: {profile_context.get('looking_for', '')}
    Technical skills: {', '.join(profile_context.get('technical_skills', []))}
    Search angles: {', '.join(profile_context.get('search_angles', []))}
    """
    
    system_prompt = REACT_SYSTEM_PROMPT.format(
        profile_context=profile_str,
        company_name=company_name
    )
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Research {company_name}. Start with your first THOUGHT."}
    ]
    
    max_iterations = 5
    iteration = 0
    
    while iteration < max_iterations:
        iteration += 1
        print(f"\n--- Iteration {iteration} ---")
        
        # Get LLM response
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo",
            max_tokens=3000,
            messages=messages
        )
        
        assistant_message = response.choices[0].message.content
        print(f"Agent: {assistant_message[:200]}...")
        
        messages.append({"role": "assistant", "content": assistant_message})
        
        # Check if agent wants to finish
        if "ACTION: FINISH" in assistant_message:
            print("\nAgent finished research.")
            break
        
        # Extract search query
        if 'ACTION: SEARCH["' in assistant_message:
            start = assistant_message.find('ACTION: SEARCH["') + len('ACTION: SEARCH["')
            end = assistant_message.find('"]', start)
            query = assistant_message[start:end]
            
            print(f"Searching: {query}")
            
            # Call Perplexity
            search_result = search_perplexity(query)

            print(f"Got results: {search_result['content'][:100]}...")
            print(f"Sources: {search_result['sources']}")

            # Add observation to messages
            messages.append({
                "role": "user", 
                "content": f"OBSERVATION: {search_result['content']}\n\nSOURCES: {search_result['sources']}"
            })
            
        else:
            # No valid action, prompt to continue
            messages.append({
                "role": "user",
                "content": "Please provide your next THOUGHT and ACTION."
            })
    
    # Extract final output - find the assistant message with ACTION: FINISH
    final_message = None
    for msg in reversed(messages):
        if msg["role"] == "assistant" and "ACTION: FINISH" in msg["content"]:
            final_message = msg["content"]
            break

    if not final_message:
        final_message = ""

    print("DEBUG FINAL MESSAGE:")
    print(final_message)
    print("END DEBUG")
    
    # Parse JSON from output
    try:
        if "OUTPUT:" in final_message:
            json_str = final_message.split("OUTPUT:")[1].strip()
        elif "```json" in final_message:
            json_str = final_message.split("```json")[1].split("```")[0]
        elif "```" in final_message:
            json_str = final_message.split("```")[1].split("```")[0]
        else:
            # Try to find JSON object
            start = final_message.find("{")
            end = final_message.rfind("}") + 1
            json_str = final_message[start:end]
        
        data = json.loads(json_str.strip())
        
        return CompanyResearch(
            company_name=data.get("company_name", company_name),
            website=data.get("website", ""),
            what_they_do=data.get("what_they_do", ""),
            recent_news=data.get("recent_news", []),
            hiring_signals=data.get("hiring_signals", ""),
            tech_stack=data.get("tech_stack", ""),
            personalization_hooks=data.get("personalization_hooks", []),
            sources=data.get("sources", []),
            confidence=data.get("confidence", 0.5)
        )
    except Exception as e:
        print(f"Error parsing output: {e}")
        return CompanyResearch(
            company_name=company_name,
            website="",
            what_they_do="Research incomplete",
            recent_news=[],
            hiring_signals="",
            tech_stack="",
            personalization_hooks=[],
            sources=[],
            confidence=0.0
        )


if __name__ == "__main__":
    print("Research Agent module loaded.")
