"""The only entry point for preapproved demo requests, shared by both interfaces."""

import hashlib
import json
from pathlib import Path
from time import perf_counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .policy import review
from .assistance import prepared

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/demo.json"
FACILITIES = {"A": ("ND-1",), "B": ("MP-1", "MP-2"), "C": ("SC-1",)}
LABELS = {
    "continue": "Continue review",
    "escalate": "Escalate to analyst",
    "request": "Request evidence",
}
MAX_FACILITY_BP = 100


class Selection(BaseModel):
    """Restrict requests to named fixtures and supported interest rate shocks."""

    model_config = ConfigDict(extra="forbid", strict=True)
    case: Literal["A", "B", "C"]
    facility: Literal["ND-1", "MP-1", "MP-2", "SC-1"]
    bp: int = Field(default=0, ge=0, le=MAX_FACILITY_BP)
    mode: Literal["rules", "outage_drill"] = "rules"

    @field_validator("bp", mode="before")
    @classmethod
    def integer_basis_points(cls, value: object) -> int:
        """Reject booleans and floats before converting a loan-rate change."""
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("Basis points must be an integer")
        return value

    @model_validator(mode="after")
    def permitted(self):
        """Reject facility and shock combinations absent from the selected case."""
        if self.facility not in FACILITIES[self.case] or (self.case != "A" and self.bp):
            raise ValueError("Incompatible selection")
        return self


def load_cases():
    """Verify the packet manifest and index the three borrowers by case ID."""
    packet_bytes = DATA.read_bytes()
    if (
        hashlib.sha256(packet_bytes).hexdigest()
        != "f940849c9636b60aa9dbde7adf6766be58fb326f27a5332b7d0c212954e7eea1"
    ):
        raise ValueError("The approved packet manifest has changed.")
    docs = json.loads(packet_bytes)
    if [d["id"] for d in docs] != list(FACILITIES):
        raise ValueError("Invalid manifest")
    for d in docs:
        if set(FACILITIES[d["id"]]) != {c["facility"] for c in d["clauses"]}:
            raise ValueError("Facility mismatch")
    return {d["id"]: d for d in docs}


def analyze(selection):
    """Run the rule path and keep the requested and actual methods distinct."""
    t = perf_counter()
    d = load_cases()[selection.case]
    d["facility"] = selection.facility
    d["lender"] = next(c["lender"] for c in d["clauses"] if c["facility"] == selection.facility)
    result = review(prepared(d), selection.bp)
    return dict(
        packet=d,
        result=result,
        request=selection.model_dump(),
        actual_mode="rules",
        fallback="Simulated provider outage" if selection.mode == "outage_drill" else None,
        ms=round(1000 * (perf_counter() - t), 3),
        version="3.1.0",
    )
