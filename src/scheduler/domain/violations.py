from dataclasses import dataclass


@dataclass(frozen=True)
class ConstraintViolation:
    code: str
    message: str
    entities: tuple[str, ...] = ()
    unverified: bool = False
    policy_name: str | None = None

    @property
    def is_policy_unverified(self) -> bool:
        return self.unverified
