# Reel Reach Simulator

> Predict how your product demo will perform on Instagram — before you post it.

Upload a product demo video and the tool shows it to a population of AI personas
representing your target demographic (and audiences outside it). Each persona
decides how to react — like, comment, share, follow, or just scroll past — and a
simulated Instagram-style algorithm uses those signals to decide whether to push
the video to the next, related audience cluster. The result is a predicted reach
and engagement forecast.

This is a working Python prototype that runs on the **free Gemini API tier** (no
credit card, and it watches the actual video, not just a text description).

## How it works

1. **Video analysis** — Gemini watches your demo video and writes a neutral
   description of what's shown (`main.py` → `llm_client.analyze_video`).
2. **Persona population** — a set of agents is generated across audience segments,
   some in-target, some out-of-target (`personas.py`).
3. **Engagement simulation** — each persona is prompted in character and decides
   which actions to take (`engagement.py`).
4. **Algorithm & propagation** — each wave's weighted engagement score is measured.
   If it clears a promotion threshold, the video cascades to neighboring segments;
   if not, it stalls (`algorithm.py`).
5. **Prediction report** — reach, engagement breakdown, per-segment scores, the
   propagation path, and sample persona comments (`report.py`).

## Requirements

- macOS (built and intended for an Apple Silicon M1; no GPU needed — all the
  heavy lifting happens via the API)
- Python 3.9+
- A free Gemini API key from https://aistudio.google.com

## Setup

```bash
# 1. (optional) create a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. install dependencies
pip install -r requirements.txt

# 3. add your free Gemini key
cp .env.example .env
# then edit .env and paste your key
```

## Usage

### Web UI (recommended)

```bash
streamlit run app.py
```

This opens a browser app where you drag in a video, set the persona count and
seed audience in the sidebar, and watch the simulation cascade through audience
waves live, then read the prediction and download a report. Paste your Gemini
key in the sidebar if it isn't already in `.env`.

### Command line

```bash
python main.py path/to/your_demo_video.mp4
```

This prints the video understanding, runs the wave-by-wave simulation live, and
writes a `prediction_report.txt`.

## Project structure

| File | Purpose |
|------|---------|
| `app.py` | Streamlit web UI |
| `main.py` | Command-line entry point; runs the full pipeline |
| `config.py` | LLM provider settings (and notes on swapping providers) |
| `llm_client.py` | Gemini wrapper: video analysis + persona reasoning |
| `personas.py` | Audience segments and persona generation |
| `engagement.py` | Turns a persona + video into engagement actions |
| `algorithm.py` | Wave-based promotion / propagation simulation |
| `report.py` | Builds the final prediction report |

## Tuning it to your product

- **Audience** — edit `SEGMENTS` in `personas.py`. Each segment has a description,
  age range, interests, `in_target` flag, and `affinity` list (which segments it
  spills into). The affinity links define how the video propagates.
- **Algorithm sensitivity** — change `PROMOTION_THRESHOLD` in `algorithm.py`.
  Lower = videos spread more easily; higher = harder to go viral.
- **Action weights** — `Engagement.score()` in `engagement.py` controls how much
  each action (share, comment, like, follow) is worth, mirroring how a real feed
  values strong signals over passive ones.
- **Population size** — `build_population(per_segment=N)` in `main.py`. Larger N =
  more personas = more API calls (watch the free-tier rate limit).

## Notes on the free tier

Gemini's free tier has per-minute request limits. `REQUEST_DELAY_SECONDS` in
`config.py` adds a small pause between persona calls to avoid hitting them. If you
scale up the population a lot, you may need to increase that delay.

## Swapping the LLM provider

The default is Gemini because it analyzes the video itself for free. If you only
need text-based personas (feeding them the video summary instead of the raw
video), you can route the persona step to any OpenAI-compatible free endpoint
such as Groq or OpenRouter — see the SWAP NOTES at the bottom of `config.py`.

## Limitations

This is a prototype and a directional signal, not a guarantee. It approximates
audience reactions and a simplified version of a recommendation algorithm; it
does not model real account history, posting time, hashtags, audio trends, or the
exact (private) Instagram ranking system. Treat the output as a comparative tool —
useful for A/B-testing two cuts of a video — rather than an absolute prediction.
