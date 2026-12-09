# Knowing.Food manual API grants

**Invoicing hold.** MagicMenu, Inc. can discuss terms through the five paid “Talk to us” links. Issue the first manual invoice only after the deployed food API passes the checks below for the contracted plan. The public site and the food API have independent releases.

## Credit terms

| Offer | Price | Credit limit | Requests/minute | Items/batch |
| --- | --- | ---: | ---: | ---: |
| Developer Sandbox | Free evaluation | 500 per UTC calendar month, 50 per UTC day | 10 | 5 |
| Prepaid 10K / 50K | $49 / $199, one time | 10,000 / 50,000 total for 12 calendar months | 60 | 50 |
| Starter | $49/month | 10,000 per UTC calendar month | 60 | 50 |
| Growth | $199/month | 75,000 per UTC calendar month | 300 | 100 |
| Scale | $499/month | 350,000 per UTC calendar month | 600 | 100 |
| Enterprise API | By agreement | 1,500,000 per UTC calendar month or a larger agreed allowance | 600 | 100 |

The paid request and batch limits follow the earlier commercial tier definition. Each admitted product, GS1 or recall lookup uses one credit. Search, ingredient graph and version history use two. Batch resolution costs one per input line with a minimum of two, including repeated and unresolved lines. The monthly period starts on the first of the month at 00:00 UTC. A rolling 60-second request limit counts requests regardless of their weight. Admission reserves credits before route execution, including for an admitted lookup with no match. Authentication, quota and batch-limit rejections take no credits. Reading usage is free even when the key has spent its allowance.

The food service does not currently mount the paid specification lookup, recipe analysis or label-photo routes. Their proposed rates are 1, 5 and 10 respectively, with a proposed zero-credit photo waiver for missing or over-180-day-stale records. Keep these operations outside invoice coverage until deployed and metered, including the waiver. RD actions require affirmative reviewer authorization independent of purchase. Review delivery terms, SLAs, priority refresh and bulk snapshots separately for customers buying those services.

## Provision a grant

Use the reviewed food API revision and an authorized database operator. The customer's key is a bearer secret. Work in a private directory outside the repository. Record the grant UUID once with the signed contract or prepaid order line. Reuse it for retries. A recurring subscription uses one grant across its active months. One prepaid purchase receives its own dedicated key and lifetime balance.

1. Prepare the key in a new, owner-only file. Select `starter`, `growth`, `scale`, `enterprise`, `pack-10k` or `pack-50k`.
2. Set the approved environment's database connection through the existing service configuration. Run the grant command against the intended database, using the same key file and grant UUID for recovery or replay.
3. Read `GET /v1/keys/usage` with the key via the deployed food API. Confirm plan, credit period, allowance, remaining balance, expiry or monthly reset, RPM and batch maximum. Deliver the key through the customer's approved secret-sharing channel.

```sh
python -m services.api.provision prepare --plan growth --key-file "$PRIVATE_KEY_PATH"
python -m services.api.provision grant --plan growth --key-file "$PRIVATE_KEY_PATH" --grant-id "$GRANT_UUID"
```

For a larger Enterprise agreement, add `--credits` with the exact contracted integer to the grant command. Preparing a key uses exclusive file creation. Replaying a grant with the same terms preserves its original start date and usage. A conflicting replay fails. The existing `api_keys` row stores a hash and public prefix. The paid prefix identifies the offer, and a prepaid row has zero monthly quota. Usage events supply the debits. A pack expires 12 months after grant creation, with February 29 clamped to February 28. Suspending or revoking the key through its existing status immediately blocks authentication. The operator must suspend a recurring subscription when its contracted service ends. Manual invoicing has no automated overage or payment collection.

## Release verification

Use synthetic contracts and keys in a disposable PostgreSQL 16 database first. Run `pytest tests/integration/test_manual_plans.py tests/integration/test_api.py`. Boundary fixtures place accounts just below their real limits and exercise the final requests through HTTP.

Before invoicing, repeat against the deployed release with approved test grants. Check issuance and free usage reporting, per-route debit deltas, both batch request formats, monthly and daily caps, RPM, prepaid carryover, exhaustion and expiry, replay safety and simultaneous requests for the last credit. Use controlled fixtures for time and near-limit tests in an isolated deployment of the exact image. Do not age or fill a customer's production ledger. Record the deployed digest and compare the effective production entitlement response to the signed plan. Public website deployment alone does not close this gate.

If the backend must roll back to the request-counting image, suspend active manual grants before switching images. Preserve the grant UUIDs and ledger. Reconcile usage and contract terms before resuming service or invoicing.
