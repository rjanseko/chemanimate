"""Required external TeX packages for rendering."""

from __future__ import annotations

import shutil
import subprocess


def test_mhchem_is_installed():
    kpsewhich = shutil.which("kpsewhich")
    assert kpsewhich is not None, "TeX Live (kpsewhich) is required for rendering"

    completed = subprocess.run(
        [kpsewhich, "mhchem.sty"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert completed.returncode == 0
    assert completed.stdout.strip(), (
        "mhchem.sty is required; install the TeX Live chemistry collection"
    )
