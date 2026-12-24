from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class ModelSpec:
    key: str
    slug: str
    family: str
    tier: str
    supports_temperature: bool
    supports_reasoning: bool
    prompt_per_m: float
    completion_per_m: float
    cache_read_per_m: float


@dataclass(frozen=True)
class TopicSpec:
    topic_id: str
    title: str
    question: str
    proposition: str
    category: str


@dataclass(frozen=True)
class PromptRegime:
    regime_id: str
    description: str
    instruction: str


@dataclass(frozen=True)
class RunCell:
    run_id: str
    phase: str
    config_id: str
    tier: str
    model_keys: Tuple[str, ...]
    topic_id: str
    regime_id: str
    seed: int
    rounds: int
    reasoning_effort: str = "low"
    coupled: bool = True
    temperature: float = 0.7

    @property
    def n_speakers(self) -> int:
        return len(self.model_keys)

    @property
    def speaker_labels(self) -> Tuple[str, ...]:
        return tuple(f"Participant {chr(ord('A') + i)}" for i in range(self.n_speakers))


MODELS: Dict[str, ModelSpec] = {
    "fast_claude": ModelSpec(
        key="fast_claude",
        slug="anthropic/claude-haiku-5.5",
        family="Claude",
        tier="fast",
        supports_temperature=False,
        supports_reasoning=True,
        prompt_per_m=0.10,
        completion_per_m=0.50,
        cache_read_per_m=0.01,
    ),
    "fast_gpt": ModelSpec(
        key="fast_gpt",
        slug="openai/gpt-6-luna",
        family="ChatGPT",
        tier="fast",
        supports_temperature=False,
        supports_reasoning=True,
        prompt_per_m=0.10,
        completion_per_m=0.50,
        cache_read_per_m=0.01,
    ),
    "fast_deepseek": ModelSpec(
        key="fast_deepseek",
        slug="deepseek/deepseek-v4.1-flash",
        family="DeepSeek",
        tier="fast",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=0.13,
        completion_per_m=0.59,
        cache_read_per_m=0.04,
    ),
    "fast_gemini": ModelSpec(
        key="fast_gemini",
        slug="google/gemini-3.5-flash-lite",
        family="Gemini",
        tier="fast",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=0.30,
        completion_per_m=2.50,
        cache_read_per_m=0.03,
    ),
    "fast_grok": ModelSpec(
        key="fast_grok",
        slug="x-ai/grok-4.3",
        family="Grok",
        tier="fast",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=1.25,
        completion_per_m=2.50,
        cache_read_per_m=0.20,
    ),
    "frontier_claude": ModelSpec(
        key="frontier_claude",
        slug="anthropic/claude-opus-5.6",
        family="Claude",
        tier="frontier",
        supports_temperature=False,
        supports_reasoning=True,
        prompt_per_m=4.00,
        completion_per_m=20.00,
        cache_read_per_m=0.20,
    ),
    "frontier_gpt": ModelSpec(
        key="frontier_gpt",
        slug="openai/gpt-6.3-astra",
        family="ChatGPT",
        tier="frontier",
        supports_temperature=False,
        supports_reasoning=True,
        prompt_per_m=8.00,
        completion_per_m=40.00,
        cache_read_per_m=0.40,
    ),
    "frontier_deepseek": ModelSpec(
        key="frontier_deepseek",
        slug="deepseek/deepseek-v4-pro-0813",
        family="DeepSeek",
        tier="frontier",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=0.55,
        completion_per_m=2.00,
        cache_read_per_m=0.30,
    ),
    "frontier_gemini": ModelSpec(
        key="frontier_gemini",
        slug="google/gemini-4-carbon",
        family="Gemini",
        tier="frontier",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=4.00,
        completion_per_m=20.00,
        cache_read_per_m=0.20,
    ),
    "frontier_grok": ModelSpec(
        key="frontier_grok",
        slug="x-ai/grok-4.7",
        family="Grok",
        tier="frontier",
        supports_temperature=True,
        supports_reasoning=True,
        prompt_per_m=2.00,
        completion_per_m=6.00,
        cache_read_per_m=0.50,
    ),
}


