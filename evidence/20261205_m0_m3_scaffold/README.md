# Evidence: M0–M3 offline scaffold — 2026-12-05

> Scope: the v0.1.0 candidate at L0/L1 only. No device, DDS graph, gateway or
> robot was used. Every mock result is simulated.

## Commands

```bash
bash scripts/check_repo_gate.sh
PYTHONPATH=src python3 -m jcheng_skills validate --root .
PYTHONPATH=src python3 -m jcheng_skills compatibility --root .
PYTHONPATH=src python3 -m jcheng_skills test-mock ...
python3 -m pytest -q
```

## Files

| File | Contents |
|---|---|
| `gate.txt` | Full repository gate output |
| `validate.txt` | Catalog validation summary |
| `compatibility.txt` | All declared skill/binding pairs and their findings |
| `test-mock.txt` | One simulated run for each reference skill |
| `pytest.txt` | Full offline test suite |

## Limitations

- A pass is a structural and mock check, not a safety or hardware result.
- The mock provider does not model dynamics, contact, slip, latency or a stop.
- The mock embodiment values are fixtures, not device facts or measurements.
- The six skills are `Experimental` and `Unverified`.

## Related

- [Acceptance](../../ACCEPTANCE.md)
- [Laboratory reference](../../docs/LAB_REFERENCE.md)
- [Safety boundaries](../../docs/SAFETY_BOUNDARIES.md)
