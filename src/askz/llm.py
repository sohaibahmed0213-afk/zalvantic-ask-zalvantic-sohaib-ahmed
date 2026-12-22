"""One function that sends a prompt to Gemini and returns the text of the answer.

The API key is read from the GEMINI_API_KEY environment variable. It is never stored in the repo.
The model can be changed with the GEMINI_MODEL environment variable.
"""

import os
import time

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def generate(prompt, model=None, retries=4):
    from google import genai  # pip install google-genai

    client = genai.Client()  # reads GEMINI_API_KEY
    model = model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL)
    for attempt in range(retries):
        try:
            interaction = client.interactions.create(model=model, input=prompt)
            return interaction.output_text.strip()
        except Exception as error:  # the free tier answers 429 when we ask too fast
            busy = "429" in str(error) or "RESOURCE_EXHAUSTED" in str(error)
            if not busy or attempt == retries - 1:
                raise
            time.sleep(20 * (attempt + 1))