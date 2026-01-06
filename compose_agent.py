"""
Compose Agent - Component 3 of Outreach Agent

Purpose: Write personalized outreach email
Pattern: Reflexion (Draft → Critique → Revise)
"""

import json
from dataclasses import dataclass


@dataclass
class OutreachEmail:
    subject_line: str
    body: str
    personalization_used: list[str]
    confidence: float


COMPOSE_PROMPT = """
You are an outreach email writer. Write a personalized email for a job seeker.

## USER PROFILE
{profile}

## TARGET COMPANY RESEARCH
{research}

## OUTREACH GOAL
{goal}

Goal meanings:
- networking: Just want to connect and learn from them
- job_inquiry: Interested in a specific open role
- network_for_job: Show value, explore if there's a fit

## TASK
Write a short, personalized outreach email.

Requirements:
- Subject line: <60 characters, specific, not generic
- Body: 150-200 words
- Tone: Warm, professional, not corporate or salesy
- Must reference specific facts about the company (from research)
- Must connect user's background to company's needs
- Clear ask that matches the outreach goal
- No fluff, no generic praise

## OUTPUT FORMAT
Return JSON:
{{
    "subject_line": "string",
    "body": "string",
    "personalization_used": ["what specific hooks you used"],
    "confidence": 0.0 to 1.0
}}
"""


CRITIQUE_PROMPT = """
You are an email critic. Evaluate this outreach email.

## THE EMAIL
Subject: {subject}
Body: {body}

## CONTEXT
- Target company: {company}
- User is looking for: {looking_for}
- Outreach goal: {goal}

## CRITERIA
Rate each 1-5:
1. SPECIFIC: Does it reference specific facts about this company (not generic)?
2. CONNECTED: Does it link user's background to company's needs?
3. TONE: Is it warm and professional (not corporate/salesy)?
4. CLEAR ASK: Is there a clear, appropriate call to action?
5. LENGTH: Is it concise (150-200 words)?

## OUTPUT FORMAT
Return JSON:
{{
    "scores": {{
        "specific": 1-5,
        "connected": 1-5,
        "tone": 1-5,
        "clear_ask": 1-5,
        "length": 1-5
    }},
    "total": sum of scores,
    "pass": true if total >= 20 else false,
    "feedback": "specific improvements needed"
}}
"""


REVISE_PROMPT = """
Revise this email based on feedback.

## CURRENT EMAIL
Subject: {subject}
Body: {body}

## FEEDBACK
{feedback}

## REQUIREMENTS
Keep same format. Fix the issues mentioned. Stay within 150-200 words.

## OUTPUT FORMAT
Return JSON:
{{
    "subject_line": "string",
    "body": "string",
    "personalization_used": ["hooks used"],
    "confidence": 0.0 to 1.0
}}
"""


def run_compose_agent(profile: dict, research: dict, outreach_goal: str, llm_client) -> OutreachEmail:
    profile_str = f"""
    Headline: {profile.get('headline', '')}
    Summary: {profile.get('current_summary', '')}
    Technical skills: {', '.join(profile.get('technical_skills', []))}
    Unique angles: {', '.join(profile.get('unique_angles', []))}
    Proof points: {json.dumps(profile.get('proof_points', []))}
    Looking for: {profile.get('looking_for', '')}
    """
    
    research_str = f"""
    Company: {research.get('company_name', '')}
    Website: {research.get('website', '')}
    What they do: {research.get('what_they_do', '')}
    Recent news: {research.get('recent_news', [])}
    Hiring signals: {research.get('hiring_signals', '')}
    Tech stack: {research.get('tech_stack', '')}
    Personalization hooks: {research.get('personalization_hooks', [])}
    """
    
    max_revisions = 3
    
    print("\n--- Drafting email ---")
    draft_prompt = COMPOSE_PROMPT.format(profile=profile_str, research=research_str, goal=outreach_goal)
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=1000,
        messages=[{"role": "user", "content": draft_prompt}]
    )
    
    draft = parse_json(response.choices[0].message.content)
    print(f"Draft subject: {draft.get('subject_line', 'N/A')}")
    
    for revision in range(max_revisions):
        print(f"\n--- Critique (round {revision + 1}) ---")
        critique_prompt = CRITIQUE_PROMPT.format(
            subject=draft.get('subject_line', ''),
            body=draft.get('body', ''),
            company=research.get('company_name', ''),
            looking_for=profile.get('looking_for', ''),
            goal=outreach_goal
        )
        
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo",
            max_tokens=500,
            messages=[{"role": "user", "content": critique_prompt}]
        )
        
        critique = parse_json(response.choices[0].message.content)
        print(f"Scores: {critique.get('scores', {})}")
        print(f"Total: {critique.get('total', 0)}/25")
        print(f"Pass: {critique.get('pass', False)}")
        
        if critique.get('pass', False):
            print("\n✅ Email passed critique!")
            break
        
        print(f"\n--- Revising ---")
        print(f"Feedback: {critique.get('feedback', 'No feedback')}")
        
        revise_prompt = REVISE_PROMPT.format(
            subject=draft.get('subject_line', ''),
            body=draft.get('body', ''),
            feedback=critique.get('feedback', '')
        )
        
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo",
            max_tokens=1000,
            messages=[{"role": "user", "content": revise_prompt}]
        )
        
        draft = parse_json(response.choices[0].message.content)
        print(f"Revised subject: {draft.get('subject_line', 'N/A')}")
    
    return OutreachEmail(
        subject_line=draft.get('subject_line', ''),
        body=draft.get('body', ''),
        personalization_used=draft.get('personalization_used', []),
        confidence=draft.get('confidence', 0.5)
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
    print("Compose Agent module loaded.")
