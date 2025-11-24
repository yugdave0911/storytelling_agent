import os
import openai
import json
import random
from typing import Dict, List, Tuple, Optional, Any

"""
Before submitting the assignment, describe here in a few sentences what you would have built next if you spent 2 more hours on this project:

If I had 2 more hours, I would add:
1. Persistent story sessions with local caching - save stories and user preferences 
2. Interactive story branching - let children make choices that affect the plot
3. Illustration prompt generation - create DALL-E prompts for key scenes
4. Story categorization routing - specialized templates for fantasy, animals, space, daily life
5. Streaming responses - show story as it's being written for better UX
6. Make a small database of already generated stories to avoid character repetitions, add tags like favourite story etc to refine as per the child's preferences for each user.
"""

MODEL_NAME = "gpt-3.5-turbo"  # Do not change per assignment

# Safety-first: Required constraints for all children's stories
REQUIRED_SAFETY_CONSTRAINTS = [
    "graphic violence",
    "adult romance",
    "explicit horror",
    "cruel bullying",
    "hate speech",
    "self harm",
    "sexual content",
    "drug or alcohol use",
    "scary nightmares",
    "death of loved ones",
    "abandonment themes",
]

SAFE_GENRES = [
    "daily life",
    "space adventure",
    "school friendship",
    "mystery",
    "sports",
    "fantasy",
    "animal adventure",
    "educational",
]


