import os

from google import genai


def generate_ball_commentary(ball_data):
    if os.getenv("GEMINI_COMMENTARY_ENABLED", "false").lower() != "true":
        return None

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return None

    prompt = f"""
Write one short cricket commentary line for this ball.
Use only the provided ball data. Do not invent players or statistics.

Innings: {ball_data["innings"]}
Over: {ball_data["over"]}
Ball: {ball_data["ball"]}
Runs: {ball_data["runs"]}
Extras: {ball_data["extras"]}
Total runs: {ball_data["total_runs"]}
Wicket: {ball_data["is_wicket"]}
Legal delivery: {ball_data["is_legal"]}
"""

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        contents=prompt
    )

    if not response.text:
        return None

    return response.text.strip()