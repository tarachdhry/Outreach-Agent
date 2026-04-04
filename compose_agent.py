"""
Compose Agent - Component 3 of Outreach Agent

Purpose: Write personalized outreach email
Pattern: Reasoning → Draft → So What Filter → Revise
"""

import json
from dataclasses import dataclass


@dataclass
class OutreachEmail:
    subject_line: str
    body: str
    personalization_used: list[str]
    confidence: float


REASONING_PROMPT = """
You are a strategic thinker preparing to write an outreach email.

## USER PROFILE
{profile}

## COMPANY RESEARCH
{research}

## YOUR TASK
Think deeply before writing. Answer these questions:

1. **Company Trajectory**: Where is this company headed in the next 1-2 years? What's their big bet?

2. **Their Challenges**: What hard problems are they likely facing right now? (hiring, scaling, product, competition)

3. **Interesting Connection**: What about the user's background would make a founder say "oh, that's interesting"? Not generic skill matches - specific, surprising connections.

4. **Value the User Brings**: Not what they DID, but what they can DO for this company. Be specific.

5. **Hook Idea**: One specific insight or idea the user could mention that shows they understand the business deeply.

Think step by step. Be specific, not generic.

Return JSON:
{{
    "company_trajectory": "where they're headed",
    "their_challenges": ["challenge 1", "challenge 2"],
    "interesting_connection": "the surprising link",
    "value_user_brings": "specific value proposition",
    "hook_idea": "specific insight to mention"
}}
"""


COMPOSE_PROMPT = """
Write an outreach email using this strategic context.

## STRATEGIC CONTEXT
{reasoning}

## USER PROFILE
{profile}

## COMPANY RESEARCH
{research}

## OUTREACH GOAL
{goal}

## FACTUAL ACCURACY RULES (critical)
Before writing any achievement:
1. CHECK SOURCE: Which company/project did this happen at?
   - Personal projects ≠ job experience. Never mix them.
2. CHECK ACTION: Did user BUILD it or LEAD/MANAGE it?
   - "Developed", "implemented", "built" = they built it
   - "Led", "managed", "oversaw" = they directed, didn't build
   - Never say "built" if resume says "led" or "managed"
3. ATTRIBUTE CORRECTLY:
   - AI projects (personal) → "I built..."
   - Job experience → "At [Company], I led/drove/managed..."
   - Never attribute personal project work to a job
   - Never attribute job work to personal projects
4. NO OVERPROMISING:
   - Don't offer to review/audit/improve their systems - you don't know their internals
   - Don't claim you can solve their problems - you don't know their problems
   - DO offer to share your experience, learn about their challenges
   - Frame as curiosity + value exchange, not consulting pitch

## EMAIL STRUCTURE (follow exactly)

**Para 1 - Personalized Intro (2-3 sentences)**
- Show you understand their mission
- Why it excites YOU specifically (connect to your experience)
- Make them feel understood, not flattered

**Para 2 - Value Mapping (3-4 sentences)**
- Your specific skill → their specific need
- Include ONE concrete proof point (metric/outcome)
- Show impact you could have on THEIR problem

**Para 3 - Clear Close (1-2 sentences)**
- Specific intent (not "let's chat")
- Make it easy to say yes
- DO NOT overpromise (no "I'll review your strategy", "I'll suggest improvements")
- DO NOT claim knowledge you don't have about their internals
- Good: "Would love to learn more about X and share how I approached similar problems"
- Good: "Happy to share specifics on how I built X if useful"
- Bad: "I can review your architecture and suggest improvements"

## RULES
- Total: 150-180 words
- No generic praise ("amazing company", "love your work")
- No buzzwords without specifics
- Subject line: specific, intriguing, <60 chars

Return JSON:
{{
    "subject_line": "string",
    "body": "string",
    "personalization_used": ["specific things referenced"]
}}
"""


SO_WHAT_FILTER_PROMPT = """
You are a brutal email critic. For each part of this email, ask "So what? Why should they care?"

## THE EMAIL
Subject: {subject}
Body: {body}

## CONTEXT
Company: {company}
User looking for: {looking_for}

## EVALUATE EACH PARAGRAPH

For Para 1 (Intro):
- Does it show genuine understanding of their mission? Or generic flattery?
- Would the founder feel "this person gets us"?

For Para 2 (Value):
- Is there a specific skill → specific need connection?
- Is there a real proof point with a metric/outcome?
- Would founder think "this person could help us"?

For Para 3 (Close):
- Is the ask specific and easy to say yes to?
- Or is it vague "let's chat" energy?

## OVERALL
- Would a busy founder forward this to their hiring manager?
- Is there an "oh interesting" moment?

## SCORING
Rate 1-5 for each:
- para1_understanding: genuinely gets their mission
- para2_value: specific value with proof
- para3_close: clear, specific ask
- interesting_factor: has an "oh interesting" moment
- forwardable: would founder forward this

Return JSON:
{{
    "scores": {{
        "para1_understanding": 1-5,
        "para2_value": 1-5,
        "para3_close": 1-5,
        "interesting_factor": 1-5,
        "forwardable": 1-5
    }},
    "total": sum,
    "pass": true if total >= 20,
    "problems": ["specific issue 1", "specific issue 2"],
    "suggestions": ["how to fix 1", "how to fix 2"]
}}
"""