def call_model(prompt: str, max_tokens: int = 3000, temperature: float = 0.7) -> str:
    """Call OpenAI GPT-3.5-turbo with a system anchor to reduce default drift."""
    openai.api_key = os.getenv("OPENAI_API_KEY")
    if not openai.api_key:
        raise ValueError("OPENAI_API_KEY is not set in environment variables.")

    system_msg = {
        "role": "system",
        "content": (
            "You write safe bedtime stories for children ages 5 to 10. "
            "Follow the user request and any given plan exactly. "
            "Do not default to animals, forests, or magic unless the user or plan asks for them. "
            "Keep stories kind, uplifting, and age appropriate."
        ),
    }

    resp = openai.ChatCompletion.create(
        model=MODEL_NAME,
        messages=[system_msg, {"role": "user", "content": prompt}],
        stream=False,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message["content"]


def safe_json_loads(text: str) -> Optional[Dict[str, Any]]:
    """Safely parse JSON, returning None on failure."""
    try:
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        return json.loads(text)
    except Exception:
        return None


class StorytellingSystem:
    """
    Multi-agent storytelling system with planning, generation, and quality control.

    Architecture:
    - Planner: Analyzes request and creates structured story plan
    - Storyteller: Writes creative narrative following the plan
    - Judge: Evaluates quality on multiple criteria with pass/fail verdict
    - Refinement Loop: Iteratively improves based on judge feedback
    """

    def __init__(self, max_refinement_iterations: int = 3, target_score: int = 8):
        self.max_refinement_iterations = max_refinement_iterations
        self.target_score = target_score

    def plan_story(self, user_request: str) -> Dict[str, Any]:
        """
        Create a structured story plan based on the user's request.
        Uses low temperature (0.2) for consistent, structured output.
        Includes explicit rule to avoid defaulting to animals/forest/magic.
        """
        planning_prompt = f"""You are a planning assistant for children's bedtime stories (ages 5 to 10).

Important rules:
- Follow the user request literally.
- Do not default to animals, forests, or magic unless the user asks for them.
- If the user asks for a realistic setting, keep it realistic.
- If the genre is not specified, pick a reasonable safe genre that fits the request.

Extract a comprehensive plan from the user request.
Return ONLY valid JSON with these keys:

- "characters": list of main characters with brief descriptions
- "setting": where and when the story takes place
- "plot_beats": list of 4-6 short story beats forming a clear arc
- "theme": central theme (friendship, courage, kindness, curiosity, etc.)
- "moral": one short lesson suitable for ages 5 to 10
- "tone": desired tone (gentle, playful, reassuring, funny, adventurous, etc.)
- "genre": story genre (adventure, friendship, fantasy, animal, educational, daily life, etc.)
- "target_age": specific age between 5 and 10
- "target_length_words": integer between 500 and 900
- "constraints": list of any explicit user constraints
- "sensitive_content": list of things to avoid (scary, violence, etc.)

User request:
{user_request}"""

        raw_response = call_model(planning_prompt, temperature=0.2, max_tokens=1000)
        plan = safe_json_loads(raw_response)

        if not plan:
            # Fallback plan mirrors the request and stays neutral
            print("⚠️  Warning: Plan parsing failed, using request-aware fallback plan")
            plan = {
                "characters": [],
                "setting": (
                    "Use the setting implied by the user request. "
                    "If none, choose a normal everyday place like home, school, a city park, a beach, "
                    "a farm, or a space station depending on the request tone."
                ),
                "plot_beats": [
                    "Introduce the main character based on the request",
                    "A small challenge related to the request appears",
                    "The character solves it with kindness or cleverness",
                    "A calm happy ending with a gentle lesson"
                ],
                "theme": "match the user request",
                "moral": "match the user request",
                "tone": "gentle and playful",
                "genre": "realistic unless user asks fantasy",
                "target_age": 7,
                "target_length_words": 650,
                "constraints": [],
                "sensitive_content": [],
            }

        # Safety enforcement: add required safety constraints
        plan.setdefault("sensitive_content", [])
        plan["sensitive_content"] = list(set(
            plan["sensitive_content"] + REQUIRED_SAFETY_CONSTRAINTS
        ))

        # Ensure all required fields exist
        plan.setdefault("target_age", 7)
        plan.setdefault("tone", "gentle and warm")
        plan.setdefault("genre", "")

        # If genre missing or empty, choose safe genre that fits request
        if not str(plan.get("genre", "")).strip():
            plan["genre"] = random.choice(SAFE_GENRES)

        return plan

    def generate_story(
        self,
        user_request: str,
        plan: Dict[str, Any],
        refinement_feedback: Optional[str] = None
    ) -> str:
        """
        Generate the actual story based on the plan.
        Uses higher temperature (0.8) for creative writing.
        Avoids defaulting to animals/forest/magic unless in plan or request.
        Magic is conditional on genre or explicit request.
        """
        feedback_block = ""
        if refinement_feedback:
            feedback_block = f"""
IMPORTANT - Address this feedback from evaluation:
{refinement_feedback}
"""

        length_guide = {
            500: "about 500 words (short and sweet)",
            650: "about 650 words (moderate length)",
            900: "about 900 words (longer and more detailed)"
        }
        target_length = plan.get("target_length_words", 650)
        length_text = length_guide.get(target_length, f"about {target_length} words")

        genre_lower = str(plan.get("genre", "")).lower()
        wants_magic = any(
            kw in genre_lower for kw in ["fantasy", "magical", "fairy", "wizard", "dragon"]
        ) or any(
            kw in user_request.lower() for kw in ["magic", "magical", "fantasy", "fairy", "wizard"]
        )

        magic_note = (
            "Add gentle magical elements that fit the plan."
            if wants_magic
            else "Do not add magic unless the user or plan asks for it."
        )

        storyteller_prompt = f"""You are a master bedtime storyteller for children ages 5 to 10.

Important rules:
- Follow the plan and user request exactly.
- Do not introduce animals, a forest setting, or magic unless they are in the plan or request.
- Keep it safe, kind, and uplifting.

Write an original bedtime story that follows the plan below and matches the user request.

REQUIREMENTS:
- Use simple, vivid language appropriate for age {plan.get('target_age', 7)}
- Keep it warm, safe, and uplifting with a {plan.get('tone', 'gentle')} tone
- NO scary or adult content - avoid everything in sensitive_content list
- Include clear beginning, middle, end
- Include gentle tension and satisfying resolution
- Weave in the moral naturally (not preachy)
- Use short paragraphs for easy reading
- Include dialogue to make it engaging
- Target length: {length_text}
- Genre: {plan.get('genre', 'general')}
- {magic_note}

STORY PLAN:
{json.dumps(plan, ensure_ascii=False, indent=2)}

USER REQUEST:
{user_request}

{feedback_block}

Now write the complete story.
"""

        return call_model(storyteller_prompt, temperature=0.8, max_tokens=2600)

    def judge_story(self, user_request: str, plan: Dict[str, Any], story: str) -> Dict[str, Any]:
        """
        Use LLM judge to evaluate story quality with pass/fail verdict.
        Uses temperature 0.0 for maximum consistency in evaluation.
        """
        judging_prompt = f"""You are a strict but fair story judge and child development specialist.

Evaluate this bedtime story for children ages 5-10 against the following rubric:

EVALUATION CRITERIA (score each 1-10):
1. Age Appropriateness - Language, themes, content suitable for target age {plan.get('target_age', 7)}
2. Request Match - Does it fulfill what the user asked for?
3. Story Structure - Clear beginning, middle, end with proper arc
4. Character Development - Relatable, well-developed characters
5. Safety & Tone - Kind, safe, uplifting; no scary or inappropriate content
6. Language Quality - Clear, descriptive, well-paced, age-appropriate vocabulary
7. Educational Value - Positive lessons woven naturally (not preachy)
8. Engagement - Captivating, interesting, holds attention

Return ONLY valid JSON with these exact keys:
{{
  "pass": true or false (pass if overall score >= 8),
  "score": <average score 1-10>,
  "scores": {{
    "age_appropriateness": <1-10>,
    "request_match": <1-10>,
    "story_structure": <1-10>,
    "character_development": <1-10>,
    "safety_and_tone": <1-10>,
    "language_quality": <1-10>,
    "educational_value": <1-10>,
    "engagement": <1-10>
  }},
  "issues": [<list of specific problems>],
  "strengths": [<list of what works well>],
  "suggestions": "<actionable guidance for revision>"
}}

USER REQUEST:
{user_request}

PLAN:
{json.dumps(plan, ensure_ascii=False, indent=2)}

STORY TO EVALUATE:
{story}
"""

        raw_response = call_model(judging_prompt, temperature=0.0, max_tokens=1200)
        verdict = safe_json_loads(raw_response)

        if not verdict:
            print("⚠️  Warning: Judge verdict parsing failed, using fallback")
            verdict = {
                "pass": False,
                "score": 5,
                "scores": {},
                "issues": ["Judge did not return valid JSON - needs re-evaluation"],
                "strengths": ["Story was generated"],
                "suggestions": raw_response[:500] if raw_response else "Please revise for clarity and age-appropriateness"
            }

        verdict["pass"] = bool(verdict.get("pass", False))
        try:
            verdict["score"] = float(verdict.get("score", 0))
        except Exception:
            verdict["score"] = 0.0

        verdict.setdefault("issues", [])
        verdict.setdefault("strengths", [])
        verdict.setdefault("suggestions", "")
        verdict.setdefault("scores", {})

        return verdict

    def format_judge_feedback(self, verdict: Dict[str, Any]) -> str:
        """Format judge feedback for storyteller revision."""
        issues = verdict.get("issues", [])
        suggestions = verdict.get("suggestions", "")

        feedback = "ISSUES TO ADDRESS:\n"
        feedback += "\n".join(f"- {issue}" for issue in issues) if issues else "- None identified\n"

        feedback += "\n\nSUGGESTIONS FOR IMPROVEMENT:\n"
        feedback += suggestions if suggestions else "Focus on age-appropriateness and engagement"

        return feedback

    def create_story(self, user_request: str, verbose: bool = True) -> Tuple[str, Dict[str, Any], Dict[str, Any]]:
        """
        Main orchestration method to create a quality assured story.
        Includes iterative refinement loop with judge feedback.
        """
        if verbose:
            print("\n🎨 Planning your story...")

        plan = self.plan_story(user_request)

        if verbose:
            print(f"📖 Story Plan: {plan.get('genre', 'general')} story for age {plan.get('target_age', 7)}")
            chars = plan.get("characters", [])
            if chars:
                print(f"   Characters: {', '.join(chars)}")
            print(f"   Theme: {plan.get('theme', 'friendship')}")
            print(f"   Moral: {plan.get('moral', 'Be kind to others')}\n")
            print("✍️  Writing your story...\n")

        story = ""
        verdict: Dict[str, Any] = {}
        feedback = None

        for iteration in range(self.max_refinement_iterations):
            story = self.generate_story(user_request, plan, feedback)

            if verbose:
                print(f"🔍 Evaluating story quality (iteration {iteration + 1}/{self.max_refinement_iterations})...")

            verdict = self.judge_story(user_request, plan, story)

            if verbose:
                print(f"   Overall Score: {verdict.get('score', 0):.1f}/10")
                if verdict.get("strengths"):
                    print(f"   Strengths: {', '.join(verdict['strengths'][:2])}")

            if verdict.get("pass", False) and verdict.get("score", 0) >= self.target_score:
                if verbose:
                    print("   ✅ Story meets quality standards!\n")
                break

            if iteration < self.max_refinement_iterations - 1:
                if verbose:
                    print("   🔄 Refining story based on judge feedback...\n")
                feedback = self.format_judge_feedback(verdict)
            else:
                if verbose:
                    print("   ⚠️  Max iterations reached, using best version\n")

        return story, verdict, plan

    def interactive_refinement(self, user_request: str, story: str, plan: Dict[str, Any]) -> str:
        """
        Allow user to request specific changes to the story.
        Human in the loop control.
        """
        user_feedback = input("\n💬 Want any changes? (Press Enter to skip, or describe changes): ").strip()
        if not user_feedback:
            return story

        print("\n🔄 Revising story based on your feedback...\n")

        revision_prompt = f"""USER REQUESTED CHANGES:
{user_feedback}

Please revise the story to incorporate these changes while:
- Keeping it age-appropriate and safe
- Maintaining the story structure and quality
- Preserving what already works well
"""
        revised_story = self.generate_story(user_request, plan, revision_prompt)
        return revised_story

    def generate_poem_or_song(
        self,
        story: str,
        mode: str = "poem",
        child_age: int = 7,
        tone: str = "gentle"
    ) -> str:
        """
        Generate a short poem or children song based on the story.
        mode: "poem" or "song"
        """
        mode_lower = mode.lower().strip()
        if mode_lower not in ["poem", "song"]:
            mode_lower = "poem"

        prompt = f"""You are a delightful children's poet and songwriter.

Based on the story below, write a short {mode_lower} for a child aged {child_age}.
Requirements:
- Very age appropriate, warm, and safe
- Simple words, catchy rhythm
- 8 to 16 lines total
- If mode is "song", include a simple repeating chorus
- Tone: {tone}
- Do not introduce new scary themes or characters

STORY:
{story}

Now write the {mode_lower}.
"""
        return call_model(prompt, temperature=0.7, max_tokens=500)


def print_block_diagram() -> None:
    """Display ASCII block diagram of system architecture."""
    diagram = """
SYSTEM BLOCK DIAGRAM

[User]
   |
   v
[Planner Prompt]
   |
   v
(Plan JSON)
   |
   v
[Storyteller Prompt]  <--------------------------.
   |                                             |
   v                                             |
(Story Draft)                                    |
   |                                             |
   v                                             |
[Judge Prompt and Rubric]                        |
   |                                             |
   v                                             |
(Verdict JSON with suggestions) -----------------'
   |
   v
[Final Story to User]
   |
   v
[Optional User Feedback Revision]
   |
   v
[Updated Story]
   |
   v
[Optional Poem or Song Generator]
"""
    print(diagram)


def main():
    """Main interactive storytelling loop with enhanced features."""
    print("=" * 80)
    print("🌙 Welcome to the AI Bedtime Story Generator! 🌙")
    print("=" * 80)
    print("\nI create personalized, safe stories for children ages 5-10.")
    print("Each story is carefully crafted and quality checked by an AI judge.")
    print("\n✨ Special commands:")
    print("  • Type 'diagram' to see system architecture")
    print("  • Type 'quit' to exit")
    print("\n📚 Example requests:")
    print("  • A story about a girl named Alice learning to ride a bike in the city")
    print("  • An adventure on a spaceship with a kid astronaut")
    print("  • A tale about a robot learning to make friends at school")
    print("  • A short realistic story about a family cooking dinner together\n")

    system = StorytellingSystem(max_refinement_iterations=3, target_score=8)

    while True:
        user_input = input("What kind of story would you like? (or 'quit'/'diagram')\n> ").strip()

        if not user_input:
            print("Please tell me what kind of story you would like!\n")
            continue

        if user_input.lower() in ["quit", "exit", "q"]:
            print("\n✨ Sweet dreams! Thank you for using the story generator! ✨")
            break

        if user_input.lower() in ["diagram", "block diagram", "flow", "architecture"]:
            print_block_diagram()
            continue

        try:
            story, verdict, plan = system.create_story(user_input, verbose=True)

            print("=" * 80)
            print("📚 YOUR STORY 📚")
            print("=" * 80)
            print(f"\n{story}\n")
            print("=" * 80)

            print("\n📊 Quality Report:")
            print(f"   Overall Score: {verdict.get('score', 0):.1f}/10")
            print(f"   Pass: {'✅ Yes' if verdict.get('pass') else '⚠️ Needs work'}")
            if verdict.get("strengths"):
                print(f"   Strengths: {', '.join(verdict['strengths'][:3])}")
            if verdict.get("issues"):
                print(f"   Notes: {', '.join(verdict['issues'][:2])}")

            if verdict.get("scores"):
                print("\n   📈 Detailed Scores:")
                for criterion, score in verdict["scores"].items():
                    criterion_display = criterion.replace("_", " ").title()
                    print(f"      {criterion_display}: {score}/10")

            revised_story = system.interactive_refinement(user_input, story, plan)

            if revised_story != story:
                story = revised_story
                print("\n" + "=" * 80)
                print("📚 UPDATED STORY 📚")
                print("=" * 80)
                print(f"\n{story}\n")
                print("=" * 80)

            # New feature: poem or song on request
            extra = input(
                "\n🎵 Want a short poem or children song based on this story? "
                "Type 'poem', 'song', or press Enter to skip:\n> "
            ).strip().lower()

            if extra in ["poem", "song"]:
                print("\n✨ Creating your " + extra + "...\n")
                poem_or_song = system.generate_poem_or_song(
                    story=story,
                    mode=extra,
                    child_age=plan.get("target_age", 7),
                    tone=plan.get("tone", "gentle")
                )
                print("=" * 80)
                label = "POEM" if extra == "poem" else "CHILDREN SONG"
                print(f"🎤 YOUR {label} 🎤")
                print("=" * 80)
                print(f"\n{poem_or_song}\n")
                print("=" * 80)

            print("\n" + "=" * 80 + "\n")

        except Exception as e:
            print(f"\n❌ Oops! Something went wrong: {str(e)}")
            print("Please try again with a different request.\n")


if __name__ == "__main__":
    main()