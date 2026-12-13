"""Domain errors that carry an HTTP status so services never import FastAPI."""


class HttpError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def bad_request(msg: str) -> HttpError: return HttpError(400, msg)
def unauthorized(msg: str) -> HttpError: return HttpError(401, msg)
def forbidden(msg: str) -> HttpError: return HttpError(403, msg)
def not_found(msg: str) -> HttpError: return HttpError(404, msg)
def conflict(msg: str) -> HttpError: return HttpError(409, msg)
