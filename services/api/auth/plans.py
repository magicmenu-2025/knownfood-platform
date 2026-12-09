"""Manual commercial grants use a versioned key prefix; legacy keys retain their tier."""

from dataclasses import dataclass
from datetime import UTC, datetime

from packages.core.enums import ApiTier


@dataclass(frozen=True)
class PaidPlan:
    prefix: str
    credits: int
    rpm: int
    batch: int
    prepaid: bool = False


PAID_PLANS = {
    "starter": PaidPlan("kf1.st.", 10_000, 60, 50),
    "growth": PaidPlan("kf1.gr.", 75_000, 300, 100),
    "scale": PaidPlan("kf1.sc.", 350_000, 600, 100),
    "enterprise": PaidPlan("kf1.en.", 1_500_000, 600, 100),
    "pack-10k": PaidPlan("kf1.p1.", 10_000, 60, 50, prepaid=True),
    "pack-50k": PaidPlan("kf1.p5.", 50_000, 60, 50, prepaid=True),
}
LIMITS = {ApiTier.FREE: (500, 10), ApiTier.DEV: (50_000, 300)}
SANDBOX_DAILY = 50
SANDBOX_BATCH = 5


def pack_expiry(created: datetime) -> datetime:
    """The same UTC instant 12 calendar months later, clamped for February 29."""
    start = created.astimezone(UTC)
    day = 28 if (start.month, start.day) == (2, 29) else start.day
    return start.replace(year=start.year + 1, day=day)
