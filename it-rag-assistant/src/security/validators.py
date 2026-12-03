"""Request input validation for user questions."""

from __future__ import annotations

from fastapi import HTTPException, status

MAX_QUESTION_LENGTH = 500


def validate_question(q: str | bytes) -> str:
    """Validate and normalize a user question, raising HTTPException on invalid input."""
    if isinstance(q, bytes):
        try:
            text = q.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question must be valid UTF-8.",
            ) from exc
    elif isinstance(q, str):
        try:
            q.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question contains invalid non-UTF-8 characters.",
            ) from exc
        text = q
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must be a UTF-8 string.",
        )

    cleaned = text.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must not be empty.",
        )

    if len(cleaned) > MAX_QUESTION_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Question exceeds maximum length of {MAX_QUESTION_LENGTH} characters.",
        )

    if not any(ch.isalnum() for ch in cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must contain alphanumeric characters, not only punctuation.",
        )

    return cleaned
