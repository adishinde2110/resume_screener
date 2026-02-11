"""Pydantic schemas for resume screening API."""

from pydantic import BaseModel, Field


class AreaOfImprovement(BaseModel):
    """Schema for a single area of improvement."""

    area: str = Field(
        ...,
        description="The specific area that needs improvement",
        examples=["Technical Skills", "Work Experience", "Education"],
    )
    suggestion: str = Field(
        ...,
        description="Actionable suggestion for improvement",
        examples=["Consider adding more specific technical skills relevant to the role"],
    )
    priority: str = Field(
        default="medium",
        description="Priority level for this improvement",
        examples=["high", "medium", "low"],
    )


class ScreeningResult(BaseModel):
    """Schema for the resume screening result."""

    score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall match score out of 100",
        examples=[75],
    )
    feedback: str = Field(
        ...,
        description="Detailed feedback on the resume",
        examples=[
            "The candidate shows strong technical skills aligned with the job requirements..."
        ],
    )
    areas_of_improvement: list[AreaOfImprovement] = Field(
        default_factory=list,
        description="List of areas where the candidate can improve",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "score": 78,
                    "feedback": "The candidate demonstrates strong technical skills in Python and cloud technologies. Their 5 years of experience aligns well with the senior developer requirements. However, the resume could benefit from more specific quantifiable achievements.",
                    "areas_of_improvement": [
                        {
                            "area": "Quantifiable Achievements",
                            "suggestion": "Add specific metrics like 'reduced deployment time by 40%' or 'managed team of 5 developers'",
                            "priority": "high",
                        },
                        {
                            "area": "Keywords Optimization",
                            "suggestion": "Include more industry-specific keywords from the job description",
                            "priority": "medium",
                        },
                    ],
                }
            ]
        }
    }


class ScreeningRequest(BaseModel):
    """Schema for resume screening request metadata."""

    system_prompt: str | None = Field(
        default=None,
        description="Optional custom system prompt for the AI screening",
        max_length=5000,
        examples=[
            "You are an expert HR recruiter focusing on technical roles. Be strict with technical skill matching."
        ],
    )


class ErrorResponse(BaseModel):
    """Schema for error responses."""

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: str | None = Field(default=None, description="Additional error details")


class HealthResponse(BaseModel):
    """Schema for health check response."""

    status: str = Field(default="healthy", description="Health status")
    version: str = Field(..., description="Application version")
