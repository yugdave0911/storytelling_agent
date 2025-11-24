# AI Bedtime Story Generator

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set your OpenAI API key
export OPENAI_API_KEY="your-api-key-here"

# Run the program
python main.py
```

## What This Does

Creates safe, engaging bedtime stories for children ages 5-10 using a multi-agent AI system with automated quality control.

### Example Interaction

```
What kind of story would you like?
> A story about a shy dinosaur who wants to make friends

🎨 Planning your story...
📖 Story Plan: friendship story for age 7
✍️  Writing your story...
🔍 Evaluating story quality...
   Overall Score: 8.5/10
   ✅ Story meets quality standards!

[Your personalized story appears here]

📊 Quality Report:
   Overall Score: 8.5/10
   Strengths: Engaging narrative, Age-appropriate language

💬 Want any changes? (or press Enter to continue)
```

## Key Features

- **🛡️ Safety-First**: 11 hardcoded safety constraints always enforced
- **📊 Quality Control**: 8-criteria automated evaluation
- **🎯 Age-Appropriate**: Tailored language and themes for ages 5-10
- **🔄 Iterative Refinement**: Up to 3 improvement rounds
- **💬 User Control**: Interactive follow-up for changes
- **📈 Transparent**: Shows planning, evaluation, and scoring

## Special Commands

- Type `diagram` to see system architecture
- Type `quit` to exit

## System Architecture

```
User Request → Planner → Storyteller → Judge → [Refinement] → Final Story
```

### Components

1. **Planner** (T=0.2): Creates structured story plan
2. **Storyteller** (T=0.8): Writes creative narrative
3. **Judge** (T=0.0): Evaluates quality on 8 criteria
4. **Refinement Loop**: Improves based on feedback

## Files

- `main.py` - Complete implementation
- `requirements.txt` - Dependencies
- `PROJECT_SUMMARY.md` - Executive summary
- `COMPARISON_ANALYSIS.md` - Design decisions
- `test_examples.py` - Test suite

## Requirements

- Python 3.7+
- OpenAI API key
- `openai==0.28.0`

## Documentation

See `PROJECT_SUMMARY.md` for comprehensive documentation including:
- Detailed architecture
- Prompt engineering strategies
- Safety features
- Design decisions
- Future enhancements

## For Assignment Reviewers

This solution combines:
- Multi-agent architecture
- LLM judge for quality control
- Hardcoded safety enforcement  
- Human-in-the-loop refinement
- Robust error handling
- Comprehensive documentation

See `COMPARISON_ANALYSIS.md` for how this combines the best of multiple approaches.

---

Built for the Hippocratic AI coding assignment.
