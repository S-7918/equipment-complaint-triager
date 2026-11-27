from typing import Literal
from pydantic import BaseModel, Field, field_validator


class ComplaintTriage(BaseModel):
    equipment: str = Field(
        ...,
        description="Name or model of the medical equipment mentioned (e.g., 'MRI Scanner', 'Infusion Pump', 'Ventilator'). Use 'Unknown' if not specified.",
    )
    urgency: Literal["Low", "Medium", "High", "Critical"] = Field(
        ...,
        description="Urgency level based on patient safety and clinical impact.",
    )
    hospital: str = Field(
        ...,
        description="Name of the hospital or clinic reporting the issue. Use 'Unknown' if not mentioned.",
    )
    next_action: Literal[
        "Dispatch Field Engineer Immediately",
        "Schedule Routine Maintenance",
        "Remote Diagnostics & Triage",
        "Escalate to Clinical Safety Team",
        "Request Additional Information",
    ] = Field(
        ...,
        description="Standardized immediate operational next step.",
    )

    @field_validator("equipment", "hospital")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field cannot be empty or whitespace")
        return v.strip()