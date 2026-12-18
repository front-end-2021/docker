#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
remove_comments.py - File ĐIỀU PHỐI: xóa comment khỏi file mã nguồn nhiều ngôn ngữ.

Cấu trúc thư mục (để tất cả các file cạnh nhau):
  remove_comments.py   điều phối: dòng lệnh, nhận diện ngôn ngữ, duyệt thư mục, đọc/ghi file
  core.py              lõi dùng chung: máy trạng thái quét mã, hoàn thiện kết quả
  lang_c_style.py      họ // và /* */   (C/C++, C#, Java, Kotlin, Go, Rust, JS/TS, PHP, CSS...)
  lang_hash.py         họ #             (Shell, Ruby, Perl, R, YAML, TOML, Dockerfile, PowerShell...)
  lang_python.py       Python           (dùng tokenize, hỗ trợ xóa docstring)
  lang_dash.py         họ --            (SQL, Lua, Haskell, Ada/VHDL)
  lang_markup.py       họ <!-- -->      (HTML, XML, SVG, Vue...)
  lang_misc.py         ; % ! ' REM (* *) (Lisp, ASM, Erlang, MATLAB, LaTeX, Fortran, VB, Batch, OCaml...)

Thêm một họ ngôn ngữ mới: tạo file lang_xxx.py có biến LANGUAGES (và tùy chọn hàm
strip(src, lang, keep_re, remove_docstrings)), rồi thêm tên module vào FAMILY_MODULES bên dưới.

Ví dụ:
  python remove_comments.py main.c                  # in kết quả ra màn hình
  python remove_comments.py src/ -o src_clean/      # ghi ra thư mục mới
  python remove_comments.py src/ -i                 # ghi đè (tạo file .bak)
  python remove_comments.py src/ -i --no-backup     # ghi đè, không backup
  python remove_comments.py app.py --remove-docstrings
  python remove_comments.py src/ -n                 # chạy thử, chỉ báo cáo
  python remove_comments.py src/ -o out -k "Copyright|SPDX|eslint"   # giữ comment khớp regex
  python remove_comments.py --list-languages
  cat a.js | python remove_comments.py - --lang javascript
