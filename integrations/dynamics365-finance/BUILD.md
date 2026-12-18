# Build: D365 Finance Control-M integrations

Two Application Integrator plugins: **D365BATCH** (F&O batch jobs) and **D365DMF** (DMF packages).

Prerequisites: Python 3.9+; optional IFA zips under `/cursor/stores/self/media/` (builders fall back to SAPIENS template baseline).

## 1. Regenerate D365DMF

```bash
cd integrations/dynamics365-finance
python3 application-integrator/build_d365dmf_template_from_ifa.py
bash application-integrator/build-ctmai.sh
```

## 2. Regenerate D365BATCH

```bash
python3 application-integrator/build_d365batch_template_from_ifa.py
bash application-integrator/build-ctmai-batch.sh
```

One-shot:

```bash
python3 application-integrator/regenerate-template-from-ifa.py
python3 application-integrator/regenerate-batch-template-from-ifa.py
```

## 3. Mock client

```bash
pip install -e .
./scripts/ctm-d365batch-run-scenario.sh batch-ok
./scripts/ctm-d365dmf-run-scenario.sh import-ok
```

## 4. Plugin bundles

```bash
./scripts/build-dist.sh        # IFD365DMF.0.1.00.zip
./scripts/build-dist-batch.sh  # IFD365BATCH.0.1.00.zip
```

## 5. Live F&O validation

```bash
export TENANT_ID=... CLIENT_ID=... CLIENT_SECRET=...
export D365_ENVIRONMENT_URL=https://<env>.operations.dynamics.com
./scripts/validate-service-principal.sh
export D365_BATCH_JOB_ID=<id>   # optional batch smoke
```

## Related

- [README.md](README.md)
- [Batch runbook](../../docs/control-m-d365-finance-batch-odata.md)
- [DMF runbook](../../docs/control-m-d365-finance-dmf-entra-service-principal.md)