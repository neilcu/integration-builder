# Build: hybrid event publisher

## Option A (planning JSON)

No build step. Edit and deploy JSON under `control-m/examples/` and `jobtype/publish-global-event/`.

## Option B (Application Integrator)

Production package under `application-integrator/` (IFAAF REST shell + EM Automation API `run/event`).

### Prerequisites

- Python 3.9+
- IFAAF reference zip for regeneration (default: Project store `media/IFAAF.1.0.06_c196.zip`, or pass `--media`)

### Regenerate `.ctmai`

```bash
cd integrations/hybrid-event/application-integrator
python3 build_ctmevent_template_from_ifa.py    # optional: --media /path/to/media
./build-ctmai.sh
# or
python3 regenerate-template-from-ifa.py
```

### Distribution zip

```bash
cd integrations/hybrid-event
./scripts/build-dist.sh
```

Outputs:

- `application-integrator/CTMEVENT.ctmai` (base64+gzip JSON, ~3 KB encoded)
- `dist/IFCTMEVENT.0.1.00/` and `dist/IFCTMEVENT.0.1.00.zip`

### Sanity check (decode once)

```bash
python3 - <<'PY'
import base64, gzip, json, pathlib
p = pathlib.Path("application-integrator/CTMEVENT.ctmai")
d = json.loads(gzip.decompress(base64.b64decode(p.read_bytes())))
ops = d["app"]["executionTypes"][0]["ops"]
print([(o["type"], len(o["cmds"])) for o in ops])
PY
```

Expected: `pre-execute` (1 cmd), `execute` (2 cmds: add + delete), `post-execute` (1 cmd).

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

`optional/option-b-application-integrator/` — superseded by `application-integrator/`; kept for history only.