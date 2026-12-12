# CTMEVENT Application Integrator

| File | Role |
|------|------|
| **`CTMEVENT.plugin.json`** | Source of truth — edit like microfocus `MFLcurs.smart.json` |
| `build_ctmevent.py` | Validate + encode → `CTMEVENT.ctmai` |
| `build-ctmai.sh` | Wrapper for `build_ctmevent.py` |
| `regenerate-template-from-ifa.py` | Build `.ctmai` + `dist/IFCTMEVENT.0.1.00.zip` |

Do **not** hand-edit `CTMEVENT.ctmai`. Regenerate after JSON changes:

```bash
python3 build_ctmevent.py
```