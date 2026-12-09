# verify_errors.py
from pathlib import Path
import re
import subprocess
import sys

ERROR_DIR = Path("examples/errors")
RUN_CMD = [sys.executable, "main.py"]


def main() -> int:
    files = sorted(ERROR_DIR.glob("*.dsl"))
    if not files:
        print(f"No .dsl files found in {ERROR_DIR}")
        return 1

    passed = 0
    failed = 0

    for dsl_path in files:
        # Extract the error code prefix from the filename (e.g., PAR006_nested_repeat.dsl -> PAR006)
        match = re.match(r"^([A-Z]{3}\d{3})_", dsl_path.name)
        if not match:
            print(f"[SKIP] {dsl_path.name}: filename does not match <CODE>_<name>.dsl format.")
            failed += 1
            continue

        expected_code = match.group(1)
        proc = subprocess.run(
            [*RUN_CMD, str(dsl_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        combined_output = f"{proc.stdout}\n{proc.stderr}".strip()
        expected_tag = f"error [{expected_code}]:"

        if proc.returncode == 2 and expected_tag in combined_output:
            print(f"[PASS] {dsl_path.name}")
            passed += 1
        else:
            print(f"[FAIL] {dsl_path.name}")
            print(f"       Expected: exit=2, contains {expected_tag!r}")
            print(f"       Actual  : exit={proc.returncode}, output={combined_output!r}")
            failed += 1

    print(f"\nSummary: {passed} passed, {failed} failed (total {passed + failed})")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())