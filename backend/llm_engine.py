import ollama


def get_ai_recommendation(outbreak_data):
    prompt = f"""
    Draft short winter preparedness discussion notes for a Bengaluru demo.
    These sample case totals span multiple possible report dates in April 2026.
    Weather and AQI are separate sample snapshots. They may cover different dates.
    Discuss the selected illness, respiratory surveillance, air quality and seasonal
    weather as planning topics. Suggest data checks before making decisions.
    Do not infer causation, predict outbreaks, assign risk scores, give medical
    advice or describe these observations as current. State the limitations.

    {outbreak_data}
    """

    print("Sending prompt to Ollama...")

    response = ollama.Client(timeout=90).chat(
        model="phi3",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    print("Received response from Ollama!")

    return response["message"]["content"]