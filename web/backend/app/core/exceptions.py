class AppException(Exception):
    status_code = 500
    code = "INTERNAL_ERROR"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class AuthenticationError(AppException):
    status_code = 401
    code = "AUTHENTICATION_ERROR"


class NotFoundError(AppException):
    status_code = 404
    code = "NOT_FOUND"


class ConflictError(AppException):
    status_code = 409
    code = "CONFLICT"


class ValidationError(AppException):
    status_code = 422
    code = "VALIDATION_ERROR"


class RateLimitError(AppException):
    status_code = 429
    code = "RATE_LIMITED"


class AIServiceError(AppException):
    status_code = 502
    code = "AI_SERVICE_ERROR"
