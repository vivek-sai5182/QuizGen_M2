from google import genai
import json
import re




# ══════════════════════════════════════════════════════════════
# PROMPT
# ══════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """You are an expert quiz generator for students.
Given a piece of text, generate high-quality multiple choice questions (MCQs).

Rules:
- Each question must have exactly 4 options
- Options must be labelled: A. B. C. D.
- Only one option is the correct answer
- Questions must be directly answerable from the provided text only
- Mix difficulty: some recall, some requiring understanding
- "topic" should be a short 2-4 word label for what the question is about
- Return ONLY a valid JSON array. No markdown, no explanation, no extra text.

Output format:
[
  {
    "question": "The question text here?",
    "options": ["A. option one", "B. option two", "C. option three", "D. option four"],
    "answer": "A. option one",
    "topic": "Topic Label"
  }
]"""


# ══════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════

def _truncate(text: str, max_chars: int = 15000) -> str:
    """
    Gemini has a large context window but we keep requests reasonable.
    Cuts at a sentence boundary if possible.
    """
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    last_dot = cut.rfind('.')
    if last_dot > max_chars * 0.85:
        return cut[:last_dot + 1]
    return cut


def _parse_response(raw: str) -> list:
    """
    Robustly extract the JSON array from Gemini's response.
    Handles markdown fences and extra whitespace.
    """
    # Strip markdown code fences if present (```json ... ```)
    cleaned = re.sub(r"```(?:json)?", "", raw).strip().strip("`").strip()

    # Find the outermost [ ... ]
    start = cleaned.find('[')
    end   = cleaned.rfind(']')

    if start == -1 or end == -1 or end <= start:
        raise ValueError(
            "Gemini did not return a valid JSON array. "
            "Raw response preview: " + raw[:300]
        )

    questions = json.loads(cleaned[start:end + 1])

    validated = []
    for q in questions:
        # Must have all four required keys
        if not all(k in q for k in ("question", "options", "answer", "topic")):
            continue
        # Options must be a list of exactly 4
        if not isinstance(q["options"], list) or len(q["options"]) != 4:
            continue
        # Answer must match one of the options (try case-insensitive fix)
        if q["answer"] not in q["options"]:
            match = next(
                (o for o in q["options"]
                 if o.strip().lower() == str(q["answer"]).strip().lower()),
                None
            )
            if match:
                q["answer"] = match
            else:
                continue  # skip this malformed question

        validated.append({
            "question": str(q["question"]).strip(),
            "options":  [str(o).strip() for o in q["options"]],
            "answer":   str(q["answer"]).strip(),
            "topic":    str(q["topic"]).strip(),
        })

    return validated


# ══════════════════════════════════════════════════════════════
# MAIN FUNCTION
# Same signature as method1's generate_mcqs() — drop-in compatible
# ══════════════════════════════════════════════════════════════

def generate_mcqs(raw_text: str, num_questions: int = 15) -> list:
    """
    Generate MCQs from text using Google Gemini (free tier).

    Args:
        raw_text      : Extracted document text (from pdf_reader.py)
        num_questions : How many MCQs to generate (default 15)

    Returns:
        List of dicts: [{question, options, answer, topic}, ...]
        Identical structure to method1's output.

    Raises:
        ValueError : If text is empty or response can't be parsed
        Exception  : Propagated Gemini API errors (handled in app.py)
    """
    if not raw_text or not raw_text.strip():
        raise ValueError("No text provided for question generation.")

    num_questions = max(1, min(num_questions, 30))  # clamp to 1–30
    text = _truncate(raw_text)

    full_prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"Generate exactly {num_questions} multiple choice questions "
        f"from the following text.\n\n"
        f"TEXT:\n{text}\n\n"
        f"Return a JSON array of exactly {num_questions} objects."
    )

    client = genai.Client(api_key="")

    response = client.models.generate_content(
        model="gemini-flash-lite-latest",
        contents=full_prompt,
    )

    raw = response.text

    if not raw:
        raise ValueError("Empty response from Gemini")

    questions = _parse_response(raw)

    if not questions:
        raise ValueError(
            "Gemini returned a response but no valid questions could be parsed."
        )

    return questions