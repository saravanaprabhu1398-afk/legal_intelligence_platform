"""Domain errors shared by all modules. Interfaces translate these into HTTP or MCP errors."""


class LipError(Exception):
    """Base class for errors an interface may show to a caller."""

    code = "lip_error"


class NotImplementedYet(LipError):
    """A planned capability that has not been built yet. Maps to HTTP 501."""

    code = "not_implemented"

    def __init__(self, capability: str, phase: int) -> None:
        self.capability = capability
        self.phase = phase
        super().__init__(f"{capability} is planned for phase {phase} (docs/EXECUTION_PLAN.md)")


class NotFound(LipError):
    """The requested object does not exist or is not visible to the caller. Maps to HTTP 404."""

    code = "not_found"
