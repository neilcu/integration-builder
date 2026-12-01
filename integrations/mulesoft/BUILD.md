# Build MuleSoft Application Integrator package

Single **REST** job type: POST + poll in one `MULE.ctmai`.

```bash
cd integrations/mulesoft/application-integrator
python3 regenerate-template-from-ifa.py
cd .. && ./scripts/build-dist.sh
```

Requires IFA zips in `/cursor/stores/self/media/`.

| Job parameter | Placeholder |
|---------------|-------------|
| mule_base_url | Customer host |
| mule_trigger_path | POST path |
| mule_status_path | GET status prefix |
| idempotency_token | Control-M-Idem_%%ORDERID |
| poll_attempts / poll_interval_sec | Poll loop |
