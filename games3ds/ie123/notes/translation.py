"""Build the player's Spanish translation layer (luishidalgoa/inazuma-eleven-123-spanish) as romfs files.

The player wants Spanish text and subtitled in-game cutscenes, but the original Japanese voices and
the original Japanese openings. The release has no option for that, so this applies only part of
the pack (its xdelta files patch the untranslated Japanese originals, `pack-1.0/manifiesto.json`):

  - text and code: archive.fa, cro/*.cro, import/sItxInazuma1.itx
  - not the sound/ files (*.SAD, *.SED, *.SWD, sound.pb/.pkb: the dub)
  - inside archive.fa (Level-5 "B123" container), the openings stay Japanese:
    */movie/op00*.moflex and their */movie/txt/op00*.dat lyric/timing files
  - and so does movie/logo_l5.moflex (the translation's version adds two long screens after the
    Level-5 logo: "Traduccion no oficial" and the credits; the player asked to drop them)
  - but menu/data_replace/title_movie_bg/* (the bottom-screen picture under the boot opening
    movie/OP.moflex: the song credits) stays Spanish, by the player's choice

`--keep-jp <japanese.3ds>` re-applies only the Japanese files to the existing layer archive.fa (in place,
idempotent; leaves the rest of it, e.g. a font fix, untouched).

Writes out/ie123/translation/romfs/... CROs there are the base build_mod.py patches (ina_main1/2);
the rest goes to the Retroid once (`--push`), next to the 60 fps mod in load/mods/<tid>/romfs/.

    .venv/bin/python games3ds/ie123/notes/translation.py <japanese.3ds> <unzipped pack-1.0 dir> [--push]
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "games3ds", "tools"))
from build_mod import romfs_files, ADB, RETROID_MODS, TID  # noqa: E402

OUT = os.path.join(ROOT, "out", "ie123", "translation", "romfs")
TEXT = ["archive.fa", "cro/ina_main1.cro", "cro/ina_main2.cro", "cro/ina_main3ogre.cro",
        "cro/ina_menu.cro", "import/sItxInazuma1.itx"]
KEEP_JP = ("/movie/op00", "/movie/txt/op00",
           "movie/logo_l5.moflex")   # v3.2 appends a translation notice + credits screen to the logo

# archive.fa ("B123"): header words at 0x04.. = dir table, dir hash, file table, names, data
DIRS, FILES, NAMES, DATA = 0x48, 0x302C, 0x3FBDC, 0x93B14


def fa_parse(path, base=0):
    """-> (file, {name: (index, data offset, size)}); offsets are relative to base + DATA
    (base: where archive.fa starts inside path, e.g. in a decrypted .3ds)."""
    f = open(path, "rb")
    f.seek(base)
    h = f.read(DATA)
    assert h[:4] == b"B123" and struct.unpack_from("<5I", h, 4) == (DIRS, 0x2958, FILES, NAMES, DATA)
    ndirs = struct.unpack_from("<H", h, 0x18)[0]

    def cstr(o):
        return h[o:h.index(b"\0", o)].decode("latin1")
    out = {}
    for d in range(ndirs):
        _, cnt, _, nstart, first, _, dname = struct.unpack_from("<IHHIIII", h, DIRS + 24 * d)
        dn = cstr(NAMES + dname)
        for i in range(first, first + cnt):
            _, n, a, b = struct.unpack_from("<4I", h, FILES + 16 * i)
            out[dn + cstr(NAMES + nstart + n)] = (i, a, b)
    return f, out


def fa_keep_openings(jp_path, es_path, jp_base=0):
    """Put the Japanese openings back into the translated archive (in place, or appended 16-aligned)."""
    jf, jo = fa_parse(jp_path, jp_base)
    keep = sorted(n for n in jo if any(k in n for k in KEEP_JP))
    _, eo = fa_parse(es_path)
    end = os.path.getsize(es_path)
    with open(es_path, "r+b") as out:
        for n in keep:
            _, a, b = jo[n]
            jf.seek(jp_base + DATA + a)
            data = jf.read(b)
            i, ea, eb = eo[n]
            if len(data) <= eb:
                off = ea
            else:
                end = (end + 15) & ~15
                off, end = end - DATA, end + len(data)
            out.seek(DATA + off)
            out.write(data)
            out.seek(FILES + 16 * i + 8)
            out.write(struct.pack("<II", off, len(data)))
    ff, fo = fa_parse(es_path)
    for n in keep:
        _, a, b = fo[n]
        ff.seek(DATA + a)
        jf.seek(jp_base + DATA + jo[n][1])
        assert ff.read(b) == jf.read(jo[n][2]), n
    return keep


def build(jp_rom, pack):
    man = {e["ruta"]: e for e in json.load(open(os.path.join(pack, "manifiesto.json")))["ficheros"]}
    files, f = romfs_files(jp_rom)
    tmp = os.path.join(os.path.dirname(OUT), "jp")
    os.makedirs(tmp, exist_ok=True)
    shutil.rmtree(OUT, ignore_errors=True)
    for r in TEXT:
        e = man[r]
        o, n = files["/" + r]
        f.seek(o)
        src = os.path.join(tmp, r.replace("/", "_"))
        with open(src, "wb") as w:
            while n:
                b = f.read(min(n, 1 << 24))
                w.write(b)
                n -= len(b)
        if hashlib.sha256(open(src, "rb").read()).hexdigest() != e["original_sha256"]:
            raise SystemExit(f"{r}: not the untranslated Japanese file")
        dst = os.path.join(OUT, r)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        subprocess.run(["xdelta3", "-d", "-f", "-s", src, os.path.join(pack, e["parche"]), dst], check=True)
        if hashlib.sha256(open(dst, "rb").read()).hexdigest() != e["resultado_sha256"]:
            raise SystemExit(f"{r}: patched result does not match the manifest")
        print(r, "patched")
    keep = fa_keep_openings(os.path.join(tmp, "archive.fa"), os.path.join(OUT, "archive.fa"))
    print("archive.fa: kept Japanese", *keep, sep="\n  ")
    shutil.rmtree(tmp)


def push():
    """Push the translation files except ina_main1/2 (build_mod.py pushes those, patched)."""
    for r in TEXT:
        if r in ("cro/ina_main1.cro", "cro/ina_main2.cro"):
            continue
        dst = f"{RETROID_MODS}/{TID}/romfs/{r}"
        subprocess.run([ADB, "shell", "mkdir", "-p", os.path.dirname(dst)], check=True)
        subprocess.run([ADB, "push", os.path.join(OUT, r), dst], check=True, capture_output=True)
        print("pushed", dst)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--keep-jp" in sys.argv:
        files, _ = romfs_files(args[0])
        keep = fa_keep_openings(args[0], os.path.join(OUT, "archive.fa"), files["/archive.fa"][0])
        print("archive.fa: Japanese", *keep, sep="\n  ")
    elif args:
        build(*args)
    if "--push" in sys.argv:
        push()
