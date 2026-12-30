"""Restore MiniLM alone for the full-report retrieval study."""

from setup_models import hub_snapshot, manifest

if __name__ == "__main__":
    hub_snapshot(manifest("models.json")["search"], check=False)
