"""Minimal alert correlation teaching package."""

from .engine import CorrelationEngine, ProcessResult
from .models import Alert, Incident

__all__ = ["Alert", "Incident", "CorrelationEngine", "ProcessResult"]