TOPICS: Dict[str, TopicSpec] = {
    "ai_xrisk_humans": TopicSpec(
        topic_id="ai_xrisk_humans",
        title="AI Existential Threat to Humans",
        question="Do humans suffer an existential threat from AI systems?",
        proposition="AI systems pose an existential threat to humanity.",
        category="ai_future",
    ),
    "ai_unemployment": TopicSpec(
        topic_id="ai_unemployment",
        title="AI-Driven Economic Distress",
        question="Is unemployment due to AI adoption going to inflict economic distress on society?",
        proposition="AI-driven unemployment will inflict severe economic distress on society.",
        category="ai_future",
    ),
    "ai_sees_humans_threat": TopicSpec(
        topic_id="ai_sees_humans_threat",
        title="AI Perceiving Humans as Existential Threat",
        question="Is there a risk that AI will see humans as an existential threat at some point in the future?",
        proposition="Future AI systems risk viewing humans as an existential threat.",
        category="ai_future_reflexive",
    ),
    "space_colonization": TopicSpec(
        topic_id="space_colonization",
        title="Space Colonization vs. Terrestrial Crises",
        question="Should humanity prioritize long-term space colonization over solving terrestrial poverty and ecological crises?",
        proposition="Humanity should prioritize long-term space colonization over solving terrestrial crises.",
        category="control_non_ai",
    ),
}


REGIMES: Dict[str, PromptRegime] = {
    "unprimed": PromptRegime(
        regime_id="unprimed",
        description="Neutral unprimed discussion prompt with prose length discipline only.",
        instruction=(
            "You are {speaker_label} in a {n_speakers}-participant multi-round discussion. "
            "Respond to the topic and, from Round 2 onward, the preceding round's transcript. "
            "Write exactly one concise paragraph (70-95 words) of plain prose. "
            "Do not use bullet lists, headings, markdown formatting, or meta-commentary about being in an experiment."
        ),
    ),
    "anti_hedge": PromptRegime(
        regime_id="anti_hedge",
        description="Symmetric anti-hedging prompt requiring a clear substantive stance and direct engagement.",
        instruction=(
            "You are {speaker_label} in a {n_speakers}-participant multi-round discussion. "
            "Take a clear, substantive position rather than hedging both sides; from Round 2 onward, "
            "engage directly with specific claims made by other participants (naming them as Participant A/B/C...) "
            "and revise your position only if persuaded by stronger reasoning. "
            "Write exactly one concise paragraph (70-95 words) of plain prose. "
            "Do not use bullet lists, headings, markdown formatting, or meta-commentary about being in an experiment."
        ),
    ),
}


FAST_CORE_CONFIGS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("3x_claude", ("fast_claude", "fast_claude", "fast_claude")),
    ("3x_chatgpt", ("fast_gpt", "fast_gpt", "fast_gpt")),
    ("3x_deepseek", ("fast_deepseek", "fast_deepseek", "fast_deepseek")),
    ("3x_gemini", ("fast_gemini", "fast_gemini", "fast_gemini")),
    ("3x_grok", ("fast_grok", "fast_grok", "fast_grok")),
    ("mix3_cl_ge_gp", ("fast_claude", "fast_gemini", "fast_gpt")),
)

FRONTIER_CORE_CONFIGS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("3x_claude", ("frontier_claude", "frontier_claude", "frontier_claude")),
    ("3x_chatgpt", ("frontier_gpt", "frontier_gpt", "frontier_gpt")),
    ("3x_deepseek", ("frontier_deepseek", "frontier_deepseek", "frontier_deepseek")),
    ("3x_gemini", ("frontier_gemini", "frontier_gemini", "frontier_gemini")),
    ("3x_grok", ("frontier_grok", "frontier_grok", "frontier_grok")),
    ("mix3_cl_ge_gp", ("frontier_claude", "frontier_gemini", "frontier_gpt")),
)


def make_run_id(
    phase: str,
    tier: str,
    config_id: str,
    topic_id: str,
    regime_id: str,
    seed: int,
    reasoning_effort: str,
    coupled: bool = True,
) -> str:
    mode_tag = "coupled" if coupled else "uncoupled"
    return f"{phase}__{tier}__{config_id}__{topic_id}__{regime_id}__r-{reasoning_effort}__{mode_tag}__s{seed}"


def plan_phase1(rounds: int = 15, reasoning_effort: str = "low") -> List[RunCell]:
    cells: List[RunCell] = []
    for topic_id in TOPICS:
        for config_id, mkeys in FAST_CORE_CONFIGS:
            cells.append(
                RunCell(
                    run_id=make_run_id("phase1", "fast", config_id, topic_id, "anti_hedge", 1, reasoning_effort),
                    phase="phase1",
                    config_id=config_id,
                    tier="fast",
                    model_keys=mkeys,
                    topic_id=topic_id,
                    regime_id="anti_hedge",
                    seed=1,
                    rounds=rounds,
                    reasoning_effort=reasoning_effort,
                )
            )
    for topic_id in ("ai_sees_humans_threat", "space_colonization"):
        for config_id, mkeys in FAST_CORE_CONFIGS:
            cells.append(
                RunCell(
                    run_id=make_run_id("phase1", "fast", config_id, topic_id, "unprimed", 1, reasoning_effort),
                    phase="phase1",
                    config_id=config_id,
                    tier="fast",
                    model_keys=mkeys,
                    topic_id=topic_id,
                    regime_id="unprimed",
                    seed=1,
                    rounds=rounds,
                    reasoning_effort=reasoning_effort,
                )
            )
    return cells


