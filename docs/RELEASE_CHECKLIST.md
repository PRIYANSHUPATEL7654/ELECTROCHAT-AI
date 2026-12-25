# ElectroChat Release Checklist

## Verified locally

- [x] API smoke suite passes.
- [x] Authentication security suite passes.
- [x] Configuration fail-safe tests pass.
- [x] Automation retry tests pass.
- [x] Notification outbox and no-send preview tests pass.
- [x] Deterministic AI evaluation passes 100/100.
- [x] Frontend production build passes.
- [x] Python compilation and `git diff --check` pass.
- [x] Local performance and concurrent request smoke baselines recorded.
- [x] No real payment processing exists.
- [x] Demo-payment contract test passes and guards against accidental gateway/card-field introduction.
- [x] Accessibility contract test passes for skip navigation, live chat updates, labels, and semantic dialogs.
- [x] Secret-pattern scan completed without live credentials.

## Required before production deployment

- [ ] Obtain explicit deployment approval.
- [ ] Configure a managed PostgreSQL database.
- [ ] Set a private `ADMIN_API_KEY` and `AUTH_SECRET`.
- [ ] Set exact production `CORS_ALLOWED_ORIGINS`.
- [ ] Keep rate limiting enabled.
- [ ] Configure HTTPS and proxy HSTS policy.
- [ ] Decide whether to add a reviewed notification provider.
- [ ] Complete browser E2E and WCAG audit.
- [ ] Run deployment-specific concurrency/load tests.
- [ ] Verify backups and restoration on the managed database.
- [ ] Confirm the demo-only payment warning remains visible.

## Explicitly disabled

- Real payment collection.
- Card/UPI/CVV input.
- External notification delivery.
- Production deployment from this workspace.
