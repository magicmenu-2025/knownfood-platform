from dataclasses import dataclass
from enum import StrEnum


class ApiTier(StrEnum):
    SANDBOX = "SANDBOX"
    MISSION_GRANT = "MISSION_GRANT"
    CREDIT_PACK = "CREDIT_PACK"
    STARTER = "STARTER"
    GROWTH = "GROWTH"
    SCALE = "SCALE"
    ENTERPRISE = "ENTERPRISE"

    FREE_COMMONS = SANDBOX
    COMMERCIAL_METERED = ENTERPRISE

    @classmethod
    def _missing_(cls, value: object) -> "ApiTier | None":
        if isinstance(value, str):
            return cls.__members__.get(value)
        return None


PUBLIC_LICENSE = "CC-BY-SA-4.0"
COMMERCIAL_LICENSE = "COMMERCIAL_CLEAN_ROOM"


@dataclass(frozen=True)
class TierConfig:
    monthly_credit_quota: int
    daily_credit_quota: int | None
    rpm_limit: int
    data_license: str


TIERS = {
    ApiTier.SANDBOX: TierConfig(500, 50, 10, "CC-BY-SA-4.0-NONCOMMERCIAL"),
    ApiTier.MISSION_GRANT: TierConfig(25_000, None, 60, "CC-BY-SA-4.0-MISSION"),
    ApiTier.CREDIT_PACK: TierConfig(0, None, 60, COMMERCIAL_LICENSE),
    ApiTier.STARTER: TierConfig(10_000, None, 60, COMMERCIAL_LICENSE),
    ApiTier.GROWTH: TierConfig(75_000, None, 300, COMMERCIAL_LICENSE),
    ApiTier.SCALE: TierConfig(350_000, None, 600, COMMERCIAL_LICENSE),
    ApiTier.ENTERPRISE: TierConfig(1_500_000, None, 1_200, COMMERCIAL_LICENSE),
}
