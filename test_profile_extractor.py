"""
Test Profile Extractor with real input.
"""

from openai import OpenAI
import json
from profile_extractor import extract_profile, ProfileContext


def get_user_input():
    """Get resume, brief, and outreach goal from user interactively."""
    
    print("=" * 60)
    print("PROFILE EXTRACTOR")
    print("=" * 60)
    
    # Get resume
    print("\n📄 RESUME")
    print("Paste your resume text below. When done, type 'DONE' on a new line and press Enter.\n")
    
    resume_lines = []
    while True:
        line = input()
        if line.strip().upper() == "DONE":
            break
        resume_lines.append(line)
    resume = "\n".join(resume_lines)
    
    # Get brief
    print("\n📝 BRIEF")
    print("In 2-3 sentences, what are you looking for? (Press Enter when done)\n")
    brief = input("> ")
    
    # Get outreach goal
    print("\n🎯 OUTREACH GOAL")
    print("Choose one:")
    print("  1. networking - Just want to connect and learn")
    print("  2. job_inquiry - Applying for a specific role")
    print("  3. network_for_job - Show value, explore opportunities")
    
    goal_map = {"1": "networking", "2": "job_inquiry", "3": "network_for_job"}
    while True:
        choice = input("\nEnter 1, 2, or 3: ").strip()
        if choice in goal_map:
            outreach_goal = goal_map[choice]
            break
        print("Invalid choice. Enter 1, 2, or 3.")
    
    return resume, brief, outreach_goal


def main():
    # Get input from user
    resume, brief, outreach_goal = get_user_input()
    
    # Initialize client (requires OPENAI_API_KEY env variable)
    print("\n" + "-" * 40)
    print("Extracting profile context...")
    print("-" * 40)
    
    client = OpenAI()
    
    # Run extraction
    profile = extract_profile(
        resume=resume,
        brief=brief,
        outreach_goal=outreach_goal,
        llm_client=client
    )
    
    # Display results
    print("\n✅ EXTRACTION COMPLETE\n")
    print("=" * 60)
    
    print(f"\n📌 HEADLINE:\n{profile.headline}")
    
    print(f"\n📝 SUMMARY:\n{profile.current_summary}")
    
    print(f"\n🔧 TECHNICAL SKILLS:")
    for skill in profile.technical_skills:
        print(f"   • {skill}")
    
    print(f"\n📊 PRODUCT SKILLS:")
    for skill in profile.product_skills:
        print(f"   • {skill}")
    
    print(f"\n⭐ UNIQUE ANGLES:")
    for angle in profile.unique_angles:
        print(f"   • {angle}")
    
    print(f"\n📈 PROOF POINTS:")
    for pp in profile.proof_points:
        print(f"   [{pp.relevance}]")
        print(f"   Claim: {pp.claim}")
        print(f"   Context: {pp.context}")
        print(f"   Insight: {pp.insight}")
        print()
    
    print(f"\n🎯 LOOKING FOR:\n{profile.looking_for}")
    
    print(f"\n🔍 SEARCH ANGLES (for Research Agent):")
    for angle in profile.search_angles:
        print(f"   • {angle}")
    
    print("\n" + "=" * 60)
    
    # Save raw JSON
    output = {
        "headline": profile.headline,
        "current_summary": profile.current_summary,
        "technical_skills": profile.technical_skills,
        "product_skills": profile.product_skills,
        "unique_angles": profile.unique_angles,
        "proof_points": [
            {"claim": pp.claim, "context": pp.context, "pm_insight": pp.pm_insight, "relevance": pp.relevance}
            for pp in profile.proof_points
        ],
        "looking_for": profile.looking_for,
        "outreach_goal": profile.outreach_goal,
        "search_angles": profile.search_angles
    }
    
    with open("profile_output.json", "w") as f:
        json.dump(output, f, indent=2)
    
    print("\n💾 Raw JSON saved to profile_output.json")
    
    return profile


if __name__ == "__main__":
    main()
