"""
Thin wrapper around the Gemini API (current google-genai SDK) so the rest of
the codebase doesn't care which provider is used. Two capabilities:
  - analyze_video(path, prompt) -> str   (multimodal: actually watches the video)
  - chat(prompt) -> str                  (text-only reasoning for personas)
"""

import time
import json
from google import genai

import config


class LLMClient:
    def __init__(self):
        if not config.GEMINI_API_KEY:
            raise RuntimeError(
                "No GEMINI_API_KEY found. Create a .env file with:\n"
                "    GEMINI_API_KEY=your_key_here\n"
                "Get a free key at https://aistudio.google.com"
            )
        self.client = genai.Client(api_key=config.GEMINI_API_KEY)

    # ---------- multimodal: watch the actual demo video ----------
    def analyze_video(self, video_path: str, prompt: str) -> str:
        print(f"  Uploading video to Gemini: {video_path}")
        uploaded = self.client.files.upload(file=video_path)

        # Video files must finish processing before we can query them.
        while uploaded.state.name == "PROCESSING":
            print("  ...waiting for video processing...")
            time.sleep(3)
            uploaded = self.client.files.get(name=uploaded.name)

        if uploaded.state.name == "FAILED":
            raise RuntimeError("Gemini failed to process the video.")

        resp = self.client.models.generate_content(
            model=config.VISION_MODEL,
            contents=[uploaded, prompt],
        )
        return resp.text

    # ---------- text reasoning: persona reactions ----------
    def chat(self, prompt: str) -> str:
        time.sleep(config.REQUEST_DELAY_SECONDS)  # respect free-tier rate limits
        resp = self.client.models.generate_content(
            model=config.TEXT_MODEL,
            contents=prompt,
        )
        return resp.text

    # ---------- helper: get JSON back reliably ----------
    def chat_json(self, prompt: str) -> dict:
        raw = self.chat(prompt + "\n\nRespond with ONLY valid JSON, no markdown, no backticks.")
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start, end = cleaned.find("{"), cleaned.rfind("}")
            if start != -1 and end != -1:
                return json.loads(cleaned[start:end + 1])
            raise
