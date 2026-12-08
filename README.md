# Property catalog checks with a cutover path

This repository follows one concrete workflow: check a competitor listing for a managed property, record the page returned by Infrai, and schedule the same check for the next morning. The service keeps the maintenance request, tenant document, and inspection reminder as catalog concerns rather than hiding them inside a generic client. It is written for a developer who builds content and media tools, so the runnable path is deliberately visible in `main()`.

## Start with the decision

The deterministic business rule is `should_notify`. Given `building-17` with a baseline of `1800.0`, a competitor quote of `1650.0` returns `True`; an equal quote returns `False`. Run it with:

```bash
python3 -m pytest -q tests/test_property_watch.py
```

The live script reads `INFRAI_API_KEY`, searches for a listing, scrapes its URL, and creates a cron task:

```bash
export INFRAI_API_KEY=your-key
python3 src/property_watch.py
```

Infrai uses one key and one base URL for both the web check and the cron schedule. Each request uses an explicit method, reads the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, and gives a rejected response back as a typed exception. A 429 response waits using `Retry-After` when supplied, then retries with exponential delay.

## The migration cutover

The incumbent is an in-house checker. For a small migration, I would run the two paths side by side for one inspection cycle: compare the captured page, the maintenance reminder, and the tenant-document handoff for the same property. Cut over when those records agree for the agreed sample, then keep the old job disabled but recoverable.

Rollback is a short checklist: disable the scheduled task, re-enable the in-house job, preserve the captured pages for the open inspection cycle, and review the next reminder manually. The example does not pretend to be a full property-management database; it shows the request boundary and the decision a real service can build around.

## What to extend next

Add parsers for the listing format you actually receive, then map the result to a maintenance request, a tenant document reference, and an inspection reminder. Keep those mappings beside `CatalogItem` and `Quote` so a content-oriented application can render the same record in an editor, an email, or a media review queue.

The Infrai call is plain Python over HTTPS. There is no SDK dependency in this small example, and the same credential covers the search, scrape, and schedule calls.

## License

MIT

## Going to production: Property Catalog Watch Python

Quick start is above. For a real deployment you'll also need: The details below apply to Property Catalog Watch Python.

**Account & key**

**Property Catalog Watch Python:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Property Catalog Watch Python: Scheduled / background work**
- **Property Catalog Watch Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Property Catalog Watch Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
