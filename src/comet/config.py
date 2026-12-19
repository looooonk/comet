from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from comet.engine.contracts import EVICTION_SCHEDULES, retention_target, validate_model


def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _number(value: object, name: str, minimum: float, maximum: float = math.inf) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be finite and in [{minimum}, {maximum}]")


@dataclass(frozen=True)
class Sampling:
    temperature: float
    top_p: float
    max_new_tokens: int
    enable_thinking: bool


@dataclass(frozen=True)
class Triggers:
    fixed_tool_calls: int
    dynamic_context_tokens: int
    dynamic_tool_calls: int
    dynamic_rule: str
    symptom_markers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Engine:
    model: str
    model_revision: str
    tokenizer_revision: str
    dtype: str
    max_context_tokens: int
    workspace_reserve_bytes: int
    prefill_chunk_tokens: int
    device_name: str | None = None
    backend: str = "native_minisgl"


@dataclass(frozen=True)
class Condition:
    id: str
    method: str
    retention: float
    recovery: str
    max_attempts: int
    protect_prompt: bool = False
    reminder: bool = False
    prompt_outside_budget: bool = False
    eviction_schedule: str = "chunk"
    entry_budget: int | None = None

    def to_dict(self) -> dict:
        data = asdict(self)
        for name in ("protect_prompt", "reminder", "prompt_outside_budget"):
            if data[name] is False:
                del data[name]
        if data["eviction_schedule"] == "chunk":
            del data["eviction_schedule"]
        if data["entry_budget"] is None:
            del data["entry_budget"]
        return data


@dataclass(frozen=True)
class AgentProtocol:
    max_consecutive_errors: int = 0
    require_executable: bool = False


@dataclass(frozen=True)
class EnvironmentWarmup:
    task_id: str
    seed: int


