"""
Builds the final prediction report from the simulation waves.
"""

from typing import List
from collections import defaultdict
from algorithm import WaveResult


def build_report(waves: List[WaveResult], total_population: int) -> str:
    all_eng = [e for w in waves for e in w.engagements]
    reached = len(all_eng)

    def count(attr):
        return sum(1 for e in all_eng if getattr(e, attr))

    likes = count("liked")
    comments = count("commented")
    shares = count("shared")
    follows = count("followed")
    full_watch = count("watched_fully")

    # crude virality verdict from how many waves promoted
    promoted_waves = sum(1 for w in waves if w.promoted)
    if promoted_waves >= 3:
        verdict = "HIGH potential — likely to spread well beyond the seed audience."
    elif promoted_waves == 2:
        verdict = "MODERATE potential — gets some traction, reaches adjacent audiences."
    elif promoted_waves == 1:
        verdict = "LOW-MODERATE — engages the core audience but struggles to break out."
    else:
        verdict = "LOW — stalls quickly; unlikely to be pushed by the algorithm."

    # per-segment engagement
    seg_scores = defaultdict(list)
    for e in all_eng:
        seg_scores[e.segment].append(e.score())

    lines = []
    lines.append("=" * 56)
    lines.append("  SOCIAL MEDIA PERFORMANCE PREDICTION")
    lines.append("=" * 56)
    lines.append("")
    lines.append(f"Verdict: {verdict}")
    lines.append("")
    lines.append(f"Audience reached:   {reached} / {total_population} personas "
                 f"across {len(waves)} wave(s)")
    lines.append(f"Watched fully:      {full_watch}")
    lines.append(f"Likes:              {likes}")
    lines.append(f"Comments:           {comments}")
    lines.append(f"Shares:             {shares}")
    lines.append(f"New follows:        {follows}")
    rate = (likes + comments + shares) / reached * 100 if reached else 0
    lines.append(f"Engagement rate:    {rate:.0f}% of reached viewers acted")
    lines.append("")
    lines.append("Per-segment average engagement score:")
    for seg, scores in seg_scores.items():
        avg = sum(scores) / len(scores)
        lines.append(f"  {seg:<22} {avg:.2f}")
    lines.append("")
    lines.append("Propagation path:")
    for w in waves:
        status = "promoted ->" if w.promoted else "stalled"
        lines.append(f"  Wave {w.wave}: {', '.join(w.segments)}  "
                     f"(avg {w.avg_score:.2f}, {status})")
    lines.append("")

    # surface a few real comments the personas wrote
    sample_comments = [e.comment for e in all_eng if e.commented and e.comment][:5]
    if sample_comments:
        lines.append("Sample comments from personas:")
        for c in sample_comments:
            lines.append(f"  \u201c{c}\u201d")
        lines.append("")

    lines.append("=" * 56)
    return "\n".join(lines)
