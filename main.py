"""
Outreach Agent - Main Orchestrator

Runs all 3 steps:
1. Profile Extractor
2. Research Agent
3. Compose Agent
"""

import os
import json
from openai import OpenAI
from profile_extractor import extract_profile
from research_agent import run_research_agent
from compose_agent import run_compose_agent


def main():
    print("=" * 60)
    print("OUTREACH AGENT")
    print("=" * 60)
    
    # Check API keys
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Set OPENAI_API_KEY first")
        return
    if not os.getenv("PERPLEXITY_API_KEY"):
        print("❌ Set PERPLEXITY_API_KEY first")
        return
    
    client = OpenAI()
    
    # === STEP 1: Profile ===
    print("\n" + "=" * 60)
    print("STEP 1: PROFILE EXTRACTOR")
    print("=" * 60)
    
    print("\nPaste your resume. Type DONE when finished:\n")
    resume_lines = []
    while True:
        line = input()
        if line.strip().upper() == "DONE":
            break
        resume_lines.append(line)
    resume = "\n".join(resume_lines)
    
    print("\nYour brief (what you're looking for):\n")
    brief = input("> ")
    
    print("\nOutreach goal:")
    print("  1. networking")
    print("  2. job_inquiry")
    print("  3. network_for_job")
    goal_map = {"1": "networking", "2": "job_inquiry", "3": "network_for_job"}
    while True:
        choice = input("Enter 1, 2, or 3: ").strip()
        if choice in goal_map:
            outreach_goal = goal_map[choice]
            break
        print("Invalid. Try again.")
    
    print("\nExtracting profile...")
    profile = extract_profile(resume, brief, outreach_goal, client)
    
    profile_dict = {
        "headline": profile.headline,
        "current_summary": profile.current_summary,
        "technical_skills": profile.technical_skills,
        "product_skills": profile.product_skills,
        "unique_angles": profile.unique_angles,
        "proof_points": [{"claim": p.claim, "context": p.context, "insight": p.insight, "relevance": p.relevance, "source_type": p.source_type, "source_name": p.source_name, "action_type": p.action_type} for p in profile.proof_points],
        "looking_for": profile.looking_for,
        "outreach_goal": profile.outreach_goal,
        "search_angles": profile.search_angles
    }
    
    print(f"✅ Profile extracted: {profile.headline}")
    with open("profile_output.json", "w") as f:
        json.dump(profile_dict, f, indent=2)
    print("💾 Saved profile_output.json")
    
    # === STEP 2: Research ===
    print("\n" + "=" * 60)
    print("STEP 2: RESEARCH AGENT")
    print("=" * 60)
    
    company = input("\nCompany name to research: ").strip()
    
    print(f"\nResearching {company}...")
    research = run_research_agent(company, profile_dict, client)
    
    research_dict = {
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
    
    print(f"✅ Research complete: {research.what_they_do[:50]}...")
    
    # === STEP 3: Compose ===
    print("\n" + "=" * 60)
    print("STEP 3: COMPOSE AGENT")
    print("=" * 60)
    
    print("\nWriting email...")
    email = run_compose_agent(profile_dict, research_dict, outreach_goal, client)
    
    # === OUTPUT ===
    print("\n" + "=" * 60)
    print("✅ EMAIL READY")
    print("=" * 60)
    
    print(f"\n📧 SUBJECT: {email.subject_line}")
    print(f"\n📝 BODY:\n{email.body}")
    
    # Save all outputs
    output = {
        "profile": profile_dict,
        "research": research_dict,
        "email": {
            "subject_line": email.subject_line,
            "body": email.body,
            "personalization_used": email.personalization_used,
            "confidence": email.confidence
        }
    }
    
    with open("outreach_output.json", "w") as f:
        json.dump(output, f, indent=2)
    
    print("\n💾 Saved to outreach_output.json")


if __name__ == "__main__":
    main()
