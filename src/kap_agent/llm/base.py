"""Provider-agnostic LLM types and the LLMClient interface.

The agent only ever talks to these types. Provider SDK objects (Gemini, ...) are
converted to and from them inside each provider implementation.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Role = Literal["user", "assistant", "tool"]


@dataclass(frozen=True)
class ToolSpec:
    """A tool the model may call. `parameters` is a JSON Schema object."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    """A request from the model to run a tool.

    `extra` carries opaque provider data (e.g. Gemini thought signatures) that must be
    echoed back in the next request. The agent passes it along without reading it.
    """

    name: str
    args: dict[str, Any]
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolResult:
    """Our answer to a ToolCall. Errors are returned as data, never raised to the model."""

    name: str
    content: Any
    is_error: bool = False


@dataclass(frozen=True)
class Message:
    """One turn of the conversation.

    - user:      `text`, optionally `images` (base64-encoded PNG, kept as text so the
                 message stays JSON-serializable and hashable for the cache)
    - assistant: `text` and/or `tool_calls`
    - tool:      `tool_results` (one per call from the previous assistant turn)
    """

    role: Role
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    tool_results: tuple[ToolResult, ...] = ()
    images: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Message:
        return cls(
            role=data["role"],
            text=data.get("text", ""),
            tool_calls=tuple(ToolCall(**c) for c in data.get("tool_calls", ())),
            tool_results=tuple(ToolResult(**r) for r in data.get("tool_results", ())),
            images=tuple(data.get("images", ())),
        )


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass(frozen=True)
class LLMResponse:
    """What a single model call returns. No tool_calls means the model is done."""

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    usage: Usage = field(default_factory=Usage)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LLMResponse:
        return cls(
            text=data.get("text", ""),
            tool_calls=tuple(ToolCall(**c) for c in data.get("tool_calls", ())),
            usage=Usage(**data.get("usage", {})),
        )


class LLMClient(ABC):
    """Interface every provider implements."""

    @abstractmethod
    def generate(
        self,
        messages: list[Message],
        tools: list[ToolSpec] | None = None,
        system: str | None = None,
    ) -> LLMResponse:
        """Run one model call over the conversation and return its response."""
