"""
Configuration for the LLM backend.

DEFAULT: Google Gemini free tier (no credit card, supports video/multimodal).
Get a free key at https://aistudio.google.com  ->  put it in a .env file as:
    GEMINI_API_KEY=your_key_here

To swap providers (Groq, OpenRouter, etc.), see SWAP NOTES at the bottom.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ---- Active provider ----
PROVIDER = "gemini"

# ---- Gemini settings ----
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Flash models are free-tier friendly and multimodal (can watch video).
# Use a vision-capable model for the video analysis step.
VISION_MODEL = "gemini-2.0-flash"
TEXT_MODEL = "gemini-2.0-flash"

# Be gentle on the free tier rate limits (requests/minute).
# A small delay between persona calls avoids 429 errors.
REQUEST_DELAY_SECONDS = 2.0

# ============================================================
# SWAP NOTES
# ------------------------------------------------------------
# Gemini is used here because it analyzes the actual video for free.
# If you only need TEXT personas (feeding them a text description of the
# video), you can route the persona-reaction step to any OpenAI-compatible
# free endpoint such as Groq or OpenRouter:
#
#   from openai import OpenAI
#   client = OpenAI(
#       base_url="https://api.groq.com/openai/v1",   # or OpenRouter
#       api_key=os.getenv("GROQ_API_KEY"),
#   )
#
# Then replace llm.chat() in llm_client.py with a client.chat.completions call.
# The rest of the pipeline stays identical.
# ============================================================
