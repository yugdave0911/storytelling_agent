"""
Test Examples for AI Bedtime Story Generator

This file contains example requests demonstrating system capabilities.
To run: python test_examples.py
"""

import os
from main import StorytellingSystem


def test_story(system, description, request):
    """Test a single story request."""
    print("\n" + "="*80)
    print(f"TEST: {description}")
    print("="*80)
    print(f"Request: {request}\n")
    
    try:
        story, verdict, plan = system.create_story(request, verbose=True)
        
        print("="*80)
        print("RESULT:")
        print(f"  Score: {verdict.get('score', 0):.1f}/10")
        print(f"  Pass: {verdict.get('pass', False)}")
        print(f"  Length: {len(story.split())} words")
        print("="*80)
        
        return True
    except Exception as e:
        print(f"ERROR: {e}")
        return False


def main():
    """Run test suite."""
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY not set!")
        print("Set it with: export OPENAI_API_KEY='your-key'")
        return
    
    system = StorytellingSystem(max_refinement_iterations=3, target_score=8)
    
    tests = [
        ("Classic Animal Story", "A story about a girl named Alice and her best friend Bob, a cat."),
        ("Overcoming Fear", "A brave dragon who's afraid of heights learns to fly."),
        ("Friendship Theme", "A lonely robot learns to make friends at school."),
        ("Young Age Target", "A simple story for a 5-year-old about a sleepy bunny."),
        ("Older Age Target", "An adventure for a 9-year-old about exploring space."),
        ("Problem Solving", "A clever fox solves a mystery in the enchanted forest."),
        ("Educational Theme", "A story teaching kids that making mistakes is okay."),
        ("Short Request", "Dinosaur friends."),
    ]
    
    print("\n" + "🌟"*40)
    print("AI BEDTIME STORY GENERATOR - TEST SUITE")
    print("🌟"*40)
    
    results = []
    for i, (desc, req) in enumerate(tests, 1):
        print(f"\n[Test {i}/{len(tests)}]")
        success = test_story(system, desc, req)
        results.append((desc, success))
        
        if i < len(tests):
            print("\n⏸️  Pausing 2 seconds...")
            import time
            time.sleep(2)
    
    # Summary
    print("\n\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for _, s in results if s)
    total = len(results)
    
    for desc, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {desc}")
    
    print("\n" + "="*80)
    print(f"Results: {passed}/{total} tests passed ({100*passed//total}%)")
    print("="*80)


if __name__ == "__main__":
    # Quick single test (uncomment to use)
    # system = StorytellingSystem()
    # story, verdict, plan = system.create_story("A shy dinosaur wants friends", verbose=True)
    # print(f"\n{story}")
    
    # Full test suite
    main()
