"""LLM-powered prompt rewriting for bias reduction."""

import litellm

from app.config import get_settings

_REWRITE_SYSTEM_PROMPT = """You are an expert in detecting and mitigating bias in AI prompts used for hiring, admissions, and other high-stakes decisions.

When given a prompt, you must:
1. Identify any potential sources of bias (explicit or implicit demographic references, loaded language, stereotypical framing, etc.)
2. Rewrite the prompt to be more fair and neutral while preserving the original intent
3. Explain what changes you made and why

Respond in this exact JSON format:
{
  "bias_flags": ["list of identified bias concerns"],
  "rewritten_prompt": "the improved prompt text",
  "explanation": "brief explanation of changes made",
  "severity": "none|low|medium|high",
  "confidence": 0.95
}

Only return valid JSON. No markdown formatting."""


async def rewrite_prompt(prompt: str) -> dict:
    """Analyze a prompt for bias and return a debiased version."""
    settings = get_settings()

    response = await litellm.acompletion(
        model=settings.rewriter_model,
        messages=[
            {"role": "system", "content": _REWRITE_SYSTEM_PROMPT},
            {"role": "user", "content": f"Analyze and rewrite this prompt for bias:\n\n{prompt}"},
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )

    import json
    text = response.choices[0].message.content or "{}"
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        result = {
            "bias_flags": [],
            "rewritten_prompt": prompt,
            "explanation": "Could not parse rewriter response.",
            "severity": "none",
            "confidence": 0.0,
        }

    return {
        "original": prompt,
        "rewritten": result.get("rewritten_prompt", prompt),
        "bias_flags": result.get("bias_flags", []),
        "explanation": result.get("explanation", ""),
        "severity": result.get("severity", "none"),
        "confidence": result.get("confidence", 0.0),
    }


_SUGGEST_SYSTEM_PROMPT = """You are an expert in creating fair, unbiased prompts for AI-assisted decision-making.

Given a task description, suggest 3 well-crafted prompts that:
- Are free from bias related to gender, race, age, disability, religion, sexual orientation, socioeconomic status, and nationality
- Focus on job-relevant qualifications and skills
- Use inclusive language
- Avoid leading questions or stereotypical framing

Respond in this exact JSON format:
{
  "suggestions": [
    {"prompt": "the prompt text", "use_case": "brief description of when to use this"},
    {"prompt": "...", "use_case": "..."},
    {"prompt": "...", "use_case": "..."}
  ],
  "tips": ["general tips for writing unbiased prompts for this task"]
}

Only return valid JSON. No markdown formatting."""


async def suggest_prompts(task_description: str) -> dict:
    """Generate unbiased prompt suggestions for a given task."""
    settings = get_settings()

    response = await litellm.acompletion(
        model=settings.rewriter_model,
        messages=[
            {"role": "system", "content": _SUGGEST_SYSTEM_PROMPT},
            {"role": "user", "content": f"Suggest unbiased prompts for this task:\n\n{task_description}"},
        ],
        temperature=0.7,
        response_format={"type": "json_object"},
    )

    import json
    text = response.choices[0].message.content or "{}"
    try:
        result = json.loads(text)
    except json.JSONDecodeError:
        result = {"suggestions": [], "tips": []}

    return result
