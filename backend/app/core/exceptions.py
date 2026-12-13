from __future__ import annotations

import uuid
from typing import Any
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


class AppError(HTTPException):
    """RFC 9457 Problem Details compatible structured domain exception."""

    def __init__(
        self,
        status_code: int,
        code: str,
        detail: str,
        title: str | None = None,
        rule_id: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(status_code=status_code, detail=detail)
        self.code = code
        self.title = title or code.replace("_", " ").title()
        self.rule_id = rule_id
        self.extra = extra or {}


def conflict_error(code: str, detail: str, extra: dict[str, Any] | None = None) -> AppError:
    return AppError(status.HTTP_409_CONFLICT, code, detail, extra=extra)


def business_rule_error(
    rule_id: str, detail: str, code: str = "BUSINESS_RULE_VIOLATION", extra: dict[str, Any] | None = None
) -> AppError:
    return AppError(
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        code,
        detail,
        rule_id=rule_id,
        extra=extra,
    )


def forbidden_error(detail: str = "Permission denied", code: str = "FORBIDDEN") -> AppError:
    return AppError(status.HTTP_403_FORBIDDEN, code, detail)


def not_found_error(detail: str = "Resource not found", code: str = "NOT_FOUND") -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, code, detail)


def bad_request_error(code: str, detail: str, extra: dict[str, Any] | None = None) -> AppError:
    return AppError(status.HTTP_400_BAD_REQUEST, code, detail, extra=extra)


def build_problem_response(request: Request, exc: AppError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None) or str(uuid.uuid4())
    payload: dict[str, Any] = {
        "type": f"https://hms-bmc.local/errors/{exc.code.lower()}",
        "title": exc.title,
        "status": exc.status_code,
        "code": exc.code,
        "detail": exc.detail,
        "request_id": request_id,
    }
    if exc.rule_id:
        payload["rule_id"] = exc.rule_id
    if exc.extra:
        payload.update(exc.extra)
    return JSONResponse(status_code=exc.status_code, content=payload)
