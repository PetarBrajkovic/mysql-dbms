#!/usr/bin/env python3
"""
Adds the IEEE first-line paragraph indent to an EXISTING rad.docx without
re-exporting it, so anything finished by hand in Word (title page, logos,
table of contents, page numbers) survives.

    python ../tools/patch-docx-indent.py rad.docx

Only word/styles.xml is rewritten (same rule as build-reference-doc.py:
BodyText gets firstLine=720, Compact/BlockText get firstLine=0). Every other
part of the .docx is copied byte for byte. A backup rad.backup-<time>.docx is
written next to the file first. Close the document in Word before running.
"""
import importlib.util
import pathlib
import shutil
import sys
import time
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("refdoc", HERE / "build-reference-doc.py")
refdoc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(refdoc)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: patch-docx-indent.py <file.docx>")
    path = pathlib.Path(sys.argv[1]).resolve()
    # Word names its lock ~$<name> for short names, ~$<name minus 2 chars> for long ones
    locks = [path.with_name("~$" + path.name), path.with_name("~$" + path.name[2:])]
    lock = next((p for p in locks if p.exists()), None)
    if lock:
        sys.exit(f"{lock.name} exists - close {path.name} in Word first "
                 "(or delete the lock file if Word is already closed).")
    backup = path.with_name(f"{path.stem}.backup-{time.strftime('%Y%m%d-%H%M%S')}{path.suffix}")
    shutil.copy2(path, backup)
    print(f"Backup: {backup.name}")

    with zipfile.ZipFile(backup) as zin:
        styles = refdoc.set_body_indent(zin.read(refdoc.STYLES_PATH).decode("utf-8"))
        tmp = path.with_suffix(".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = styles.encode("utf-8") if item.filename == refdoc.STYLES_PATH \
                    else zin.read(item.filename)
                zout.writestr(item, data)
    tmp.replace(path)
    print(f"Patched {path.name}")


if __name__ == "__main__":
    main()
