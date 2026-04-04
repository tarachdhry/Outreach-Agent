"""
Profile Extractor - Component 1 of Outreach Agent

Purpose: Extract structured profile context from resume + brief
Pattern: One-shot LLM call
"""

from dataclasses import dataclass
from typing import Literal
import json


@dataclass
class ProofPoint:
    claim: str
    context: str
    insight: str
    relevance: str
    source_type: str    # "job" | "personal_project" | "education"
    source_name: str    # "Sustainalytics" | "LLM Eval Project" | etc
    action_type: str    # "built" | "led" | "managed"


@dataclass 
class ProfileContext:
    headline: str
    current_summary: str
    technical_skills: list[str]
    product_skills: list[str]
    unique_angles: list[str]
    proof_points: list[ProofPoint]
    looking_for: str
    outreach_goal: str
    search_angles: list[str]


PROFILE_EXTRACTOR_PROMPT = """
You are a profile analyst extracting structured information from a resume.

## RESUME
{resume}

## BRIEF (how user wants to position themselves)
{brief}

## OUTREACH GOAL
{outreach_goal}

## EXTRACTION INSTRUCTIONS

### 1. headline
One line positioning based on their brief.
Format: "[Role] who [differentiator]"

### 2. current_summary
2-3 sentences career arc. Follow the narrative from their brief.

### 3. technical_skills (max 5)
Technical skills relevant to their target.

### 4. product_skills (max 4)
Business/soft skills relevant to their target.

### 5. unique_angles (max 3)
What makes them different from other candidates.

### 6. proof_points (max 4)
CRITICAL: Extract accurately from resume. For each proof point:

- claim: The achievement (with metrics if available)
- context: Brief description of what they did
- insight: What this proves about their capabilities
- relevance: Category (e.g., "technical", "growth", "product")
- source_type: ONE OF:
  - "job" = happened at an employer
  - "personal_project" = independent work, side project, self-initiated
  - "education" = coursework, certification
- source_name: Exact company or project name from resume
- action_type: ONE OF (be precise, check the verbs in resume):
  - "built" = they personally created/developed/implemented/designed
  - "led" = they managed/directed/oversaw (but didn't build themselves)
  - "managed" = they coordinated/administered

ACCURACY RULES:
- Read the resume carefully for each proof point
- Personal projects listed under "PROJECTS" = source_type: "personal_project"
- Work listed under "EXPERIENCE" with company name = source_type: "job"
- Match action_type to actual verbs used in resume
- "Developed", "Built", "Implemented", "Created" = action_type: "built"
- "Led", "Managed", "Oversaw", "Directed" = action_type: "led"
- DO NOT guess. If unclear, use the most conservative interpretation.

### 7. looking_for
Synthesize from brief: role type, company stage, preferences.

### 8. search_angles (max 6)
Topics to search for when researching target companies.

## OUTPUT FORMAT

Return valid JSON:
{{
    "headline": "string",
    "current_summary": "string",
    "technical_skills": ["string"],
    "product_skills": ["string"],
    "unique_angles": ["string"],
    "proof_points": [
        {{
            "claim": "string",
            "context": "string",
            "insight": "string",
            "relevance": "string",
            "source_type": "job | personal_project | education",
            "source_name": "string",
            "action_type": "built | led | managed"
        }}
    ],
    "looking_for": "string",
    "outreach_goal": "{outreach_goal}",
    "search_angles": ["string"]
}}
"""


def extract_profile(resume: str, brief: str, outreach_goal: str, llm_client) -> ProfileContext:
    prompt = PROFILE_EXTRACTOR_PROMPT.format(
        resume=resume,
        brief=brief,
        outreach_goal=outreach_goal
    )
    
    response = llm_client.chat.completions.create(
        model="gpt-4-turbo",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}]
    )
    
    data = parse_json(response.choices[0].message.content)
    
    proof_points = [
        ProofPoint(
            claim=pp.get("claim", ""),
            context=pp.get("context", ""),
            insight=pp.get("insight", ""),
            relevance=pp.get("relevance", ""),
            source_type=pp.get("source_type", ""),
            source_name=pp.get("source_name", ""),
            action_type=pp.get("action_type", "")
        )
        for pp in data.get("proof_points", [])
    ]
    
    return ProfileContext(
        headline=data.get("headline", ""),
        current_summary=data.get("current_summary", ""),
        technical_skills=data.get("technical_skills", []),
        product_skills=data.get("product_skills", []),
        unique_angles=data.get("unique_angles", []),
        proof_points=proof_points,
        looking_for=data.get("looking_for", ""),
        outreach_goal=data.get("outreach_goal", outreach_goal),
        search_angles=data.get("search_angles", [])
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
    print("Profile Extractor module loaded.")
