"""Local worker — re-exports from worker_builders for direct import compatibility."""
from agents.workers.worker_builders import build_local_worker as build_worker

__all__ = ["build_worker"]
