import json


def parse_json_response(response_text):

    try:
        # Remove markdown code blocks if Gemini adds them
        cleaned_text = response_text.replace("```json", "")
        cleaned_text = cleaned_text.replace("```", "")
        cleaned_text = cleaned_text.strip()

        # Convert JSON string into Python dictionary
        data = json.loads(cleaned_text)

        return data


    except Exception as e:
        return {
            "error": "Invalid JSON response",
            "message": str(e),
            "raw_response": response_text
        }



if __name__ == "__main__":

    sample = """
    {
        "title": "AI Lab Funding GR",
        "objectives": [
            "Promote AI research"
        ]
    }
    """


    result = parse_json_response(sample)

    print(result)