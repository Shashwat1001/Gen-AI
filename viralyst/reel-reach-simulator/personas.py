"""
Defines the AI persona population.

Personas are grouped into 'segments'. Each segment is either inside your
target demographic (in_target=True) or outside it (in_target=False).
Segments are also linked by 'affinity' to other segments -- this drives how
the simulated algorithm propagates a video from one audience cluster to the
next, mirroring how engagement in one group spills into related groups.

Edit TARGET_SEGMENTS / OUTSIDE_SEGMENTS to match your product's audience.
"""

from dataclasses import dataclass, field
from typing import List
import random


@dataclass
class Persona:
    name: str
    segment: str
    in_target: bool
    age: int
    bio: str           # short psychographic description that drives reactions
    interests: List[str]


@dataclass
class Segment:
    name: str
    in_target: bool
    description: str
    age_range: tuple
    interests: List[str]
    # segments this one tends to overlap with -> propagation neighbors
    affinity: List[str] = field(default_factory=list)


# ---- EDIT THESE to describe YOUR audience ----
SEGMENTS = [
    Segment(
        name="core_early_adopters",
        in_target=True,
        description="Tech-savvy early adopters who love trying new products and sharing finds.",
        age_range=(24, 34),
        interests=["startups", "gadgets", "productivity", "new apps"],
        affinity=["productivity_pros", "casual_scrollers"],
    ),
    Segment(
        name="productivity_pros",
        in_target=True,
        description="Working professionals focused on tools that save time and look polished.",
        age_range=(28, 45),
        interests=["productivity", "business", "tools", "career"],
        affinity=["core_early_adopters", "skeptical_buyers"],
    ),
    Segment(
        name="skeptical_buyers",
        in_target=True,
        description="Value-conscious viewers who need clear proof before they care.",
        age_range=(30, 50),
        interests=["reviews", "deals", "comparisons"],
        affinity=["productivity_pros"],
    ),
    Segment(
        name="casual_scrollers",
        in_target=False,
        description="General audience scrolling for entertainment, not shopping.",
        age_range=(18, 40),
        interests=["memes", "trends", "entertainment", "music"],
        affinity=["core_early_adopters", "gen_z_trend"],
    ),
    Segment(
        name="gen_z_trend",
        in_target=False,
        description="Gen Z who only engage with content that's funny, aesthetic, or viral.",
        age_range=(16, 24),
        interests=["trends", "aesthetics", "humor", "viral"],
        affinity=["casual_scrollers"],
    ),
]

FIRST_NAMES = ["Alex", "Sam", "Jordan", "Taylor", "Casey", "Riley", "Morgan",
               "Jamie", "Avery", "Quinn", "Drew", "Skyler", "Reese", "Cameron",
               "Devin", "Harper", "Rowan", "Sage", "Emerson", "Finley"]


def build_population(per_segment: int = 4, seed: int = 42) -> List[Persona]:
    """Generate a population of personas across all segments."""
    random.seed(seed)
    population = []
    for seg in SEGMENTS:
        for _ in range(per_segment):
            age = random.randint(*seg.age_range)
            name = random.choice(FIRST_NAMES) + f"_{random.randint(1,999)}"
            interests = random.sample(seg.interests, k=min(3, len(seg.interests)))
            bio = (f"{seg.description} Age {age}. "
                   f"Cares about: {', '.join(interests)}.")
            population.append(Persona(
                name=name, segment=seg.name, in_target=seg.in_target,
                age=age, bio=bio, interests=interests,
            ))
    return population


def segment_by_name(name: str) -> Segment:
    for s in SEGMENTS:
        if s.name == name:
            return s
    raise KeyError(name)
