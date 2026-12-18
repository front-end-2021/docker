# -*- coding: utf-8 -*-
"""
lang_python.py - Python.

Dùng module `tokenize` chuẩn nên chính xác tuyệt đối:
  * giữ shebang và dòng khai báo encoding,
  * tùy chọn xóa docstring (tự chèn `pass` nếu thân hàm/lớp chỉ còn docstring),
  * kiểm tra lại bằng `ast.parse`; nếu kết quả không hợp lệ thì báo lỗi, không ghi.
Nếu file có lỗi cú pháp (vd. code Python 2) thì trả về None để dùng bộ xử lý tổng quát.
"""
from __future__ import annotations

import ast
import io
import re
import tokenize

from core import DQ, SQ, Lang, S, language_table

LANGUAGES, register = language_table()

PY_STRINGS = (S('"""', ml=True), S("'''", ml=True), DQ, SQ)
register(Lang("python", line=("#",), strings=PY_STRINGS),
         exts=(".py", ".pyw", ".pyi", ".pyx", ".pxd", ".pxi", ".gyp", ".bzl", ".star"),
         names=("SConstruct", "SConscript", "BUILD", "WORKSPACE", "BUILD.bazel"))


CODING_RE = re.compile(r"^[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+")


class UnsafeResult(Exception):
    pass


def strip_python(src, keep_re=None, remove_docstrings=False, safe_pass=False):
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except Exception:
        return None   # code lỗi cú pháp -> dùng bộ xử lý tổng quát

    offs = [0]
    for ln in src.split("\n"):
        offs.append(offs[-1] + len(ln) + 1)

    def off(pos):
        return offs[pos[0] - 1] + pos[1]

    T = tokenize
    edits = []
    for t in toks:
        if t.type != T.COMMENT:
            continue
        row = t.start[0]
        if row == 1 and t.string.startswith("#!"):
            continue
        if row <= 2 and CODING_RE.match(t.string):
            continue
        if keep_re and keep_re.search(t.string):
            continue
        edits.append((off(t.start), off(t.end), ""))

    if remove_docstrings:
        sig = [t for t in toks if t.type not in (T.NL, T.COMMENT)]
        for k, t in enumerate(sig):
            if t.type != T.STRING:
                continue
            prev = sig[k - 1] if k > 0 else None
            if prev is not None and prev.type not in (T.NEWLINE, T.INDENT, T.DEDENT):
                continue
            nxt = sig[k + 1] if k + 1 < len(sig) else None
            if nxt is None or nxt.type not in (T.NEWLINE, T.ENDMARKER):
                continue
            a, b = off(t.start), off(t.end)
            if keep_re and keep_re.search(src[a:b]):
                continue
            rep = ""
            if prev is not None and prev.type == T.INDENT:
                after = sig[k + 2] if k + 2 < len(sig) else None
                if safe_pass or after is None or after.type in (T.DEDENT, T.ENDMARKER):
                    rep = "pass"   # thân hàm/lớp chỉ có docstring
            edits.append((a, b, rep + "\n" * src[a:b].count("\n")))

    edits.sort()
    parts, last = [], 0
    for a, b, rep in edits:
        parts.append(src[last:a])
        parts.append(rep)
        last = b
    parts.append(src[last:])
    new = "".join(parts)

    # Kiểm tra an toàn: nếu bản gốc hợp lệ thì bản mới cũng phải hợp lệ
    if edits:
        try:
            ast.parse(src)
        except SyntaxError:
            pass
        else:
            try:
                ast.parse(new)
            except SyntaxError as exc:
                if remove_docstrings and not safe_pass:
                    # vd. thân hàm gồm nhiều chuỗi liên tiếp: thử lại, chèn `pass` ở đầu mỗi khối
                    return strip_python(src, keep_re, remove_docstrings, safe_pass=True)
                raise UnsafeResult(f"kết quả không hợp lệ ({exc.msg}, dòng {exc.lineno})")
    return new, [(a, b) for a, b, _ in edits], len(edits)


def strip(src, lang, keep_re=None, remove_docstrings=False):
    """Điểm vào chuẩn mà bộ điều phối gọi. Trả về (mã mới, các vùng đã xóa, số comment) hoặc None."""
    return strip_python(src, keep_re, remove_docstrings)
