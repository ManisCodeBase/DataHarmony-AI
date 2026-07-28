"""Salesforce worker — re-exports from worker_builders for direct import compatibility."""
from agents.workers.worker_builders import build_salesforce_worker as build_worker

__all__ = ["build_worker"]
