from __future__ import annotations


class ApiError(Exception):
    """Ошибка с HTTP-статусом и машинным кодом. Ответ: {"error": {"code", "message"}}."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
