"""
Profile Extractor - Component 1 of Outreach Agent

Purpose: Extract structured profile context from resume + brief
Pattern: One-shot LLM call (not an agent - deterministic extraction)
"""

from dataclasses import dataclass
from typing import Literal
import json


# ============================================================
# SCHEMAS
# ============================================================

@dataclass
class ProofPoint:
    """Concrete evidence for claims about the user."""
    claim: str
    context: str
    insight: str      # What this proves about their ability
    relevance: str    # Category tag


@dataclass 
class ProfileContext:
    """Structured output from Profile Extractor."""
    headline: str
    current_summary: str
    technical_skills: list[str]
    product_skills: list[str]
    unique_angles: list[str]
    proof_points: list[ProofPoint]
    looking_for: str
    outreach_goal: str
    search_angles: list[str]


@dataclass
class ProfileInput:
    """Input schema for Profile Extractor."""
    resume: str
    brief: str
    outreach_goal: Literal["networking", "job_inquiry", "network_for_job"]


# ============================================================
# PROMPT
# ============================================================

PROFILE_EXTRACTOR_PROMPT = """
You are a profile analyst helping craft personalized outreach for job seekers.

Your task: Extract structured information from the user's resume and brief to create a profile context that will be used to:
1. Guide company research (what to look for)
2. Write personalized outreach emails (what to highlight)

## USER INPUT

### Resume:
{resume}

### Brief (what they're looking for and how they want to position themselves):
{brief}

### Outreach Goal: {outreach_goal}

## EXTRACTION INSTRUCTIONS

Analyze the resume and brief carefully. The brief tells you HOW the user wants to position themselves - follow their guidance.

### 1. headline
One line that captures their positioning based on their brief.
Format: "[Role] who [differentiator]"

### 2. current_summary  
2-3 sentences capturing their career arc. Follow the narrative the user wants to tell (from their brief).

### 3. technical_skills (max 5)
Technical skills most relevant to what they're looking for.
Be specific: "React/Node.js" not just "web development"

### 4. product_skills (max 4)
Non-technical skills: business, communication, leadership, domain expertise.
Only include what's relevant to their target roles.

### 5. unique_angles (max 3)
What makes them genuinely different from other candidates?
Base this on their brief - what do THEY want to emphasize?

Bad: Generic traits like "hard worker", "team player"
Good: Specific differentiators backed by their experience

### 6. proof_points (max 4)
Concrete achievements with metrics where possible.

Each proof point needs:
- claim: The achievement (quantified if possible)
- context: Where/how they did it
- insight: What this proves about their capabilities for their TARGET role
- relevance: Category tag (e.g., "technical", "leadership", "growth", "domain_expertise")

IMPORTANT: Frame proof points toward their TARGET role (from brief), not just what they did.

### 7. looking_for
Synthesize their brief into a clear target profile.
Include: role type, company stage/size, domains of interest, any other preferences they mentioned.

### 8. search_angles (max 6)
Topics to look for when researching target companies.
These should help find CONNECTION POINTS between the user and potential companies.

Based on their skills and interests, what should we search for in a company?

## OUTPUT FORMAT

Return valid JSON matching this structure:
{{
    "headline": "string",
    "current_summary": "string",
    "technical_skills": ["string", ...],
    "product_skills": ["string", ...],
    "unique_angles": ["string", ...],
    "proof_points": [
        {{"claim": "string", "context": "string", "insight": "string", "relevance": "string"}},
        ...
    ],
    "looking_for": "string",
    "outreach_goal": "{outreach_goal}",
    "search_angles": ["string", ...]
}}

## IMPORTANT GUIDELINES

1. FOLLOW THE USER'S BRIEF: They've told you how they want to position themselves. Respect that.

2. BREVITY: Keep all text concise. This is internal context, not marketing copy.

3. HONESTY: Only include claims supported by the resume. Don't inflate.

4. RELEVANCE: Weight everything toward their TARGET roles, not their entire history.

5. SPECIFICITY: Prefer specific over generic. Metrics > vague claims.

Now extract the profile context:
"""


# ============================================================
# EXTRACTOR FUNCTION
# ============================================================

def extract_profile(
    resume: str,
    brief: str,
    outreach_goal: str,
    llm_client
) -> ProfileContext:
    """
    Extract structured profile context from resume + brief.
    """
    
    prompt = PROFILE_EXTRACTOR_PROMPT.format(
        resume=resume,
        brief=brief,
        outreach_goal=outreach_goal
    )
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=2000,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    
    response_text = response.choices[0].message.content
    
    if "```json" in response_text:
        json_str = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        json_str = response_text.split("```")[1].split("```")[0]
    else:
        json_str = response_text
    
    data = json.loads(json_str.strip())
    
    proof_points = [
        ProofPoint(
            claim=pp["claim"],
            context=pp["context"],
            insight=pp["insight"],
            relevance=pp["relevance"]
        )
        for pp in data["proof_points"]
    ]
    
    return ProfileContext(
        headline=data["headline"],
        current_summary=data["current_summary"],
        technical_skills=data["technical_skills"],
        product_skills=data["product_skills"],
        unique_angles=data["unique_angles"],
        proof_points=proof_points,
        looking_for=data["looking_for"],
        outreach_goal=data["outreach_goal"],
        search_angles=data["search_angles"]
    )


if __name__ == "__main__":
    print("Profile Extractor module loaded.")
    
