"""mizup: zip64 report.

Reads a ZIP archive with the standard library and reports zip64 use, zip slip
names, name encodings, timestamps, compression ratios and index mismatches.

>>> import io, zipfile
>>> buf = io.BytesIO()
>>> with zipfile.ZipFile(buf, "w") as z:
...     z.writestr("a.txt", "hello")
...     z.writestr("../evil.txt", "x")
>>> [(f[1], f[2]) for f in inspect(buf)][:3]
[(1, 'OK'), (2, 'FIXABLE'), ('all', 'OK')]
>>> sanitize("../../etc/passwd"), sanitize("/abs/x"), sanitize("ok/y.txt")
('etc/passwd', 'abs/x', 'ok/y.txt')
>>> inspect(io.BytesIO(b"not a zip"))
Traceback (most recent call last):
zipfile.BadZipFile: File is not a zip file
>>> run([])
2
"""
import json
import struct
import sys
import zipfile

VERSION = "0.3.6"

RATIO = 100


def sanitize(name):
    """Drop leading slashes and '..' segments from an entry name."""
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    return "/".join(parts)


def inspect(fh):
    """Return [(label, entry_number_or_'all', level, message)] for an open zip file object."""
    out = []
    data_pos = fh.tell()
    with zipfile.ZipFile(fh) as z:
        infos = z.infolist()
        for n, i in enumerate(infos, 1):
            msgs = []
            if i.filename.startswith("/") or ".." in i.filename.replace("\\", "/").split("/"):
                msgs.append(("FIXABLE", "entries with ../ in the name can write outside the target directory (zip slip): %s" % i.filename))
            if not i.flag_bits & 0x800 and any(ord(c) > 127 for c in i.filename):
                msgs.append(("WARN", "ZIP file names have no fixed encoding unless the UTF-8 flag is set: %r" % i.filename))
            if i.compress_size and i.file_size / i.compress_size > RATIO:
                msgs.append(("WARN", "a small archive can expand to a huge size: %s inflates %dx" % (i.filename, i.file_size // i.compress_size)))
            big = i.file_size > 0xFFFFFFFF or i.header_offset > 0xFFFFFFFF
            if big or i.extra[:2] == b"\x01\x00":
                msgs.append(("OK", "%s needs zip64: size %d, offset %d" % (i.filename, i.file_size, i.header_offset)))
            if i.create_system == 3 and (i.external_attr >> 28) == 0xA:
                msgs.append(("WARN", "%s is a symbolic link; extractors may follow it outside the target" % i.filename))
            fh.seek(i.header_offset)
            head = fh.read(30)
            if len(head) == 30 and head[:4] == b"PK\x03\x04":
                nlen = struct.unpack("<H", head[26:28])[0]
                local = fh.read(nlen)
                if local != i.orig_filename.encode("utf-8" if i.flag_bits & 0x800 else "cp437", "replace"):
                    msgs.append(("WARN", "the central directory at the end of a zip is the authoritative index; local header says %r" % local.decode("cp437")))
            if not msgs:
                y, mo, d, h, mi, s = i.date_time
                msgs.append(("OK", "%s, modified %04d-%02d-%02d %02d:%02d:%02d (two-second resolution, no time zone)" % (i.filename, y, mo, d, h, mi, s)))
            out += [("entry", n, lv, m) for lv, m in msgs]
        fh.seek(data_pos)
        raw = fh.read()
        z64 = b"PK\x06\x06" in raw
        total, comp = sum(i.file_size for i in infos), sum(i.compress_size for i in infos)
        out.append(("all", "all", "OK", "%d entries, %d bytes stored as %d; zip64 end-of-central-directory record %s"
                    % (len(infos), total, comp, "present" if z64 else "absent")))
    return out


def run(argv):
    """Check the inputs named in argv and return an exit code."""
    first, stop, as_json, apply = None, False, False, False
    files, i = [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--first":
            i += 1
            if i >= len(argv) or not argv[i].isdigit() or int(argv[i]) < 1:
                print("mizup: --first needs a positive integer", file=sys.stderr)
                return 2
            first = int(argv[i])
        elif a == "--stop":
            stop = True
        elif a == "--json":
            as_json = True
        elif a == "--apply":
            apply = True
        elif a.startswith("--"):
            print("mizup: unknown option " + a, file=sys.stderr)
            return 2
        else:
            files.append(a)
        i += 1
    if not files:
        print("usage: mizup FILE", file=sys.stderr)
        return 2
    try:
        with open(files[0], "rb") as fh:
            found = inspect(fh)
    except (OSError, zipfile.BadZipFile):
        print("mizup: cannot read " + files[0], file=sys.stderr)
        return 2
    if first:
        found = [f for f in found if f[1] == "all" or f[1] <= first]
    if stop:
        k = next((j for j, f in enumerate(found) if f[2] != "OK"), None)
        if k is not None:
            found = found[:k + 1]
    if as_json:
        print(json.dumps([{"entry": f[1], "level": f[2], "message": f[3]} for f in found], indent=2))
    else:
        for _, n, lv, msg in found:
            print("[%s] mizup entry=%s %s" % (lv, n, msg))
    if apply:
        with zipfile.ZipFile(files[0]) as src, zipfile.ZipFile(files[0] + ".fixed", "w", zipfile.ZIP_DEFLATED, allowZip64=True) as dst:
            for info in src.infolist():
                name = sanitize(info.filename) + ("/" if info.is_dir() else "")
                if name.strip("/"):
                    dst.writestr(zipfile.ZipInfo(name, info.date_time), b"" if info.is_dir() else src.read(info), zipfile.ZIP_DEFLATED)
    return 1 if any(f[2] != "OK" for f in found) else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
