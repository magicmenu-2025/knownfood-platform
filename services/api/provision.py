"""Operator-only manual provisioning. Both steps can run without a payment provider."""

import argparse
import os
import re
import secrets
from pathlib import Path
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from packages.core.db import database_url
from packages.core.enums import ApiTier
from packages.core.models import ApiKey
from services.api.auth.meter import key_hash
from services.api.auth.plans import PAID_PLANS


def prepare(plan: str, path: Path) -> None:
    raw = PAID_PLANS[plan].prefix + secrets.token_urlsafe(32)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
        handle.write(raw + "\n")


def grant(db: Session, grant_id: UUID, plan: str, raw: str, credits: int | None) -> None:
    terms = PAID_PLANS[plan]
    if not re.fullmatch(re.escape(terms.prefix) + r"[A-Za-z0-9_-]{43}", raw):
        raise ValueError("Key material does not match the selected plan")
    if credits is not None and (plan != "enterprise" or not terms.credits <= credits <= 2**31 - 1):
        raise ValueError("Only enterprise grants accept a custom allowance of at least 1,500,000")
    # The existing column is a monthly subscription allowance. A pack has none.
    quota = 0 if terms.prepaid else credits or terms.credits
    values = dict(
        key_hash=key_hash(raw),
        prefix=raw[:12],
        tier=ApiTier.ENTERPRISE,
        monthly_quota=quota,
        rate_limit_rpm=terms.rpm,
    )
    db.execute(insert(ApiKey).values(id=grant_id, **values).on_conflict_do_nothing())
    row = db.get(ApiKey, grant_id)
    if (
        row is None
        or row.status != "active"
        or any(getattr(row, name) != value for name, value in values.items())
    ):
        raise ValueError("Conflicting or inactive grant; no entitlement was changed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("prepare", "grant"):
        cmd = commands.add_parser(action)
        cmd.add_argument("--plan", choices=PAID_PLANS, required=True)
        cmd.add_argument("--key-file", type=Path, required=True)
        if action == "grant":
            cmd.add_argument("--grant-id", type=UUID, required=True)
            cmd.add_argument("--credits", type=int)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args.plan, args.key_file)
        else:
            # Hide SQL parameters (including key hashes) in command-line errors.
            engine = create_engine(database_url(), hide_parameters=True)
            with Session(engine) as db, db.begin():
                grant(db, args.grant_id, args.plan, args.key_file.read_text().strip(), args.credits)
            print(f"Active manual grant {args.grant_id} ({args.plan})")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
