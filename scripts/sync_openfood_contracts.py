"""Update KnownFood's portable snapshot from a specific openfood-schemas Git commit."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = Path("packages/core/schemas/openfood_v1")
UPSTREAM = "https://github.com/dusty-dequine/openfood-schemas"
FILES = {
    f"schemas/knownfood/{name}.v1.json": DEST / f"{name}.v1.json"
    for name in ("offer", "traceability")
}
for source in ("broadline", "local-colorado", "south-denver-retail"):
    FILES[f"fixtures/valid/offer.{source}.json"] = Path(f"scripts/demo_offers/{source}.json")
for source in ("receiving", "transformation"):
    FILES[f"fixtures/valid/traceability.{source}.json"] = Path(
        f"tests/fixtures/openfood_traceability/{source}.json"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Path to the openfood-schemas checkout")
    parser.add_argument("revision", help="Commit to snapshot")
    args = parser.parse_args()

    def git(*command: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(args.checkout), *command])

    commit = (
        git("rev-parse", "--verify", "--end-of-options", f"{args.revision}^{{commit}}")
        .decode()
        .strip()
    )
    contents = {
        destination: git("show", f"{commit}:{source}") for source, destination in FILES.items()
    }
    manifest = {
        "upstream": UPSTREAM,
        "commit": commit,
        "sha256": {
            destination.as_posix(): hashlib.sha256(content).hexdigest()
            for destination, content in contents.items()
        },
    }
    for destination, content in contents.items():
        path = ROOT / destination
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    (ROOT / DEST / "snapshot.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
