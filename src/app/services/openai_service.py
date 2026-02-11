"""OpenAI service for resume screening using the Responses API."""

import logging
from typing import Any

from openai import OpenAI
from pydantic import BaseModel, Field

from src.app.core.config import Settings
from src.app.core.exceptions import OpenAIServiceError

logger = logging.getLogger(__name__)


def make_strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Recursively add additionalProperties: false to all objects in a JSON schema.

    OpenAI's structured outputs require additionalProperties to be false
    at every object level in the schema.

    Args:
        schema: The JSON schema dictionary.

    Returns:
        Modified schema with additionalProperties: false at all object levels.
    """
    if not isinstance(schema, dict):
        return schema

    result = schema.copy()

    # If this is an object type, add additionalProperties: false
    if result.get("type") == "object":
        result["additionalProperties"] = False

    # Process nested properties
    if "properties" in result:
        result["properties"] = {
            key: make_strict_schema(value)
            for key, value in result["properties"].items()
        }

    # Process items in arrays
    if "items" in result:
        result["items"] = make_strict_schema(result["items"])

    # Process $defs (Pydantic uses this for nested models)
    if "$defs" in result:
        result["$defs"] = {
            key: make_strict_schema(value)
            for key, value in result["$defs"].items()
        }

    # Process anyOf, oneOf, allOf
    for key in ("anyOf", "oneOf", "allOf"):
        if key in result:
            result[key] = [make_strict_schema(item) for item in result[key]]

    return result


# Define structured output schema for OpenAI
class ImprovementItem(BaseModel):
    """Schema for improvement suggestion in OpenAI response."""

    area: str = Field(description="The specific area that needs improvement")
    suggestion: str = Field(description="Actionable suggestion for improvement")
    priority: str = Field(description="Priority level: 'high', 'medium', or 'low'")


class ResumeAnalysis(BaseModel):
    """Structured output schema for resume analysis."""

    score: int = Field(
        description="Overall match score from 0 to 100",
        ge=0,
        le=100,
    )
    feedback: str = Field(
        description="Detailed feedback on the resume quality and fit for the role"
    )
    areas_of_improvement: list[ImprovementItem] = Field(
        description="List of areas where the candidate can improve their resume or skills"
    )


DEFAULT_SYSTEM_PROMPT = """You are an expert HR recruiter and resume screening specialist with years of experience evaluating candidates for various roles. Your task is to analyze resumes and provide detailed, constructive feedback.

When analyzing a resume:
1. Evaluate the overall quality, clarity, and professionalism of the resume
2. Assess how well the candidate's experience and skills match the job requirements (if a job description is provided)
3. Identify strengths and weaknesses in the presentation of qualifications
4. Provide actionable suggestions for improvement

Scoring Guidelines:
- 90-100: Exceptional match, highly qualified candidate with excellent presentation
- 80-89: Strong match, well-qualified with minor improvements needed
- 70-79: Good match, meets most requirements with some gaps
- 60-69: Moderate match, meets some requirements but has notable gaps
- 50-59: Weak match, significant gaps in qualifications or presentation
- Below 50: Poor match, major concerns about fit or resume quality

Be thorough, fair, and constructive in your analysis. Provide specific examples from the resume to support your assessment."""


class OpenAIService:
    """Service class for interacting with OpenAI's Responses API."""

    def __init__(self, settings: Settings) -> None:
        """Initialize the OpenAI service.

        Args:
            settings: Application settings containing API configuration.
        """
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens

    async def analyze_resume(
        self,
        resume_text: str,
        job_description: str | None = None,
        custom_system_prompt: str | None = None,
    ) -> dict[str, Any]:
        """Analyze a resume using OpenAI's Responses API with structured outputs.

        Args:
            resume_text: The extracted text content of the resume.
            job_description: Optional job description text for comparison.
            custom_system_prompt: Optional custom system prompt to override default.

        Returns:
            Dictionary containing score, feedback, and areas of improvement.

        Raises:
            OpenAIServiceError: If the API call fails.
        """
        system_prompt = custom_system_prompt or DEFAULT_SYSTEM_PROMPT

        # Build the user message
        user_message_parts = ["## Resume Content\n", resume_text]

        if job_description:
            user_message_parts.extend([
                "\n\n## Job Description\n",
                job_description,
                "\n\nPlease analyze how well this resume matches the job description above.",
            ])
        else:
            user_message_parts.append(
                "\n\nNo specific job description was provided. Please provide a general assessment of this resume's quality, clarity, and effectiveness."
            )

        user_message = "".join(user_message_parts)

        try:
            # Use OpenAI's Responses API with structured outputs
            # Generate schema and make it strict for OpenAI
            schema = make_strict_schema(ResumeAnalysis.model_json_schema())

            response = self.client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "resume_analysis",
                        "schema": schema,
                        "strict": True,
                    }
                },
                max_output_tokens=self.max_tokens
            )

            # Parse the structured output
            output_text = response.output_text
            analysis = ResumeAnalysis.model_validate_json(output_text)

            logger.info(
                "Resume analysis completed",
                extra={
                    "score": analysis.score,
                    "model": self.model,
                    "has_job_description": job_description is not None,
                },
            )

            return {
                "score": analysis.score,
                "feedback": analysis.feedback,
                "areas_of_improvement": [
                    {
                        "area": item.area,
                        "suggestion": item.suggestion,
                        "priority": item.priority,
                    }
                    for item in analysis.areas_of_improvement
                ],
            }

        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise OpenAIServiceError(
                f"Failed to analyze resume: {str(e)}",
                details={"model": self.model},
            ) from e


def get_openai_service(settings: Settings) -> OpenAIService:
    """Factory function to create OpenAI service instance.

    Args:
        settings: Application settings.

    Returns:
        Configured OpenAI service instance.
    """
    return OpenAIService(settings)
