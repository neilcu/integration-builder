# Build: hybrid event publisher

## Option A (planning JSON)

No build step. Edit and deploy JSON under `control-m/examples/` and `jobtype/publish-global-event/`.

## Option B (Application Integrator)

Plugin under `application-integrator/` — **IFA factory layout (24 ops)** so Application Integrator import succeeds, with **only** Automation API login / `run/event` add / `run/event` delete / logout executed. Factory placeholder ops and form fields are neutralized (no Airflow DAG steps or parameters). Same REST contract as [`postman/`](postman/README.md).

### Prerequisites

- Python 3.9+
- IFAAF reference zip for REST cmd shell fields (default: agent store `media/IFAAF.1.0.06_c196.zip`, or pass `--media`)

### Regenerate `.ctmai`

```bash
cd integrations/hybrid-event/application-integrator
python3 regenerate-template-from-ifa.py
# or
python3 build_ctmevent_template_from_ifa.py && ./build-ctmai.sh
```

The builder **refuses** to emit templates that still contain Airflow API paths or DAG step names.

### Distribution zip

```bash
cd integrations/hybrid-event
./scripts/build-dist.sh
```

Outputs:

- `application-integrator/CTMEVENT.ctmai` (base64+gzip JSON, typically a few KB)
- `dist/IFCTMEVENT.0.1.00/` and `dist/IFCTMEVENT.0.1.00.zip`

### Sanity check (decode once)

```bash
python3 - <<'PY'
import base64, gzip, json, pathlib
p = pathlib.Path("application-integrator/CTMEVENT.ctmai")
d = json.loads(gzip.decompress(base64.b64decode(p.read_bytes())))
ops = d["app"]["executionTypes"][0]["ops"]
print("ops:", [(o["type"], len(o["cmds"])) for o in ops])
for op in ops:
    for c in op.get("cmds", []):
        print(" ", c.get("httpMethod"), c.get("restURLPath"))
blob = json.dumps(d)
assert "AirFlow" not in blob and "DAG_ID" not in blob
PY
```

Expected: **24** ops (IFA factory import layout); only op **0**, **1** (add + delete + unused poll slot), and **23** run CTMEVENT logic. Designer form fields under `executionTypes[0].params` list EM API / event fields only.

### API smoke test (Postman)

[`postman/README.md`](postman/README.md) — environment `automation_api_base` defaults to lab `https://134.119.182.134:8446/automation-api`.

## Placeholders (both options)

| Token | Set to |
|-------|--------|
| `@@SAAS_CTM_SERVER@@` | Publisher Control-M/Server |
| `@@ONPREM_CTM_SERVER@@` | Waiter Control-M/Server |
| `@@EM_API_HOST@@` | EM hostname for Automation API (Option B) |
| `HYBRID` | EM global event prefix |
| `SaaS_Wave1_Complete` | Example event suffix |

## Validate

1. Prefix checklist (`docs/GLOBAL-EVENT-PREFIX-CHECKLIST.md`).
2. **Option A:** Run Dummy publisher → waiter chain (`hybrid-wave1-chain.json`).
3. **Option B:** Import `dist/IFCTMEVENT.0.1.00.zip`, create connection profile, run `application-integrator-publish-global-event.json`.

## Archived stub

`optional/option-b-application-integrator/` — early stub; superseded by `application-integrator/`.