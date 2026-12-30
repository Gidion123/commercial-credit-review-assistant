"""Call the original E5 runner with only the new packets, outside the app tree."""

import os
import tempfile
import shutil
from pathlib import Path
from lab.compact import trial

if __name__ == "__main__":
    v = Path("../Private evaluation - Commercial Credit Review/live12").resolve()
    here = Path.cwd()
    with tempfile.TemporaryDirectory() as t:
        data = Path(t) / "data/development"
        data.mkdir(parents=True)
        shutil.copyfile(v / "packets.json", data / "packets.json")
        try:
            os.chdir(t)
            trial(v / "first.jsonl", "E5")
        finally:
            os.chdir(here)
