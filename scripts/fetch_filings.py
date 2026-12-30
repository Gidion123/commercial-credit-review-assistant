"""Restore reviewed public filings locally. Never replace a different revision."""

import argparse
import subprocess
import shutil
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "data/filings/manifest.json").read_text())
HYBRID = json.loads((ROOT / "data/hybrid/sources.json").read_text())
SCOPE = json.loads((ROOT / "data/scope/sources.json").read_text())
SCOPE.update(json.loads((ROOT / "data/scope/fresh_sources.json").read_text()))
LAYOUT = {
    **json.loads((ROOT / "data/layout/sources.json").read_text()),
    **json.loads((ROOT / "data/layout/extra.json").read_text()),
}
ADVANCED = {
    **json.loads((ROOT / "data/advanced/sources.json").read_text()),
    **json.loads((ROOT / "data/advanced/extra.json").read_text()),
}
RELIABILITY = json.loads((ROOT / "data/reliability/sources.json").read_text())
FINANCE = json.loads((ROOT / "data/finance/sources.json").read_text())
DEBT = {
    k: v
    for f in ("sources", "extra")
    for k, v in json.loads((ROOT / "data/debt" / (f + ".json")).read_text()).items()
}
AUTO = {
    k: v
    for name in ("sources", "extra")
    for k, v in json.loads((ROOT / f"data/auto/{name}.json").read_text()).items()
}
SCAN = json.loads((ROOT / "data/scan/sources.json").read_text())
HOSTS = {
    "bapperida.kotabogor.go.id",
    "tubankab.go.id",
    "purwakartakab.go.id",
    "lamongankab.go.id",
    "bombanakab.go.id",
    "www.indopremier.com",
    "indopremier.com",
    "www.tebokab.go.id",
    "sungaipenuhkota.go.id",
    "www.indopora.com",
    "www.chitose-indonesia.com",
    "idx.id",
    "iris.co.id",
}


def verify(data, meta):
    """Check the downloaded document against its registered revision."""
    if not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != meta["sha256"]:
        raise ValueError("Unexpected content or revision. Check the issuer link and manifest.")


def restore(key, folder, sources=SOURCES):
    """Reuse a matching PDF or write a new file without replacing an existing one."""
    meta = sources[key]
    path = folder / (key + ".pdf")
    if path.exists():
        verify(path.read_bytes(), meta)
        return "verified existing PDF"
    url = urlsplit(meta["url"])
    if url.scheme != "https" or url.hostname not in HOSTS:
        raise ValueError("Source outside the reviewed domains")
    request = Request(
        meta["url"], headers={"User-Agent": "Mozilla/5.0 (compatible; public filing research)"}
    )
    # Some macOS Python installations lack the system CA chain.
    if (sources is DEBT or sources is RELIABILITY) and shutil.which("curl"):
        response = subprocess.run(
            [
                "curl",
                "--disable",
                "--proto",
                "=https",
                "--proto-redir",
                "=https",
                "--max-time",
                "240",
                "--max-filesize",
                "60000000",
                "-fsSL",
                meta["url"],
            ],
            capture_output=True,
        )
        if response.returncode:
            raise OSError("HTTPS download failed. Check connectivity and the source URL.")
        content = response.stdout
    else:
        with urlopen(
            request,
            timeout=240
            if sources is RELIABILITY or sources is AUTO or sources is FINANCE or sources is DEBT
            else 45,
        ) as response:
            if urlsplit(response.url).scheme != "https":
                raise ValueError("Insecure redirect")
            content = response.read(
                60_000_001
                if sources is RELIABILITY
                or sources is SCAN
                or sources is AUTO
                or sources is FINANCE
                or sources is DEBT
                else 20_000_001
            )
    verify(content, meta)
    with path.open("xb") as output:
        output.write(content)
    return "verified download"


def main():
    """Resolve the requested collection and report any failed downloads."""
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--hybrid", action="store_true")
    group.add_argument("--scope", action="store_true")
    group.add_argument("--layout", action="store_true")
    group.add_argument("--advanced", action="store_true")
    group.add_argument("--finance", action="store_true")
    group.add_argument("--reliability", action="store_true")
    group.add_argument("--debt", action="store_true")
    group.add_argument("--auto", action="store_true")
    group.add_argument("--scan", action="store_true")
    parser.add_argument("doc", nargs="?")
    args = parser.parse_args()
    directory = ROOT / ".local-pdfs"
    sources = (
        RELIABILITY
        if args.reliability
        else DEBT
        if args.debt
        else FINANCE
        if args.finance
        else AUTO
        if args.auto
        else SCAN
        if args.scan
        else ADVANCED
        if args.advanced
        else LAYOUT
        if args.layout
        else SCOPE
        if args.scope
        else HYBRID
        if args.hybrid
        else SOURCES
    )
    if args.doc and args.doc not in sources:
        parser.error("Unknown filing for this collection")
    if args.hybrid:
        directory = directory / "hybrid"
    directory.mkdir(exist_ok=True, parents=True)
    failures = []
    for key in [args.doc] if args.doc else sources:
        try:
            folder = (
                directory / sources[key]["folder"]
                if args.scope
                or args.layout
                or args.advanced
                or args.scan
                or args.auto
                or args.finance
                or args.reliability
                or args.debt
                else directory
            )
            folder.mkdir(exist_ok=True)
            print(key, restore(key, folder, sources))
        except (OSError, ValueError) as err:
            failures.append(key)
            print(key, err, sources[key]["url"])
    if failures:
        raise SystemExit("Check source availability for " + ", ".join(failures))


if __name__ == "__main__":
    main()