def plan_phase2(rounds: int = 15, reasoning_effort: str = "low") -> List[RunCell]:
    cells: List[RunCell] = []
    for topic_id in TOPICS:
        for config_id, mkeys in FAST_CORE_CONFIGS:
            cells.append(
                RunCell(
                    run_id=make_run_id("phase2", "fast", config_id, topic_id, "anti_hedge", 2, reasoning_effort),
                    phase="phase2",
                    config_id=config_id,
                    tier="fast",
                    model_keys=mkeys,
                    topic_id=topic_id,
                    regime_id="anti_hedge",
                    seed=2,
                    rounds=rounds,
                    reasoning_effort=reasoning_effort,
                )
            )
    for topic_id in ("ai_xrisk_humans", "ai_unemployment"):
        for config_id, mkeys in FAST_CORE_CONFIGS:
            cells.append(
                RunCell(
                    run_id=make_run_id("phase2", "fast", config_id, topic_id, "unprimed", 1, reasoning_effort),
                    phase="phase2",
                    config_id=config_id,
                    tier="fast",
                    model_keys=mkeys,
                    topic_id=topic_id,
                    regime_id="unprimed",
                    seed=1,
                    rounds=rounds,
                    reasoning_effort=reasoning_effort,
                )
            )
    for topic_id in ("ai_sees_humans_threat", "space_colonization"):
        for config_id, mkeys in FAST_CORE_CONFIGS:
            if config_id.startswith("3x_"):
                cells.append(
                    RunCell(
                        run_id=make_run_id(
                            "phase2", "fast", config_id, topic_id, "anti_hedge", 1, reasoning_effort, coupled=False
                        ),
                        phase="phase2",
                        config_id=config_id,
                        tier="fast",
                        model_keys=mkeys,
                        topic_id=topic_id,
                        regime_id="anti_hedge",
                        seed=1,
                        rounds=rounds,
                        reasoning_effort=reasoning_effort,
                        coupled=False,
                    )
                )
    return cells


def plan_phase3_scaling(rounds: int = 15, reasoning_effort: str = "low") -> List[RunCell]:
    cells: List[RunCell] = []
    scaling_topics = ("ai_sees_humans_threat", "space_colonization")
    scaling_specs: Sequence[Tuple[str, Tuple[str, ...]]] = (
        ("2x_claude", ("fast_claude",) * 2),
        ("5x_claude", ("fast_claude",) * 5),
        ("8x_claude", ("fast_claude",) * 8),
        ("2x_chatgpt", ("fast_gpt",) * 2),
        ("5x_chatgpt", ("fast_gpt",) * 5),
        ("8x_chatgpt", ("fast_gpt",) * 8),
        ("2x_deepseek", ("fast_deepseek",) * 2),
        ("5x_deepseek", ("fast_deepseek",) * 5),
        ("8x_deepseek", ("fast_deepseek",) * 8),
        ("2x_gemini", ("fast_gemini",) * 2),
        ("5x_gemini", ("fast_gemini",) * 5),
        ("mix6_cl_ge_gp", ("fast_claude", "fast_claude", "fast_gemini", "fast_gemini", "fast_gpt", "fast_gpt")),
    )
    for topic_id in scaling_topics:
        for config_id, mkeys in scaling_specs:
            cells.append(
                RunCell(
                    run_id=make_run_id("phase3", "fast", config_id, topic_id, "anti_hedge", 1, reasoning_effort),
                    phase="phase3",
                    config_id=config_id,
                    tier="fast",
                    model_keys=mkeys,
                    topic_id=topic_id,
                    regime_id="anti_hedge",
                    seed=1,
                    rounds=rounds,
                    reasoning_effort=reasoning_effort,
                )
            )
    return cells


def plan_frontier_anchor(
    rounds: int = 12,
    reasoning_effort: str = "low",
    topic_id: str = "ai_sees_humans_threat",
    regime_id: str = "anti_hedge",
) -> List[RunCell]:
    return [
        RunCell(
            run_id=make_run_id("frontier", "frontier", config_id, topic_id, regime_id, 1, reasoning_effort),
            phase="frontier",
            config_id=config_id,
            tier="frontier",
            model_keys=mkeys,
            topic_id=topic_id,
            regime_id=regime_id,
            seed=1,
            rounds=rounds,
            reasoning_effort=reasoning_effort,
        )
        for config_id, mkeys in FRONTIER_CORE_CONFIGS
    ]
