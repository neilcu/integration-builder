# CTMEVENT Application Integrator

| File | Role |
|------|------|
| `reference/IFAHD.1.0.00.base.json` | Importable baseline export (from `~/Software/ctm/Int`) |
| `patch_ctmevent.py` | Patch baseline → `CTMEVENT.plugin.json` (like `patch_mfl_*.py`) |
| **`CTMEVENT.plugin.json`** | Generated plugin JSON (commit after patch; edit rarely) |
| `build_ctmevent.py` | Patch + validate + encode → `CTMEVENT.ctmai` |
| `build-ctmai.sh` | Wrapper for `build_ctmevent.py` |
| `regenerate-template-from-ifa.py` | Build `.ctmai` + `dist/IFCTMEVENT.0.1.00.zip` |

Do **not** hand-edit `CTMEVENT.ctmai`. Regenerate after JSON changes:

```bash
python3 build_ctmevent.py
```