"""
from __future__ import annotations

import argparse
import codecs
import fnmatch
import importlib
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import finalize, strip_generic  # noqa: E402
from lang_python import UnsafeResult      # noqa: E402

# Thứ tự module: file khớp ở module trước được ưu tiên nếu trùng đuôi.
FAMILY_MODULES = ["lang_c_style", "lang_python", "lang_hash", "lang_dash", "lang_markup", "lang_misc"]


# ---------------------------------------------------------------------------
# Đăng ký ngôn ngữ từ các module
# ---------------------------------------------------------------------------

LANGS: dict = {}          # tên ngôn ngữ -> Lang
LANG_MODULE: dict = {}    # tên ngôn ngữ -> module xử lý
EXT_MAP: dict = {}
NAME_MAP: dict = {}
NAME_PATTERNS: list = []

for _mod_name in FAMILY_MODULES:
    _mod = importlib.import_module(_mod_name)
    for _lang, _exts, _names, _patterns in _mod.LANGUAGES:
        LANGS[_lang.name] = _lang
        LANG_MODULE[_lang.name] = _mod
        for _e in _exts:
            EXT_MAP.setdefault(_e.lower(), _lang.name)
        for _n in _names:
            NAME_MAP.setdefault(_n, _lang.name)
        for _p in _patterns:
            NAME_PATTERNS.append((_p, _lang.name))

LANG_ALIASES = {
    "cpp": "c", "c++": "c", "objc": "c", "objective-c": "c", "cuda": "c", "glsl": "c", "proto": "c",
    "cs": "csharp", "c#": "csharp", "js": "javascript", "ts": "javascript", "typescript": "javascript",
    "jsx": "javascript", "tsx": "javascript", "py": "python", "sh": "shell", "bash": "shell", "zsh": "shell",
    "rb": "ruby", "rs": "rust", "kt": "kotlin", "yml": "yaml", "xml": "html", "vue": "html",
    "ps1": "powershell", "pwsh": "powershell", "hs": "haskell", "octave": "matlab", "tex": "latex",
    "terraform": "hcl", "tf": "hcl", "less": "scss", "sass": "scss", "make": "makefile", "docker": "dockerfile",
    "bat": "batch", "cmd": "batch", "vhdl": "ada", "clojure": "lisp", "scheme": "lisp", "racket": "lisp",
    "elisp": "lisp", "ocaml": "ocaml", "f#": "fsharp", "delphi": "pascal", "json5": "jsonc",
}

SHEBANG_MAP = [
    ("python", "python"), ("pypy", "python"), ("node", "javascript"), ("deno", "javascript"),
    ("bun", "javascript"), ("bash", "shell"), ("sh", "shell"), ("zsh", "shell"), ("ksh", "shell"),
    ("dash", "shell"), ("fish", "shell"), ("ruby", "ruby"), ("perl", "perl"), ("php", "php"),
    ("lua", "lua"), ("Rscript", "r"), ("pwsh", "powershell"), ("julia", "julia"), ("elixir", "elixir"),
    ("tclsh", "tcl"), ("awk", "awk"), ("gawk", "awk"),
]


def get_lang(name):
    key = name.lower()
    key = LANG_ALIASES.get(key, key)
    return LANGS.get(key)


def detect_lang(path):
    base = os.path.basename(path)
    if base in NAME_MAP:
        return LANGS[NAME_MAP[base]]
    low = base.lower()
    for pat, name in NAME_PATTERNS:
        if fnmatch.fnmatch(low, pat):
            return LANGS[name]
    ext = os.path.splitext(low)[1]
    if ext in EXT_MAP:
        return LANGS[EXT_MAP[ext]]
    if not ext:   # file không có phần mở rộng: thử đọc shebang
        try:
            with open(path, "rb") as f:
                first = f.readline(200).decode("utf-8", "replace")
        except OSError:
            return None
        m = re.match(r"#!\s*(\S+)(?:\s+(?:-\S+\s+)*(\S+))?", first)
        if m:
            prog = os.path.basename(m.group(1))
            if prog == "env" and m.group(2):
                prog = os.path.basename(m.group(2))
            for key, name in SHEBANG_MAP:
                if re.fullmatch(re.escape(key) + r"[\d.]*", prog):
                    return LANGS[name]
    return None

# ---------------------------------------------------------------------------
# Điều phối xử lý
# ---------------------------------------------------------------------------

def strip_source(src, lang, keep_re=None, remove_docstrings=False, collapse_blank=False):
    """Xóa comment trong chuỗi `src`. Trả về (mã mới, số comment đã xóa)."""
    crlf = "\r\n" in src
    s = src.replace("\r\n", "\n") if crlf else src
    result = None
    module = LANG_MODULE.get(lang.name)
    special = getattr(module, "strip", None)
    if special is not None:                  # module có bộ xử lý riêng (vd. Python)
        result = special(s, lang, keep_re, remove_docstrings)
    if result is None:                       # mặc định: máy trạng thái chung
        result = strip_generic(s, lang, keep_re)
    new, spans, count = result
    if count:
        new = finalize(s, new, spans)
    if collapse_blank:
        new = re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", new)
    if crlf:
        new = new.replace("\n", "\r\n")
    return new, count


# ---------------------------------------------------------------------------
# Đọc / ghi file
# ---------------------------------------------------------------------------

def read_text(path):
    with open(path, "rb") as f:
        data = f.read()
    if b"\x00" in data[:8192]:
        return None, None   # file nhị phân
    if data.startswith(codecs.BOM_UTF8):
        return data.decode("utf-8-sig"), "utf-8-sig"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("latin-1"), "latin-1"


def write_text(path, text, enc):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding=enc, newline="") as f:
        f.write(text)


DEFAULT_EXCLUDE_DIRS = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", ".tox",
                        ".mypy_cache", ".pytest_cache", ".ruff_cache", ".idea", ".gradle"}


def collect(paths, excludes, out_dir):
    """Sinh (đường dẫn, đường dẫn tương đối khi xuất)."""
    out_real = os.path.realpath(out_dir) if out_dir else None
    multi = len(paths) > 1
    for p in paths:
        if os.path.isfile(p):
            yield p, os.path.basename(p)
        elif os.path.isdir(p):
            base = os.path.basename(os.path.normpath(p))
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs
                                 if d not in DEFAULT_EXCLUDE_DIRS
                                 and not any(fnmatch.fnmatch(d, x) for x in excludes)
                                 and os.path.realpath(os.path.join(root, d)) != out_real)
                for fn in sorted(files):
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, p)
                    if any(fnmatch.fnmatch(fn, x) or fnmatch.fnmatch(rel, x) for x in excludes):
                        continue
                    yield full, (os.path.join(base, rel) if multi else rel)
        else:
            print(f"[!] Không tìm thấy: {p}", file=sys.stderr)

def list_languages():
    for mod_name in FAMILY_MODULES:
        print(f"[{mod_name}.py]")
        for lang, exts, names, patterns in importlib.import_module(mod_name).LANGUAGES:
            items = ", ".join(list(exts) + list(names) + list(patterns)) or "(chỉ dùng qua --lang)"
            print(f"  {lang.name:13} {items}")


# ---------------------------------------------------------------------------
# Dòng lệnh
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Xóa comment khỏi file mã nguồn (nhiều ngôn ngữ lập trình).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("Ví dụ:", 1)[1])
    ap.add_argument("paths", nargs="*", help="file hoặc thư mục cần xử lý ('-' = đọc từ stdin)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("-i", "--in-place", action="store_true", help="ghi đè lên file gốc")
    mode.add_argument("-o", "--output", metavar="DIR", help="ghi kết quả vào thư mục DIR (giữ cấu trúc thư mục)")
    ap.add_argument("--no-backup", action="store_true", help="không tạo file .bak khi dùng -i")
    ap.add_argument("-l", "--lang", help="ép dùng một ngôn ngữ (vd: python, c, javascript, matlab)")
    ap.add_argument("--remove-docstrings", action="store_true", help="(Python) xóa cả docstring")
    ap.add_argument("-k", "--keep", action="append", metavar="REGEX",
                    help="giữ lại comment khớp regex (dùng được nhiều lần), vd: 'Copyright|SPDX'")
    ap.add_argument("--collapse-blank-lines", action="store_true", help="gộp nhiều dòng trống liên tiếp thành 1")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="bỏ qua file/thư mục khớp mẫu, vd: '*.min.js' hoặc 'vendor'")
    ap.add_argument("--copy-others", action="store_true",
                    help="(với -o) sao chép cả các file không hỗ trợ để thư mục đích đầy đủ")
    ap.add_argument("-n", "--dry-run", action="store_true", help="chỉ báo cáo, không ghi gì")
    ap.add_argument("--list-languages", action="store_true", help="liệt kê ngôn ngữ/đuôi file được hỗ trợ")
    ap.add_argument("-q", "--quiet", action="store_true", help="ít thông báo hơn")
    args = ap.parse_args(argv)
    try:
        sys.stderr.reconfigure(errors="replace")
    except AttributeError:
        pass

    if args.list_languages:
        list_languages()
        return 0
    if not args.paths:
        ap.print_help()
        return 1

    forced = None
    if args.lang:
        forced = get_lang(args.lang)
        if not forced:
            print(f"[!] Ngôn ngữ không hỗ trợ: {args.lang}. Xem --list-languages", file=sys.stderr)
            return 2

    keep_re = re.compile("|".join(f"(?:{k})" for k in args.keep)) if args.keep else None
    opts = dict(keep_re=keep_re, remove_docstrings=args.remove_docstrings,
                collapse_blank=args.collapse_blank_lines)

    def log(msg):
        if not args.quiet:
            print(msg, file=sys.stderr)

    # --- stdin ---
    if args.paths == ["-"]:
        if not forced:
            print("[!] Đọc từ stdin cần chỉ định --lang", file=sys.stderr)
            return 2
        new, _ = strip_source(sys.stdin.read(), forced, **opts)
        sys.stdout.write(new)
        return 0

    jobs = list(collect(args.paths, args.exclude, args.output))
    to_stdout = not (args.in_place or args.output or args.dry_run)
    if to_stdout and (len(jobs) != 1 or not os.path.isfile(args.paths[0])):
        print("[!] Khi xử lý nhiều file hoặc thư mục, hãy dùng -o DIR, -i hoặc -n.", file=sys.stderr)
        return 2

    n_files = n_changed = n_comments = n_skipped = 0
    for path, rel in jobs:
        lang = forced or detect_lang(path)
        if lang is None:
            n_skipped += 1
            if args.output and args.copy_others and not args.dry_run:
                dest = os.path.join(args.output, rel)
                os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
                shutil.copy2(path, dest)
            continue
        try:
            src, enc = read_text(path)
        except OSError as exc:
            print(f"[!] Không đọc được {path}: {exc}", file=sys.stderr)
            continue
        if src is None:
            n_skipped += 1
            continue
        try:
            new, cnt = strip_source(src, lang, **opts)
        except UnsafeResult as exc:
            print(f"[!] Bỏ qua {path}: {exc}", file=sys.stderr)
            new, cnt = src, 0
        n_files += 1
        changed = new != src
        n_changed += changed
        n_comments += cnt

        if to_stdout:
            sys.stdout.write(new)
        elif args.dry_run:
            if changed:
                log(f"  {path}  [{lang.name}]  -{cnt} comment")
        elif args.in_place:
            if changed:
                if not args.no_backup:
                    shutil.copy2(path, path + ".bak")
                write_text(path, new, enc)
                log(f"  {path}  -{cnt} comment")
        else:
            dest = os.path.join(args.output, rel)
            write_text(dest, new, enc)
            if changed:
                log(f"  {path} -> {dest}  -{cnt} comment")

    if not to_stdout:
        verb = "Sẽ thay đổi" if args.dry_run else "Đã thay đổi"
        log(f"\nĐã xử lý {n_files} file. {verb} {n_changed} file, xóa {n_comments} comment. "
            f"Bỏ qua {n_skipped} file không hỗ trợ/nhị phân.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
