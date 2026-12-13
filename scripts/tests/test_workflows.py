"""Pruebas de los workflows reutilizables: el código de kaicorplabs-ci que corre es el
del commit con el que se les llama, nunca `main`."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))
CHECKOUT_DIR = ".kaicorplabs-ci"


def jobs(text):
    """{job: [texto de cada paso]}, leyendo el YAML por su sangría (2 para jobs, 6 para pasos)."""
    found, job, step = {}, None, None
    in_jobs = False
    for line in text.splitlines():
        if re.match(r"^jobs:\s*$", line):
            in_jobs = True
            continue
        if in_jobs and re.match(r"^\S", line):
            in_jobs = False
        if not in_jobs:
            continue
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            job, step = m.group(1), None
            found[job] = []
        elif job and re.match(r"^      - ", line):
            step = [line]
            found[job].append(step)
        elif step is not None and (line.startswith("        ") or not line.strip()):
            step.append(line)
        else:
            step = None
    return {name: ["\n".join(s) for s in steps] for name, steps in found.items()}


def problems(text):
    """Lista de fallos: un job que usa los scripts sin bajarlos fijados y comprobados."""
    out = []
    for name, steps in jobs(text).items():
        for i, step in enumerate(steps):
            if "Ulzuhan/kaicorplabs-ci" in step and "uses: actions/checkout" in step:
                out.append(f"{name}: checkout de kaicorplabs-ci por nombre (baja su rama por defecto)")
        uses = [i for i, s in enumerate(steps) if f"{CHECKOUT_DIR}/" in s and "run:" in s]
        if not uses:
            continue
        pinned = [i for i, s in enumerate(steps)
                  if "uses: actions/checkout" in s and f"path: {CHECKOUT_DIR}" in s]
        if len(pinned) != 1:
            out.append(f"{name}: {len(pinned)} checkouts de {CHECKOUT_DIR}, y debe haber uno")
            continue
        c = pinned[0]
        step = steps[c]
        if "repository: ${{ job.workflow_repository }}" not in step:
            out.append(f"{name}: el checkout no usa job.workflow_repository")
        if "ref: ${{ job.workflow_sha }}" not in step:
            out.append(f"{name}: el checkout no fija ref a job.workflow_sha")
        check = steps[c + 1] if c + 1 < len(steps) else ""
        if not ("rev-parse HEAD" in check and "${{ job.workflow_sha }}" in check and "exit 1" in check):
            out.append(f"{name}: tras el checkout no se comprueba que HEAD sea job.workflow_sha")
        if min(uses) < c:
            out.append(f"{name}: usa {CHECKOUT_DIR} antes de bajarlo")
    return out


class PinnedCheckoutTests(unittest.TestCase):
    def test_workflows_run_scripts_from_their_own_commit(self):
        for wf in WORKFLOWS:
            with self.subTest(workflow=wf.name):
                self.assertEqual(problems(wf.read_text(encoding="utf-8")), [])

    def test_release_auto_has_pinned_checkout_in_both_jobs(self):
        text = (ROOT / ".github/workflows/release-auto.yml").read_text(encoding="utf-8")
        users = [n for n, steps in jobs(text).items() if any(f"{CHECKOUT_DIR}/" in s for s in steps)]
        self.assertEqual(sorted(users), ["prepare-or-rebuild", "tag-release"])

    def test_unpinned_checkout_is_caught(self):
        bad = """jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@0000000000000000000000000000000000000000 # v0
        with:
          repository: Ulzuhan/kaicorplabs-ci
          path: .kaicorplabs-ci
          persist-credentials: false

      - run: python3 .kaicorplabs-ci/scripts/release-auto.py decide --root .
"""
        found = problems(bad)
        self.assertTrue(any("por nombre" in p for p in found), found)
        self.assertTrue(any("job.workflow_sha" in p for p in found), found)

    def test_checkout_without_verification_is_caught(self):
        bad = """jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@0000000000000000000000000000000000000000 # v0
        with:
          repository: ${{ job.workflow_repository }}
          ref: ${{ job.workflow_sha }}
          path: .kaicorplabs-ci

      - run: python3 .kaicorplabs-ci/scripts/release-auto.py decide --root .
"""
        self.assertEqual(problems(bad), ["build: tras el checkout no se comprueba que HEAD sea job.workflow_sha"])


if __name__ == "__main__":
    unittest.main()