@dataclass(frozen=True)
class Experiment:
    schema_version: int
    experiment_id: str
    stage: str
    split: str
    task_ids: list[str]
    seeds: list[int]
    budget_seconds: float
    peak_vram_bytes: int
    max_attempts: int
    engine: Engine
    sampling: Sampling
    triggers: Triggers
    conditions: list[Condition]
    prompt: str
    checkpoint_after_tool_calls: int | None
    frozen: dict | None
    notes: str
    agent: AgentProtocol = field(default_factory=AgentProtocol)
    environment_warmup: EnvironmentWarmup | None = None
    retention_diagnostic: bool = False

    @classmethod
    def load(cls, path: str | Path, *, allow_unfrozen: bool = False) -> Experiment:
        return cls.from_dict(_load(Path(path), set()), allow_unfrozen=allow_unfrozen)

    @classmethod
    def from_dict(cls, data: dict, *, allow_unfrozen: bool = False) -> Experiment:
        data = dict(data)
        for name, kind in (("engine", Engine), ("sampling", Sampling), ("triggers", Triggers)):
            data[name] = kind(**data[name])
        markers = data["triggers"].symptom_markers
        if isinstance(markers, list):
            data["triggers"] = replace(data["triggers"], symptom_markers=tuple(markers))
        data["agent"] = AgentProtocol(**data.get("agent", {}))
        if data.get("environment_warmup") is not None:
            data["environment_warmup"] = EnvironmentWarmup(**data["environment_warmup"])
        data["conditions"] = [Condition(**c) for c in data["conditions"]]
        result = cls(**data)
        result.validate(allow_unfrozen=allow_unfrozen)
        return result

    def validate(self, *, allow_unfrozen: bool = False) -> None:
        if self.schema_version != 1 or self.stage not in {"pilot", "diagnostic", "final"}:
            raise ValueError("Unsupported schema version or experiment stage")
        if self.split not in {"train", "dev", "test_normal", "test_challenge"}:
            raise ValueError("Use an explicit AppWorld split")
        if self.stage != "final" and self.split not in {"train", "dev"}:
            raise ValueError("Pilot and diagnostic tuning must use train/dev")
        if self.stage == "final" and self.split not in {"test_normal", "test_challenge"}:
            raise ValueError("Final evaluation requires an explicit test split")
        if self.stage == "final" and not allow_unfrozen:
            if not self.frozen or self.frozen.get("settings_digest") != self.settings_digest:
                raise ValueError("Final evaluation requires a matching frozen settings record")
            if not self.frozen.get("pilot_evidence"):
                raise ValueError("Freeze must identify measured train/dev pilot evidence")
        for name, values in (("task_ids", self.task_ids), ("seeds", self.seeds)):
            if not values or len(values) != len(set(values)):
                raise ValueError(f"{name} must be nonempty and unique")
        if any(
            not isinstance(t, str) or not t or not t.replace("_", "").isalnum()
            for t in self.task_ids
        ):
            raise ValueError("Invalid AppWorld task ID")
        if not self.experiment_id or not self.prompt.strip():
            raise ValueError("experiment_id and prompt are required")
        for seed in self.seeds:
            _number(seed, "seed", 0, 2**32 - 1)
            if not isinstance(seed, int):
                raise ValueError("seeds must be integers")
        for name, value in (
            ("max_attempts", self.max_attempts),
            ("peak_vram_bytes", self.peak_vram_bytes),
            ("max_context_tokens", self.engine.max_context_tokens),
            ("workspace_reserve_bytes", self.engine.workspace_reserve_bytes),
            ("prefill_chunk_tokens", self.engine.prefill_chunk_tokens),
            ("max_new_tokens", self.sampling.max_new_tokens),
            ("fixed_tool_calls", self.triggers.fixed_tool_calls),
            ("dynamic_context_tokens", self.triggers.dynamic_context_tokens),
            ("dynamic_tool_calls", self.triggers.dynamic_tool_calls),
        ):
            _number(value, name, 1)
            if not isinstance(value, int):
                raise ValueError(f"{name} must be an integer")
        _number(self.budget_seconds, "budget_seconds", 0.001)
        _number(self.sampling.temperature, "temperature", 0)
        _number(self.sampling.top_p, "top_p", 1e-9, 1)
        if not isinstance(self.sampling.enable_thinking, bool):
            raise ValueError("enable_thinking must be boolean")
        _number(self.agent.max_consecutive_errors, "max_consecutive_errors", 0)
        if not isinstance(self.agent.max_consecutive_errors, int):
            raise ValueError("max_consecutive_errors must be an integer")
        if not isinstance(self.agent.require_executable, bool):
            raise ValueError("require_executable must be boolean")
        if self.environment_warmup is not None:
            task_id = self.environment_warmup.task_id
            if (
                not isinstance(task_id, str)
                or not task_id
                or not task_id.replace("_", "").isalnum()
            ):
                raise ValueError("Invalid environment_warmup task ID")
            seed = self.environment_warmup.seed
            _number(seed, "environment_warmup seed", 0, 2**32 - 1)
            if not isinstance(seed, int):
                raise ValueError("environment_warmup seed must be an integer")
        if self.triggers.dynamic_rule not in {"and", "or"}:
            raise ValueError("dynamic_rule must be and or or")
        markers = self.triggers.symptom_markers
        if (
            not isinstance(markers, tuple)
            or any(not isinstance(m, str) or not m.strip() for m in markers)
            or len(set(markers)) != len(markers)
        ):
            raise ValueError("symptom_markers must be unique nonempty strings")
        if not isinstance(self.retention_diagnostic, bool):
            raise ValueError("retention_diagnostic must be boolean")
        prefixed = any(c.protect_prompt or c.prompt_outside_budget for c in self.conditions)
        scheduled = any(c.eviction_schedule != "chunk" for c in self.conditions)
        budgeted = any(c.entry_budget is not None for c in self.conditions)
        reminded = any(c.reminder for c in self.conditions)
        controls = markers or prefixed or scheduled or budgeted or reminded
        if controls and self.stage == "diagnostic":
            # A restored branch inherits tool and symptom counts from its full-cache source.
            raise ValueError("Exploratory controls are undefined for checkpoint diagnostics")
        if self.engine.backend != "transformers_hybrid" and (self.retention_diagnostic or prefixed):
            raise ValueError("Prompt controls and their diagnostic require the hybrid backend")
        if self.engine.backend != "transformers_hybrid" and (scheduled or budgeted):
            raise ValueError("An eviction schedule or entry budget requires the hybrid backend")
        if self.engine.dtype != "bfloat16":
            raise ValueError("All supported models require BF16")
        if self.engine.device_name is not None and (
            not isinstance(self.engine.device_name, str) or not self.engine.device_name.strip()
        ):
            raise ValueError("device_name must be an explicit GPU model name")
        profile = validate_model(
            self.engine.model, self.engine.model_revision, self.engine.tokenizer_revision
        )
        if self.engine.backend != profile.get("backend", "native_minisgl"):
            raise ValueError("model architecture does not match the selected backend")
        if self.engine.model not in {"Qwen/Qwen3-8B", "Qwen/Qwen3.5-9B"} and self.stage != "pilot":
            raise ValueError(
                f"{self.engine.model} is an exploratory pilot model; "
                "the research contract uses Qwen3-8B"
            )
        if self.sampling.enable_thinking and not profile["supports_thinking"]:
            raise ValueError(f"{self.engine.model} requires enable_thinking=false")
        if self.engine.workspace_reserve_bytes >= self.peak_vram_bytes:
            raise ValueError("Workspace reserve must fit inside the total VRAM cap")
        if self.sampling.max_new_tokens > self.engine.max_context_tokens:
            raise ValueError("Generation limit cannot exceed context limit")
        if not self.conditions or len({c.id for c in self.conditions}) != len(self.conditions):
            raise ValueError("Conditions must be nonempty with unique IDs")
        for c in self.conditions:
            if not c.id or any(x not in "abcdefghijklmnopqrstuvwxyz0123456789_-" for x in c.id):
                raise ValueError("Condition IDs must be safe lowercase names")
            if c.method not in {"full", "streamingllm", "rkv", "agentkv"}:
                raise ValueError(f"Unknown eviction method: {c.method}")
            if c.recovery not in {"never", "fixed", "dynamic", "symptom", "login_error"}:
                raise ValueError(f"Unknown recovery policy: {c.recovery}")
            if c.recovery == "symptom" and not markers:
                raise ValueError("Symptom recovery requires symptom_markers")
            flags = (c.protect_prompt, c.reminder, c.prompt_outside_budget)
            if not all(isinstance(flag, bool) for flag in flags):
                raise ValueError(
                    "protect_prompt, reminder and prompt_outside_budget must be boolean"
                )
            if c.eviction_schedule not in EVICTION_SCHEDULES:
                raise ValueError(f"Unknown eviction schedule: {c.eviction_schedule!r}")
            if c.eviction_schedule == "reference" and c.recovery != "never":
                # The pinned engine has no rebuild, so what one would evict is undefined.
                raise ValueError("A rebuild is undefined under the reference eviction schedule")
            budget = c.entry_budget
            if budget is not None:
                if isinstance(budget, bool) or not isinstance(budget, int) or budget <= 0:
                    raise ValueError("entry_budget must be a positive integer")
                if budget >= self.engine.max_context_tokens:
                    raise ValueError("An entry budget at the context limit can never bind")
                if c.protect_prompt or c.prompt_outside_budget:
                    raise ValueError("An entry budget excludes the prompt prefix options")
            retention_target(0, c.retention, c.method, entry_budget=budget or 0)
            if c.method == "full":
                prefixed = c.protect_prompt or c.prompt_outside_budget
                changed = prefixed or c.eviction_schedule != "chunk"
                if c.retention != 1 or c.recovery != "never" or changed:
                    raise ValueError("Full-cache controls disable eviction and recovery")
            if (
                isinstance(c.max_attempts, bool)
                or not isinstance(c.max_attempts, int)
                or c.max_attempts not in {1, self.max_attempts}
            ):
                raise ValueError("Condition attempt limit must be 1 or the shared N")
        if self.checkpoint_after_tool_calls is not None:
            _number(self.checkpoint_after_tool_calls, "checkpoint_after_tool_calls", 1)
            if not isinstance(self.checkpoint_after_tool_calls, int):
                raise ValueError("Checkpoint tool count must be integer")
        if self.stage == "diagnostic" and self.checkpoint_after_tool_calls is None:
            raise ValueError("Diagnostics require an explicit checkpoint boundary")
        if self.stage == "diagnostic" and self.max_attempts != 1:
            raise ValueError("A diagnostic cell is one continuation of its shared checkpoint")

    def to_dict(self) -> dict:
        data = asdict(self)
        data["conditions"] = [c.to_dict() for c in self.conditions]
        if self.triggers.symptom_markers:
            data["triggers"]["symptom_markers"] = list(self.triggers.symptom_markers)
        else:
            del data["triggers"]["symptom_markers"]
        if self.engine.device_name is None:
            del data["engine"]["device_name"]
        if self.engine.backend == "native_minisgl":
            del data["engine"]["backend"]
        if not self.agent.require_executable:
            del data["agent"]["require_executable"]
        if self.environment_warmup is None:
            del data["environment_warmup"]
        if not self.retention_diagnostic:
            del data["retention_diagnostic"]
        return data

    @property
    def settings_digest(self) -> str:
        data = self.to_dict()
        data.pop("frozen")
        data.pop("notes")
        return digest(data)

    @property
    def digest(self) -> str:
        return digest(self.to_dict())


def comparison_matrix(max_attempts: int) -> list[Condition]:
    controls = [
        Condition("full_once", "full", 1.0, "never", 1),
        Condition("full_best_of_n", "full", 1.0, "never", max_attempts),
    ]
    return controls + [
        Condition(
            f"{method}_{int(retention * 100)}_{policy}", method, retention, policy, max_attempts
        )
        for method in ("streamingllm", "rkv", "agentkv")
        for retention in (0.8, 0.5, 0.25)
        for policy in ("never", "fixed", "dynamic")
    ]


def attempt_seed(seed: int, attempt_index: int) -> int:
    return int(digest([seed, attempt_index])[:8], 16)


def _load(path: Path, seen: set[Path]) -> dict:
    path = path.resolve()
    if path in seen:
        raise ValueError(f"Configuration inheritance cycle: {path}")
    data = json.loads(path.read_text())
    parent = data.pop("extends", None)
    if parent is None:
        return data
    base = _load(path.parent / parent, seen | {path})
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = {**base[key], **value}
        else:
            base[key] = value
    return base
