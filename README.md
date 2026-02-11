# Resume Screener API

An AI-powered resume screening service built with FastAPI and OpenAI's Responses API. Upload resumes and job descriptions to get detailed scoring, feedback, and improvement suggestions.

## Features

- **Multi-format Support**: Accepts PDF, DOCX, TXT, RTF, XLSX, PPTX files
- **AI-Powered Analysis**: Uses OpenAI's latest Responses API with structured outputs
- **Customizable**: Optional system prompts for specialized screening criteria
- **Detailed Feedback**: Score (0-100), comprehensive feedback, and prioritized improvement areas
- **Production Ready**: Proper error handling, logging, and validation

## Project Structure

```
resume_screener/
├── src/
│   └── app/
│       ├── api/              # API routes/endpoints
│       │   └── screening.py  # Resume screening endpoint
│       ├── core/             # Core configuration
│       │   ├── config.py     # Settings and environment config
│       │   └── exceptions.py # Custom exceptions
│       ├── schemas/          # Pydantic models
│       │   └── screening.py  # Request/Response schemas
│       ├── services/         # Business logic
│       │   └── openai_service.py  # OpenAI integration
│       ├── utils/            # Utility functions
│       │   └── file_parser.py     # File parsing utilities
│       └── main.py           # FastAPI application
├── pyproject.toml            # Project configuration
├── .env.example              # Environment variables template
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- OpenAI API key

### Installation

1. Clone the repository and navigate to the project directory:
   ```bash
   cd resume_screener
   ```

2. Install dependencies with uv:
   ```bash
   uv sync
   ```

3. Create your environment file:
   ```bash
   cp .env.example .env
   ```

4. Edit `.env` and add your OpenAI API key:
   ```
   OPENAI_API_KEY=your-api-key-here
   ```

### Running the Server

Start the development server:

```bash
uv run uvicorn src.app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs (Swagger)**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Usage

### Screen Resume Endpoint

**POST** `/api/v1/screen`

Screen a resume and get AI-powered analysis.

#### Request Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `resume` | File | Yes | Resume file (PDF, DOCX, TXT, etc.) |
| `job_description` | File | No | Job description file for targeted analysis |
| `system_prompt` | String | No | Custom system prompt for the AI |

#### Example Request (cURL)

```bash
# Basic resume screening
curl -X POST "http://localhost:8000/api/v1/screen" \
  -F "resume=@resume.pdf"

# With job description
curl -X POST "http://localhost:8000/api/v1/screen" \
  -F "resume=@resume.pdf" \
  -F "job_description=@job_description.txt"

# With custom system prompt
curl -X POST "http://localhost:8000/api/v1/screen" \
  -F "resume=@resume.pdf" \
  -F "job_description=@job_description.txt" \
  -F "system_prompt=Focus on technical skills and be strict with years of experience requirements."
```

#### Example Response

```json
{
  "score": 78,
  "feedback": "The candidate demonstrates strong technical skills in Python and cloud technologies. Their 5 years of experience aligns well with the senior developer requirements. However, the resume could benefit from more specific quantifiable achievements.",
  "areas_of_improvement": [
    {
      "area": "Quantifiable Achievements",
      "suggestion": "Add specific metrics like 'reduced deployment time by 40%' or 'managed team of 5 developers'",
      "priority": "high"
    },
    {
      "area": "Keywords Optimization",
      "suggestion": "Include more industry-specific keywords from the job description",
      "priority": "medium"
    }
  ]
}
```

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | Required | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-5-nano` | OpenAI model to use |
| `OPENAI_MAX_TOKENS` | `16384` | Max tokens for response |
| `MAX_FILE_SIZE_MB` | `10` | Max file size in MB |
| `DEBUG` | `false` | Enable debug mode |
| `ENVIRONMENT` | `development` | Environment name |

## Supported File Formats

- **PDF**: `.pdf`
- **Word**: `.docx`, `.doc`
- **Text**: `.txt`, `.md`
- **Rich Text**: `.rtf`
- **Excel**: `.xlsx`, `.xls`
- **PowerPoint**: `.pptx`, `.ppt`

## Scoring Guidelines

| Score Range | Rating | Description |
|-------------|--------|-------------|
| 90-100 | Exceptional | Highly qualified with excellent presentation |
| 80-89 | Strong | Well-qualified with minor improvements needed |
| 70-79 | Good | Meets most requirements with some gaps |
| 60-69 | Moderate | Meets some requirements but has notable gaps |
| 50-59 | Weak | Significant gaps in qualifications |
| Below 50 | Poor | Major concerns about fit or quality |

## Development

### Running Tests

```bash
uv run pytest
```

### Code Quality

```bash
# Install dev dependencies
uv sync --dev

# Run linting
uv run ruff check src/

# Run type checking
uv run mypy src/
```

## License

MIT License
