"""
Turns a video understanding + a persona into an engagement decision.

Each persona is shown the video's description (extracted once by the vision
model) plus the platform context, and decides which actions to take:
  - watched_fully (bool)
  - liked (bool)
  - commented (bool) + comment text
  - shared (bool)
  - followed (bool)
These map to the signals a real recommendation algorithm consumes.
"""

from dataclasses import dataclass
from personas import Persona
from llm_client import LLMClient


@dataclass
class Engagement:
    persona: str
    segment: str
    in_target: bool
    watched_fully: bool
    liked: bool
    commented: bool
    comment: str
    shared: bool
    followed: bool

    def score(self) -> float:
        """
        Weighted engagement signal, loosely modeling how Instagram values
        actions (shares and saves/follows weigh more than a passive like).
        """
        s = 0.0
        s += 0.5 if self.watched_fully else 0.0
        s += 1.0 if self.liked else 0.0
        s += 2.0 if self.commented else 0.0
        s += 4.0 if self.shared else 0.0
        s += 3.0 if self.followed else 0.0
        return s


REACTION_PROMPT = """You are role-playing a social media user scrolling Instagram Reels.

YOUR PROFILE:
{bio}

You just scrolled onto this video (a product demo):
\"\"\"
{video_summary}
\"\"\"

Decide, honestly and in character, how YOU specifically would react.
Be realistic: most people scroll past most things. Only engage if this
content actually appeals to someone like you. Out-of-target viewers rarely
engage with product demos unless the video is genuinely entertaining.

Return JSON with these exact keys:
{{
  "watched_fully": true/false,
  "liked": true/false,
  "commented": true/false,
  "comment": "the comment text if commented, else empty string",
  "shared": true/false,
  "followed": true/false,
  "reason": "one short sentence explaining your decision"
}}"""


def get_engagement(llm: LLMClient, persona: Persona, video_summary: str) -> Engagement:
    prompt = REACTION_PROMPT.format(bio=persona.bio, video_summary=video_summary)
    data = llm.chat_json(prompt)
    return Engagement(
        persona=persona.name,
        segment=persona.segment,
        in_target=persona.in_target,
        watched_fully=bool(data.get("watched_fully", False)),
        liked=bool(data.get("liked", False)),
        commented=bool(data.get("commented", False)),
        comment=str(data.get("comment", "")),
        shared=bool(data.get("shared", False)),
        followed=bool(data.get("followed", False)),
    )
