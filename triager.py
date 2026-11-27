import json
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from pydantic import ValidationError
from schema import ComplaintTriage

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")


def load_prompt(version: str = "v2") -> str:
    prompt_path = Path("prompts") / f"{version}.txt"
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
    return prompt_path.read_text(encoding="utf-8")


def triage_complaint(complaint_text: str, prompt_version: str = "v2") -> dict:
    """
    Converts complaint text into a validated ComplaintTriage dictionary.
    Retries once if JSON parsing or Pydantic validation fails.
    """
    template = load_prompt(prompt_version)
    prompt = template.replace("{complaint}", complaint_text)

    messages = [{"role": "user", "content": prompt}]
    max_attempts = 2  # Initial attempt + 1 retry

    for attempt in range(1, max_attempts + 1):
        raw_content = ""
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                temperature=0.0,
                response_format={"type": "json_object"},
            )
            raw_content = (response.choices[0].message.content or "").strip()

            parsed_data = json.loads(raw_content)
            validated = ComplaintTriage(**parsed_data)
            return {
                "success": True,
                "attempts": attempt,
                "data": validated.model_dump(),
                "error": None,
            }

        except (json.JSONDecodeError, ValidationError) as err:
            if attempt < max_attempts:
                messages.append({"role": "assistant", "content": raw_content})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Your previous JSON failed schema validation with error:\n{err}\n"
                            "Fix the fields to strictly match the allowed schema values and return valid JSON only."
                        ),
                    }
                )
            else:
                return {
                    "success": False,
                    "attempts": attempt,
                    "data": None,
                    "error": str(err),
                }