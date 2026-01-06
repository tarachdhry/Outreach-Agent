import os
import json
from openai import OpenAI
from research_agent import run_research_agent

def main():
    if not os.path.exists("profile_output.json"):
        print("Run test_profile_extractor.py first!")
        return
    
    with open("profile_output.json") as f:
        profile = json.load(f)
    
    print("=" * 60)
    print("RESEARCH AGENT")
    print("=" * 60)
    
    company = input("\nCompany name to research: ").strip()
    
    print(f"\nResearching {company}...")
    
    client = OpenAI()
    
    result = run_research_agent(company, profile, client)
    
    print("\n" + "=" * 60)
    print("RESEARCH COMPLETE")
    print("=" * 60)
    
    print(f"\n🏢 COMPANY: {result.company_name}")
    print(f"🔗 WEBSITE: {result.website}")
    print(f"\n📝 WHAT THEY DO:\n{result.what_they_do}")
    print(f"\n📰 RECENT NEWS:")
    for news in result.recent_news:
        print(f"   • {news}")
    print(f"\n💼 HIRING SIGNALS:\n{result.hiring_signals}")
    print(f"\n🛠 TECH STACK:\n{result.tech_stack}")
    print(f"\n🎯 PERSONALIZATION HOOKS:")
    for hook in result.personalization_hooks:
        print(f"   • {hook}")
    print(f"\n📊 CONFIDENCE: {result.confidence}")
    print(f"\n🔗 SOURCES: {result.sources}")
    
    output = {
        "company_name": result.company_name,
        "website": result.website,
        "what_they_do": result.what_they_do,
        "recent_news": result.recent_news,
        "hiring_signals": result.hiring_signals,
        "tech_stack": result.tech_stack,
        "personalization_hooks": result.personalization_hooks,
        "sources": result.sources,
        "confidence": result.confidence
    }
    
    with open("research_output.json", "w") as f:
        json.dump(output, f, indent=2)
    
    print("\n💾 Saved to research_output.json")

if __name__ == "__main__":
    main()
