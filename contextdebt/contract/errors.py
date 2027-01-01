"""契约层异常。所有异常都带 code，便于 CLI 与 HTTP 层映射。"""

from __future__ import annotations


class LoomError(Exception):
    """所有自定义异常的基类。"""

    code = "LOOM-ERROR"

    def __init__(self, message: str, *, code: str = "", detail: str = "") -> None:
        self.message = message
        self.detail = detail
        if code:
            self.code = code
        super().__init__(message)

    def as_dict(self) -> dict:
        d = {"code": self.code, "message": self.message}
        if self.detail:
            d["detail"] = self.detail
        return d


class ParseError(LoomError):
    code = "PARSE-ERROR"


class SpecError(LoomError):
    code = "SPEC-ERROR"


class GuardError(LoomError):
    code = "GUARD-ERROR"


class CompileError(LoomError):
    code = "COMPILE-ERROR"


class ReplayError(LoomError):
    code = "REPLAY-ERROR"


class BudgetError(LoomError):
    code = "BUDGET-ERROR"


class BackendError(LoomError):
    code = "BACKEND-ERROR"


class ConfigError(LoomError):
    code = "CONFIG-ERROR"


class NotFound(LoomError):
    code = "NOT-FOUND"
