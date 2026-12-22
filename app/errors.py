import logging

import pymysql
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)

CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "validation_error",
}


def error_response(status_code, code, message, details=None, headers=None):
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
        headers=headers,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code = CODES.get(exc.status_code, "http_error")
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return error_response(exc.status_code, code, message, headers=getattr(exc, "headers", None))


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = []
    for err in exc.errors():
        loc = [str(part) for part in err["loc"]]
        details.append(
            {
                "location": loc[0],
                "field": ".".join(loc[1:]) or None,
                "message": err["msg"],
            }
        )
    return error_response(422, "validation_error", "Request validation failed", details)


async def database_exception_handler(request: Request, exc: pymysql.MySQLError):
    logger.error("Database error: %s", type(exc).__name__)
    if isinstance(exc, (pymysql.err.OperationalError, pymysql.err.InterfaceError)):
        return error_response(503, "database_unavailable", "The database is currently unavailable")
    return error_response(500, "database_error", "A database error occurred")


async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error", exc_info=exc)
    return error_response(500, "internal_error", "Internal server error")


def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(pymysql.MySQLError, database_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

