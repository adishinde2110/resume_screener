"""Custom exceptions for the application."""

from typing import Any


class ResumeScreenerError(Exception):
    """Base exception for Resume Screener application."""

    def __init__(self, message: str, details: Any = None) -> None:
        self.message = message
        self.details = details
        super().__init__(self.message)


class FileParsingError(ResumeScreenerError):
    """Exception raised when file parsing fails."""

    pass


class UnsupportedFileTypeError(ResumeScreenerError):
    """Exception raised when an unsupported file type is uploaded."""

    pass


class FileSizeLimitError(ResumeScreenerError):
    """Exception raised when file size exceeds the limit."""

    pass


class OpenAIServiceError(ResumeScreenerError):
    """Exception raised when OpenAI API call fails."""

    pass


class ValidationError(ResumeScreenerError):
    """Exception raised for input validation errors."""

    pass
