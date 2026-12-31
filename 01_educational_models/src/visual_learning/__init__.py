"""Deterministic educational visuals; no classifier, LLM or training calls."""
from .engine import build_visual, VisualResult, VISUAL_REVISION

__all__ = ['build_visual', 'VisualResult', 'VISUAL_REVISION']