REVISE_PROMPT = """
Revise this email based on feedback.

## CURRENT EMAIL
Subject: {subject}
Body: {body}

## PROBLEMS IDENTIFIED
{problems}

## SUGGESTIONS
{suggestions}

## STRATEGIC CONTEXT (use this)
{reasoning}

## RULES
- Fix the specific problems mentioned
- Keep the 3-paragraph structure
- Stay within 150-180 words
- Make it forwardable

Return JSON:
{{
    "subject_line": "string",
    "body": "string",
    "personalization_used": ["specific things referenced"]
}}
"""

def run_compose_agent(profile: dict, research: dict, outreach_goal: str, llm_client) -> OutreachEmail:
    
    proof_points_formatted = ""
    for pp in profile.get("proof_points", []):
        proof_points_formatted += f"""
- CLAIM: {pp.get('claim')}
  SOURCE: {pp.get('source_name')} ({pp.get('source_type')})
  ACTION: {pp.get('action_type')}
  {"I BUILT THIS" if pp.get('action_type') == 'built' else "I LED/MANAGED THIS (did not build)"}
"""

    profile_str = f"""
Headline: {profile.get('headline')}
Summary: {profile.get('current_summary')}
Technical Skills: {', '.join(profile.get('technical_skills', []))}
Product Skills: {', '.join(profile.get('product_skills', []))}
Looking For: {profile.get('looking_for')}

PROOF POINTS (pay attention to SOURCE and ACTION):
{proof_points_formatted}
"""
    
    print("DEBUG PROFILE STRING:")
    print(profile_str)
    print("END DEBUG")

    research_str = json.dumps(research, indent=2)
    
    # ===========================================
    # STEP 1: REASONING (before writing)
    # ===========================================
    print("\n--- Step 1: Strategic Reasoning ---")
    
    reasoning_prompt = REASONING_PROMPT.format(
        profile=profile_str,
        research=research_str
    )
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=1000,
        messages=[{"role": "user", "content": reasoning_prompt}]
    )
    
    reasoning = parse_json(response.choices[0].message.content)
    print(f"  Trajectory: {reasoning.get('company_trajectory', 'N/A')[:50]}...")
    print(f"  Hook: {reasoning.get('hook_idea', 'N/A')[:50]}...")
    
    # ===========================================
    # STEP 2: COMPOSE DRAFT
    # ===========================================
    print("\n--- Step 2: Composing Draft ---")
    
    compose_prompt = COMPOSE_PROMPT.format(
        reasoning=json.dumps(reasoning, indent=2),
        profile=profile_str,
        research=research_str,
        goal=outreach_goal
    )
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=1000,
        messages=[{"role": "user", "content": compose_prompt}]
    )
    
    draft = parse_json(response.choices[0].message.content)
    print(f"  Subject: {draft.get('subject_line', 'N/A')}")
    
    # ===========================================
    # STEP 3: SO WHAT FILTER
    # ===========================================
    max_revisions = 2
    
    for revision in range(max_revisions + 1):
        print(f"\n--- Step 3: So What Filter (round {revision + 1}) ---")
        
        filter_prompt = SO_WHAT_FILTER_PROMPT.format(
            subject=draft.get('subject_line', ''),
            body=draft.get('body', ''),
            company=research.get('company_name', ''),
            looking_for=profile.get('looking_for', '')
        )
        
        response = llm_client.chat.completions.create(
            model="gpt-4-turbo",
            max_tokens=800,
            messages=[{"role": "user", "content": filter_prompt}]
        )
        
        evaluation = parse_json(response.choices[0].message.content)
        scores = evaluation.get('scores', {})
        total = evaluation.get('total', 0)
        
        print(f"  Scores: {scores}")
        print(f"  Total: {total}/25")
        
        if evaluation.get('pass', False):
            print("  ✅ Passed So What Filter!")
            break
        
        if revision < max_revisions:
            print(f"  ❌ Failed. Revising...")
            print(f"  Problems: {evaluation.get('problems', [])}")
            
            revise_prompt = REVISE_PROMPT.format(
                subject=draft.get('subject_line', ''),
                body=draft.get('body', ''),
                problems=evaluation.get('problems', []),
                suggestions=evaluation.get('suggestions', []),
                reasoning=json.dumps(reasoning, indent=2)
            )
            
            response = llm_client.chat.completions.create(
                model="gpt-4-turbo",
                max_tokens=1000,
                messages=[{"role": "user", "content": revise_prompt}]
            )
            
            draft = parse_json(response.choices[0].message.content)
            print(f"  Revised subject: {draft.get('subject_line', 'N/A')}")
    
    return OutreachEmail(
        subject_line=draft.get('subject_line', ''),
        body=draft.get('body', ''),
        personalization_used=draft.get('personalization_used', []),
        confidence=total / 25 if total else 0.5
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
