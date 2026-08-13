import os
from dotenv import load_dotenv
from google import genai

from llm.prompts import CONFLICT_CHECK_PROMPT

# Load API key
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=api_key)


def check_conflicts(existing_chunks, generated_draft):
    """
    Compare an existing GR with a generated draft
    and identify conflicts using Gemini.
    """

    prompt = CONFLICT_CHECK_PROMPT.format(
        existing_chunks=existing_chunks,
        generated_draft=generated_draft
    )

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        return response.text

    except Exception as e:

        print("\nGemini unavailable:")
        print(e)

        # Fallback response when Gemini is unavailable
        return {
            "has_conflicts": False,
            "conflicts": [],
            "missing_information": [],
            "warnings": [
                "Conflict analysis could not be performed because the Gemini API was unavailable."
            ]
        }


if __name__ == "__main__":

    existing_gr = [
        {
            "text": "Scholarship amount is ₹50,000.",
            "page": 2,
            "gr_number": "201"
        }
    ]

    generated_draft = """
    Scholarship amount proposed is ₹75,000.
    """

    result = check_conflicts(
        existing_gr,
        generated_draft
    )

    print("\nConflict Report:\n")
    print(result)