class AppException(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class AuthExpiredError(AppException):
    def __init__(self, message: str = "Authentication has expired."):
        super().__init__(message)


class RateLimitError(AppException):
    def __init__(self, message: str = "Rate limit exceeded."):
        super().__init__(message)
