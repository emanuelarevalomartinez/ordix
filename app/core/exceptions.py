class DomainError(Exception):
    code: str = "domain_error"
    status_code: int = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)

class NotFoundError(DomainError):
    code = "not_found"
    status_code = 404

class ConflictError(DomainError):
    code = "conflict"
    status_code = 409