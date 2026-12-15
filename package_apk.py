import argparse
import re
from pathlib import Path
from zipfile import ZipFile


SIGNATURE = re.compile(r"META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))", re.I)
PROFILES = {"assets/dexopt/baseline.prof", "assets/dexopt/baseline.profm"}


def payload(apk):
    names = apk.namelist()
    if len(set(names)) != len(names):
        raise ValueError(f"Duplicate entries in {apk.filename}")
    return {name for name in names if not SIGNATURE.fullmatch(name)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("dex", type=Path)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()

    dex = args.dex.read_bytes()
    with ZipFile(args.original) as original:
        names = payload(original) - PROFILES
        if {name for name in names if name.endswith(".dex")} != {"classes.dex"}:
            raise ValueError("Expected a single classes.dex")
        if not dex.startswith(b"dex\n") or dex == original.read("classes.dex"):
            raise ValueError("Expected a new DEX file")

        if not args.verify:
            with ZipFile(args.apk, "x") as output:
                for name in sorted(names):
                    data = dex if name == "classes.dex" else original.read(name)
                    output.writestr(name, data, original.getinfo(name).compress_type)
            return

        with ZipFile(args.apk) as candidate:
            difference = names ^ payload(candidate)
            if difference:
                raise ValueError(f"Unexpected or missing entries: {sorted(difference)[:5]}")
            for name in sorted(names):
                expected = dex if name == "classes.dex" else original.read(name)
                if candidate.read(name) != expected:
                    raise ValueError(f"Content mismatch: {name}")
                if candidate.getinfo(name).compress_type != original.getinfo(name).compress_type:
                    raise ValueError(f"Compression mismatch: {name}")
            print(f"Verified rebuilt DEX and {len(names) - 1} unchanged entries")


if __name__ == "__main__":
    main()
