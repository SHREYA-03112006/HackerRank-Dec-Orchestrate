"""Structural provider contract shared by reasoning and creative adapters."""

from typing import Any, Dict, Protocol


class ModelProvider(Protocol):
    model: str
    source: str

    def generate_text(self, prompt: str) -> Dict[str, Any]: ...

    def generate_creative(self, prompt: str, images: list[dict[str, Any]]) -> Dict[str, Any]: ...
