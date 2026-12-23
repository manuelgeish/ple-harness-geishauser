"""Smoke-test only an explicitly declared generated Python deliverable."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def check(contract, budget):
    end = time.monotonic() + budget
    for name, spec in contract["files"].items():
        if not name.endswith(".py") or not Path(name).is_file() or "argv" not in spec:
            continue
        receipt = None
        if "{ifc}" in spec["argv"]:
            from engineering import script_digest

            digest = script_digest(Path(name).read_bytes(), spec)
            receipt = Path(__file__).with_name("ifc-" + digest + ".json")
        timeout = min(300, max(1, int(spec.get("seconds", 120))))
        if end - time.monotonic() < timeout:
            print("SKIP insufficient time", name)
            continue
        if receipt is not None:
            receipt.unlink(missing_ok=True)
        # An empty argument list is explicit. Never discover/execute other scripts.
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryFile() as err:
            output = Path(d) / "result.ifc"
            args = [s.replace("{ifc}", str(output)) for s in spec["argv"]]
            try:
                result = subprocess.run(
                    [sys.executable, name, *args],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=err,
                    timeout=timeout,
                )
                err.seek(max(0, err.tell() - 400))
                print(
                    name, "rc", result.returncode, err.read().decode(errors="replace")
                )
                if result.returncode == 0 and "{ifc}" in spec["argv"]:
                    from engineering import inspect_file, LIMIT

                    if output.stat().st_size > LIMIT:
                        raise ValueError("IFC exceeds audit limit")

                    errors, warnings = [], []
                    inspect_file(
                        output.name,
                        output.read_bytes(),
                        spec.get("ifc", {}),
                        errors,
                        warnings,
                    )
                    receipt.write_text(
                        json.dumps({"errors": errors, "warnings": warnings})
                    )
                    print("IFC", errors[:5], warnings[:5])
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                print("FAILED", name, str(exc)[:300])


if __name__ == "__main__":
    check(
        json.loads(Path(__file__).with_name("contract.json").read_text()),
        int(sys.argv[1]),
    )
