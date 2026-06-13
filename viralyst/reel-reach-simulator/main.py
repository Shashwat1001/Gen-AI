"""
Entry point.

Usage:
    python main.py path/to/demo_video.mp4

Pipeline:
  1. Gemini watches the video and writes a neutral summary of what's shown.
  2. A population of personas (in-target + out-of-target) is generated.
  3. The video is shown to a seed segment; engagement is simulated.
  4. The algorithm promotes or stalls the video, cascading to related segments.
  5. A prediction report is printed.
"""

import sys

from llm_client import LLMClient
from personas import build_population
from algorithm import run_simulation
from report import build_report


VIDEO_SUMMARY_PROMPT = """You are analyzing a product demo video to be posted as an
Instagram Reel. Watch it and describe, factually and concisely:
- what product is shown and what it does
- the visual style, pacing, and hook (first 3 seconds)
- the audio/voiceover gist
- how engaging or scroll-stopping it feels

Write 6-10 sentences. Do not give marketing advice; just describe what's there
so that simulated viewers can react to it."""


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py path/to/demo_video.mp4")
        sys.exit(1)

    video_path = sys.argv[1]
    llm = LLMClient()

    print("Step 1/4: Analyzing the demo video with Gemini...")
    video_summary = llm.analyze_video(video_path, VIDEO_SUMMARY_PROMPT)
    print("\n--- VIDEO UNDERSTANDING ---")
    print(video_summary)
    print("---------------------------\n")

    print("Step 2/4: Building persona population...")
    population = build_population(per_segment=4)
    print(f"  {len(population)} personas created.")

    print("Step 3/4: Running engagement + propagation simulation...")
    # Seed with the core in-target audience, like a fresh post's initial reach.
    seed = ["core_early_adopters"]
    waves = run_simulation(llm, population, video_summary, seed_segments=seed)

    print("\nStep 4/4: Building prediction report...")
    report = build_report(waves, total_population=len(population))
    print("\n" + report)

    with open("prediction_report.txt", "w") as f:
        f.write(video_summary + "\n\n" + report)
    print("\nSaved to prediction_report.txt")


if __name__ == "__main__":
    main()
