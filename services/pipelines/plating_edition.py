"""Archive the exact release evidence bytes before applying migration 0004."""

from pathlib import Path

from packages.core.enums import LicenseTier
from services.pipelines.connectors.source import archive


def main() -> None:
    source = Path(__file__).resolve().parents[2] / "packages/core/gastrophysics/catalog-v1.json"
    archive(
        source.read_bytes(),
        "gastrophysics",
        "https://knowing.food/specs/stack2/khb-0004",
        LicenseTier.PUBLIC_FACTUAL_CLEAN,
    )


if __name__ == "__main__":
    main()
