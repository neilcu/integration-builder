# Build: hybrid event publisher

## Option A (planning JSON)

No build step. Edit and deploy JSON under `control-m/examples/` and `jobtype/publish-global-event/`.

## Option B (Application Integrator)

Same pattern as [microfocus](https://github.com/neil-cullum/microfocus): **`reference/IFAHD.1.0.00.base.json`** + **`patch_ctmevent.py`** → **`CTMEVENT.plugin.json`** → **`CTMEVENT.ctmai`** (IFAHD-shaped document that imports in AI).

### Build

```bash
cd integrations/hybrid-event/application-integrator
python3 build_ctmevent.py          # patch IFAHD baseline + encode (no PEM newlines in .ctmai)
python3 build_ctmevent.py --encode-only   # re-encode after hand-edits to plugin JSON only
```

Change REST steps or params in **`patch_ctmevent.py`**, not IFA zips at build time.

Or full dist:

```bash
python3 regenerate-template-from-ifa.py   # runs build_ctmevent.py + build-dist.sh
```

Outputs:

- `CTMEVENT.ctmai` (~4 KB)
- `CTMEVENT.ctmai.template.json` (pretty copy of plugin JSON)
- `dist/IFCTMEVENT.0.1.00.zip`

### Layout (4 ops)

| Op | Step |
|----|------|
| pre-execute | Session login (`auth_mode=session`) |
| execute | Add global event |
| execute | Delete global event |
| post-execute | Session logout |

**Connection profile** fields use IFA `con` group (`ctm_em_api_base`, `api_token`, …). **Job** fields use `form` (`CON_PRO`, `global_prefix`, …). Matches shipped plugins under `~/Software/ctm/Int` (IFAHD-style).

### Sanity check

```bash
python3 build_ctmevent.py   # fails fast if plugin JSON is invalid
```

### Postman smoke test

[`postman/README.md`](postman/README.md)

## Placeholders (Option A JSON)

| Token | Set to |
|-------|--------|
| `@@SAAS_CTM_SERVER@@` | Publisher Control-M/Server |
| `@@ONPREM_CTM_SERVER@@` | Waiter Control-M/Server |
| `HYBRID` | EM global event prefix |

## Validate

1. Prefix checklist (`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`).
2. Option A: `hybrid-wave1-chain.json`.
3. Option B: Import dist zip, connection profile, example `application-integrator-publish-global-event.json`.