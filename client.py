"""
client.py — Hugging Face AI integration for Kayra
--------------------------------------------------
- Handles communication with the Hugging Face model
- Provides a simple function chat_with_jarvis(input)
  to return AI responses for unknown commands
"""

# -----------------------------
# IMPORTS
# -----------------------------
from huggingface_hub import InferenceClient

# -----------------------------
# CONFIGURATION
# -----------------------------
# Initialize the Hugging Face client
# Replace token with your own if needed
client = InferenceClient(
    model="Qwen/Qwen2.5-7B-Instruct",  # Stable, high-quality model
    token="YOUR_HUGGINGFACE_TOKEN_HERE"
)

# -----------------------------
# FUNCTION: CHAT WITH JARVIS
# -----------------------------
def chat_with_jarvis(user_input: str) -> str:
    """
    Sends user input to the Hugging Face model and returns the AI's reply.

    Parameters:
        user_input (str): The text command or query from the user.

    Returns:
        str: AI response text.
    """
    try:
        # Send message to the Hugging Face chat model
        response = client.chat_completion(
            model="Qwen/Qwen2.5-7B-Instruct",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Kayra, a friendly AI assistant with a calm, confident tone. "
                        "Be concise, natural, and helpful. "
                        "Handle both technical and casual topics gracefully."
                    )
                },
                {"role": "user", "content": user_input},
            ],
            max_tokens=250,       # Max length of response
            temperature=0.7,      # Creativity / randomness
            top_p=0.9,            # Probability mass for token selection
        )

        # Return the AI's response text
        return response.choices[0].message["content"].strip()

    except Exception as e:
        # Return error text if something goes wrong
        return f"Error: {str(e)}"
