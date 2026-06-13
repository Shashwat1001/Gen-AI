"""
Simulates the recommendation algorithm + propagation.

The video starts by being shown to a seed segment. We measure the average
engagement score of that wave. If it clears a promotion threshold, the
algorithm "pushes" the video to neighboring segments (by affinity) -- the
next wave. This repeats, modeling how strong engagement cascades a Reel
into adjacent audience clusters, while weak engagement causes it to stall.
"""

from dataclasses import dataclass, field
from typing import List, Dict
from collections import defaultdict

from personas import Persona, segment_by_name
from engagement import Engagement, get_engagement
from llm_client import LLMClient


# Average engagement score a wave must hit to be promoted further.
PROMOTION_THRESHOLD = 1.5


@dataclass
class WaveResult:
    wave: int
    segments: List[str]
    engagements: List[Engagement]
    avg_score: float
    promoted: bool


def _group_by_segment(population: List[Persona]) -> Dict[str, List[Persona]]:
    by_seg = defaultdict(list)
    for p in population:
        by_seg[p.segment].append(p)
    return by_seg


def run_simulation(llm: LLMClient, population: List[Persona],
                   video_summary: str, seed_segments: List[str],
                   max_waves: int = 4, on_event=None) -> List[WaveResult]:
    """
    on_event: optional callback(kind, payload) for UIs to track progress.
        kind="wave_start"    payload={"wave", "segments"}
        kind="persona"       payload={"wave", "persona", "segment", "actions"}
        kind="wave_end"      payload={"wave", "avg", "promoted"}
    """
    def emit(kind, payload):
        if on_event:
            on_event(kind, payload)

    by_seg = _group_by_segment(population)
    results: List[WaveResult] = []

    current = list(seed_segments)
    reached = set(current)
    wave_num = 0

    while current and wave_num < max_waves:
        wave_num += 1
        print(f"\n=== WAVE {wave_num}: showing to {current} ===")
        emit("wave_start", {"wave": wave_num, "segments": list(current)})

        wave_engagements: List[Engagement] = []
        for seg_name in current:
            for persona in by_seg.get(seg_name, []):
                eng = get_engagement(llm, persona, video_summary)
                wave_engagements.append(eng)
                acted = [a for a, v in [
                    ("watch", eng.watched_fully), ("like", eng.liked),
                    ("comment", eng.commented), ("share", eng.shared),
                    ("follow", eng.followed)] if v]
                print(f"  {persona.name} ({seg_name}): {acted or 'scrolled past'}")
                emit("persona", {"wave": wave_num, "persona": persona.name,
                                 "segment": seg_name, "actions": acted})

        avg = (sum(e.score() for e in wave_engagements) / len(wave_engagements)
               if wave_engagements else 0.0)
        promoted = avg >= PROMOTION_THRESHOLD
        print(f"  -> wave avg score: {avg:.2f}  (threshold {PROMOTION_THRESHOLD}) "
              f"-> {'PROMOTED' if promoted else 'STALLED'}")
        emit("wave_end", {"wave": wave_num, "avg": avg, "promoted": promoted})

        results.append(WaveResult(wave_num, list(current), wave_engagements, avg, promoted))

        if not promoted:
            break

        # Promote to neighboring (affinity) segments not yet reached.
        next_segments = []
        for seg_name in current:
            for neighbor in segment_by_name(seg_name).affinity:
                if neighbor not in reached:
                    next_segments.append(neighbor)
                    reached.add(neighbor)
        current = list(dict.fromkeys(next_segments))  # dedupe, keep order

    return results
