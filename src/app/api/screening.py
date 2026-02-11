"""Resume screening API endpoints."""

import logging
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from src.app.core.config import Settings, get_settings
from src.app.core.exceptions import (
    FileParsingError,
    FileSizeLimitError,
    OpenAIServiceError,
    UnsupportedFileTypeError,
)
from src.app.schemas.screening import ErrorResponse, ScreeningResult
from src.app.services.openai_service import OpenAIService, get_openai_service
from src.app.utils.file_parser import extract_text_from_file, validate_file_size

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Resume Screening"])


def get_openai_service_dependency(
    settings: Annotated[Settings, Depends(get_settings)],
) -> OpenAIService:
    """Dependency for getting OpenAI service instance."""
    return get_openai_service(settings)


@router.post(
    "/screen",
    response_model=ScreeningResult,
    summary="Screen a resume against a job description",
    description="""
    Upload a resume and optionally a job description to get an AI-powered screening analysis.
    
    The endpoint accepts resumes and job descriptions in various formats including:
    - PDF (.pdf)
    - Word Documents (.docx, .doc)
    - Plain Text (.txt, .md)
    - Rich Text Format (.rtf)
    - Excel (.xlsx, .xls)
    - PowerPoint (.pptx, .ppt)
    
    Returns a score out of 100, detailed feedback, and actionable areas of improvement.
    """,
    responses={
        200: {
            "description": "Successful screening result",
            "model": ScreeningResult,
        },
        400: {
            "description": "Bad request - invalid file or parameters",
            "model": ErrorResponse,
        },
        415: {
            "description": "Unsupported file type",
            "model": ErrorResponse,
        },
        422: {
            "description": "Validation error",
            "model": ErrorResponse,
        },
        500: {
            "description": "Internal server error",
            "model": ErrorResponse,
        },
    },
)
async def screen_resume(
    resume: Annotated[
        UploadFile,
        File(description="Resume file to analyze (required)"),
    ],
    settings: Annotated[Settings, Depends(get_settings)],
    openai_service: Annotated[OpenAIService, Depends(get_openai_service_dependency)],
    job_description: Annotated[
        UploadFile | None,
        File(description="Optional job description file for targeted analysis"),
    ] = None,
    system_prompt: Annotated[
        str | None,
        Form(
            description="Optional custom system prompt for the AI screening",
            max_length=5000,
        ),
    ] = None,
) -> ScreeningResult:
    """Screen a resume and provide AI-powered feedback.

    Args:
        resume: The resume file to analyze (required).
        settings: Application settings.
        openai_service: OpenAI service for AI analysis.
        job_description: Optional job description file for targeted analysis.
        system_prompt: Optional custom system prompt for the AI.

    Returns:
        ScreeningResult containing score, feedback, and improvement areas.

    Raises:
        HTTPException: For various error conditions.
    """
    # Validate resume file
    if not resume.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume filename is required",
        )

    # Check file extension
    resume_extension = Path(resume.filename).suffix.lower()
    if resume_extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type: {resume_extension}. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    try:
        # Read and validate resume file
        resume_content = await resume.read()
        validate_file_size(resume_content, settings.max_file_size_mb)

        # Extract text from resume
        resume_text = extract_text_from_file(resume_content, resume.filename)

        if not resume_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract any text content from the resume",
            )

        logger.info(
            "Resume text extracted",
            extra={
                "file_name": resume.filename,
                "text_length": len(resume_text),
            },
        )

        # Process job description if provided
        jd_text: str | None = None
        if job_description and job_description.filename:
            jd_extension = Path(job_description.filename).suffix.lower()
            if jd_extension not in settings.allowed_extensions:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail=f"Unsupported JD file type: {jd_extension}. Allowed: {', '.join(settings.allowed_extensions)}",
                )

            jd_content = await job_description.read()
            validate_file_size(jd_content, settings.max_file_size_mb)
            jd_text = extract_text_from_file(jd_content, job_description.filename)

            logger.info(
                "Job description text extracted",
                extra={
                    "file_name": job_description.filename,
                    "text_length": len(jd_text) if jd_text else 0,
                },
            )

        # Perform AI analysis
        result = await openai_service.analyze_resume(
            resume_text=resume_text,
            job_description=jd_text,
            custom_system_prompt=system_prompt,
        )

        return ScreeningResult(**result)

    except FileSizeLimitError as e:
        logger.warning(f"File size limit exceeded: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        ) from e

    except UnsupportedFileTypeError as e:
        logger.warning(f"Unsupported file type: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=e.message,
        ) from e

    except FileParsingError as e:
        logger.error(f"File parsing error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse file: {e.message}",
        ) from e

    except OpenAIServiceError as e:
        logger.error(f"OpenAI service error: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI analysis failed: {e.message}",
        ) from e

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise

    except Exception as e:
        logger.exception("Unexpected error during resume screening")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred: {str(e)}",
        ) from e
