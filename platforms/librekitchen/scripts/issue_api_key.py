import argparse
import asyncio
from pathlib import Path

from app.config import Settings
from app.db.session import make_session_factory
from app.middleware.metering import issue_api_key
from app.services.metering_tiers import ApiTier
from app.services.trust_service import normalize_pem


async def run(args: argparse.Namespace) -> None:
    settings = Settings()
    sessions = make_session_factory(settings)
    try:
        pem = normalize_pem(args.public_key.read_text()) if args.public_key else None
        async with sessions.begin() as session:
            entry, token = await issue_api_key(
                session,
                settings,
                args.owner_name,
                args.tier,
                args.monthly_quota,
                args.signer_role,
                pem,
                prepaid_credits=args.prepaid_credits,
                owner_email=args.owner_email,
            )
        print(f"Key ID: {entry.id}")
        print(f"X-API-Key: {token}")
    finally:
        await sessions.kw["bind"].dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision a LibreKitchen API key.")
    parser.add_argument("owner_name")
    parser.add_argument("--tier", type=ApiTier, choices=list(ApiTier), default=ApiTier.SANDBOX)
    parser.add_argument("--prepaid-credits", type=int, default=0)
    parser.add_argument("--owner-email")
    parser.add_argument("--monthly-quota", type=int)
    parser.add_argument("--signer-role")
    parser.add_argument("--public-key", type=Path)
    args = parser.parse_args()
    if not 1 <= len(args.owner_name) <= 200:
        parser.error("Owner name must be 1–200 characters.")
    if args.monthly_quota is not None and not 1 <= args.monthly_quota <= 2_147_483_647:
        parser.error("Quota must be a positive PostgreSQL integer.")
    if not 0 <= args.prepaid_credits <= 2_147_483_647:
        parser.error("Prepaid credits must be a nonnegative PostgreSQL integer.")
    if args.owner_email is not None and not 1 <= len(args.owner_email) <= 254:
        parser.error("Owner email must be 1–254 characters.")
    if (args.signer_role is None) != (args.public_key is None):
        parser.error("Provide --signer-role and --public-key together.")
    if args.signer_role is not None and not 1 <= len(args.signer_role) <= 80:
        parser.error("Signer role must be 1–80 characters.")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
