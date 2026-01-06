import json
from openai import OpenAI
from compose_agent import run_compose_agent

def main():
    with open("profile_output.json") as f:
        profile = json.load(f)
    
    with open("research_output.json") as f:
        research = json.load(f)
    
    print("=" * 60)
    print("COMPOSE AGENT")
    print("=" * 60)
    
    print(f"\nProfile: {profile.get('headline', 'N/A')}")
    print(f"Company: {research.get('company_name', 'N/A')}")
    print(f"Goal: {profile.get('outreach_goal', 'N/A')}")
    
    client = OpenAI()
    
    result = run_compose_agent(
        profile=profile,
        research=research,
        outreach_goal=profile.get('outreach_goal', 'network_for_job'),
        llm_client=client
    )
    
    print("\n" + "=" * 60)
    print("EMAIL READY")
    print("=" * 60)
    
    print(f"\n📧 SUBJECT: {result.subject_line}")
    print(f"\n📝 BODY:\n{result.body}")
    print(f"\n🎯 PERSONALIZATION USED:")
    for hook in result.personalization_used:
        print(f"   • {hook}")
    print(f"\n📊 CONFIDENCE: {result.confidence}")
    
    with open("email_output.json", "w") as f:
        json.dump({
            "subject_line": result.subject_line,
            "body": result.body,
            "personalization_used": result.personalization_used,
            "confidence": result.confidence
        }, f, indent=2)
    
    print("\n💾 Saved to email_output.json")

if __name__ == "__main__":
    main()
