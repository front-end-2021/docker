# -*- coding: utf-8 -*-
"""
core.py - Lõi dùng chung cho mọi ngôn ngữ.

  * `Lang`        : mô tả cú pháp comment/chuỗi của một ngôn ngữ.
  * `S(...)`      : khai báo một loại chuỗi ký tự.
  * `strip_generic`: máy trạng thái quét mã nguồn, bỏ comment nhưng giữ nguyên chuỗi.
  * `finalize`    : xóa dòng chỉ còn khoảng trắng sau khi bỏ comment, cắt khoảng trắng cuối dòng.
  * `language_table`: tiện ích để mỗi file ngôn ngữ khai báo danh sách ngôn ngữ của mình.
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# Khai báo ngôn ngữ
# ---------------------------------------------------------------------------

def S(op, cl=None, esc="\\", ml=False):
    """Mô tả một loại chuỗi: (mở, đóng, ký tự escape | None, cho phép nhiều dòng)."""
    return (op, cl if cl is not None else op, esc, ml)


@dataclass(frozen=True)
class Lang:
    name: str
    line: tuple = ()                 # dấu comment một dòng, vd ("//", "#")
    block: tuple = ()                # comment khoi, vd (("/*", "*/"),)
    nested: bool = False             # comment khối lồng nhau (Rust, Swift, Haskell...)
    strings: tuple = ()              # các loại chuỗi, tạo bằng S(...)
    char_literal: bool = False       # ' chỉ là chuỗi khi có dạng ký tự 'x', '\n'
    regex_literal: bool = False      # nhận diện /regex/ của JavaScript
    line_prev_need: Optional[str] = None  # trước dấu comment phải là khoảng trắng/đầu dòng/ký tự trong chuỗi này
    line_prev_forbid: str = ""       # ký tự đứng trước khiến dấu comment không hợp lệ
    line_next_forbid: str = ""       # ký tự đứng sau khiến dấu comment không hợp lệ
    line_start_only: bool = False    # comment chỉ hợp lệ ở đầu dòng
    block_line_start: bool = False   # comment khối phải bắt đầu ở đầu dòng (=begin, %{)
    quote_boundary: bool = False     # dấu nháy chỉ mở chuỗi sau khoảng trắng/:[{,  (YAML)
    transpose_quote: bool = False    # ' sau tên biến là phép chuyển vị (MATLAB)
    lua_long: bool = False           # --[[ ]] và [[ ]] của Lua
    raw_cpp: bool = False            # R"delim( ... )delim"
    raw_rust: bool = False           # r#" ... "#
    case_insensitive: bool = False   # REM / rem (Batch)
    keep_prefix: tuple = ()          # comment bắt đầu bằng các chuỗi này sẽ được giữ


C_BLOCK = (("/*", "*/"),)
DQ, SQ = S('"'), S("'")


def language_table():
    """Trả về (bảng, hàm register). Mỗi phần tử bảng: (Lang, đuôi file, tên file, mẫu tên file)."""
    table = []

    def register(lang, exts=(), names=(), patterns=()):
        table.append((lang, tuple(exts), tuple(names), tuple(patterns)))

    return table, register


# ---------------------------------------------------------------------------
# Máy trạng thái tổng quát
# ---------------------------------------------------------------------------

CHAR_RE = re.compile(r"'(?:\\.[^'\n]{0,9}|[^\\'\n])'")
RAW_CPP_RE = re.compile(r'(?<![A-Za-z0-9_])(?:u8|[LuU])?R"([^()\\\s]{0,16})\(')
RAW_RUST_RE = re.compile(r'(?<![A-Za-z0-9_])b?r(#*)"')
LUA_COMMENT_RE = re.compile(r"--\[(=*)\[")
LUA_STRING_RE = re.compile(r"\[(=*)\[")
JS_REGEX_PREV = set("(,=:[!&|?{};+-*%~^<>}")
JS_REGEX_KEYWORDS = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw",
                     "case", "do", "else", "yield", "await"}
TAIL_IDENT_RE = re.compile(r"([A-Za-z_$][\w$]*)$")


def _is_ident(ch):
    return ch.isalnum() or ch == "_"


def strip_generic(src, lang, keep_re=None):
    """Trả về (mã mới, danh sách vùng đã xóa, số comment đã xóa)."""
    n = len(src)
    out = []
    spans = []
    count = 0
    i = 0

    # Giữ nguyên dòng shebang
    if src.startswith("#!") and n > 2 and src[2] in "/ ":
        j = src.find("\n")
        i = n if j < 0 else j
        out.append(src[:i])

    lines = sorted(lang.line, key=len, reverse=True)
    blocks = sorted(lang.block, key=lambda b: len(b[0]), reverse=True)
    strings = sorted(lang.strings, key=lambda s: len(s[0]), reverse=True)

    starters = set()
    for mk in lines:
        starters.add(mk[0])
        if lang.case_insensitive:
            starters.update((mk[0].lower(), mk[0].upper()))
    for s, _ in blocks:
        starters.add(s[0])
    for s in strings:
        starters.add(s[0][0])
    if lang.raw_cpp:
        starters.update("RuUL")
    if lang.raw_rust:
        starters.update("br")
    if lang.lua_long:
        starters.update("-[")
    if lang.regex_literal:
        starters.add("/")
    starter_re = re.compile("[" + "".join(re.escape(c) for c in sorted(starters)) + "]")

    def at_line_start(k):
        p = src.rfind("\n", 0, k) + 1
        return src[p:k].strip() == ""

    def starts(tok, k):
        if lang.case_insensitive:
            return src[k:k + len(tok)].lower() == tok.lower()
        return src.startswith(tok, k)

    def drop(a, b, block):
        nonlocal count
        text = src[a:b]
        if (lang.keep_prefix and text.startswith(lang.keep_prefix)) or (keep_re and keep_re.search(text)):
            out.append(text)
            return 0
        nl = text.count("\n")
        spans.append((a, b))
        count += 1
        if nl:
            out.append("\n" * nl)
        if not block:
            return 0
        # Bỏ khoảng trắng thừa ngay sau comment khối
        k = b
        while k < n and src[k] in " \t":
            k += 1
        rest_empty = k >= n or src[k] == "\n"
        if not rest_empty and at_line_start(a):
            if nl:   # code tiếp tục trên dòng mới -> giữ thụt lề của dòng bắt đầu
                out.append(src[src.rfind("\n", 0, a) + 1:a])
            return k - b
        if not rest_empty and a > 0 and src[a - 1] in " \t" and k > b:
            return k - b
        if not nl and a > 0 and b < n and not src[a - 1].isspace() and not src[b].isspace():
            out.append(" ")   # tránh dính 2 token: a/**/b -> a b
        return 0

    def line_ok(k, mk):
        prev = src[k - 1] if k > 0 else "\n"
        nxt = src[k + len(mk)] if k + len(mk) < n else ""
        if lang.line_start_only and not at_line_start(k):
            return False
        if lang.line_prev_need is not None and not (prev.isspace() or prev in lang.line_prev_need):
            return False
        if k > 0 and prev in lang.line_prev_forbid:
            return False
        if nxt and nxt in lang.line_next_forbid:
            return False
        if mk[-1].isalpha() and nxt and _is_ident(nxt):   # "rem" phải là từ riêng
            return False
        return True

    def scan_string(k, cl, esc, ml):
        while k < n:
            ch = src[k]
            if esc and ch == esc:
                k += 2
                continue
            if src.startswith(cl, k):
                return k + len(cl)
            if ch == "\n" and not ml:
                return k
            k += 1
        return n

    def scan_template(k):
        """Template literal JS: `...${ biểu thức có thể chứa `lồng nhau` }...`"""
        while k < n:
            ch = src[k]
            if ch == "\\":
                k += 2
            elif ch == "`":
                return k + 1
            elif ch == "$" and src.startswith("${", k):
                k = scan_template_expr(k + 2)
            else:
                k += 1
        return n

    def scan_template_expr(k):
        depth = 1
        start = k
        while k < n:
            ch = src[k]
            if ch in "\"'":
                k = scan_string(k + 1, ch, "\\", False)
            elif ch == "`":
                k = scan_template(k + 1)
            elif src.startswith("//", k):
                k = src.find("\n", k)
                k = n if k < 0 else k
            elif src.startswith("/*", k):
                k = find_end(k + 2, "*/")
            elif ch == "/" and regex_allowed(src[max(start, k - 60):k]) and scan_regex(k):
                k = scan_regex(k)
            else:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return k + 1
                k += 1
        return n

    def regex_allowed(tail=None):
        if tail is None:
            tail = "".join(out[-60:])
        tail = tail.rstrip()
        if not tail:
            return True
        if tail[-1] in JS_REGEX_PREV:
            return True
        m = TAIL_IDENT_RE.search(tail)
        return bool(m and m.group(1) in JS_REGEX_KEYWORDS)

    def scan_regex(k):
        k += 1
        in_cls = False
        while k < n:
            ch = src[k]
            if ch == "\\":
                k += 2
                continue
            if ch == "\n":
                return None
            if in_cls:
                if ch == "]":
                    in_cls = False
            elif ch == "[":
                in_cls = True
            elif ch == "/":
                k += 1
                while k < n and src[k].isalpha():
                    k += 1
                return k
            k += 1
        return None

    def find_end(start, end_tok):
        k = src.find(end_tok, start)
        return n if k < 0 else k + len(end_tok)

    while i < n:
        c = src[i]
        if c not in starters:
            m = starter_re.search(src, i)
            j = m.start() if m else n
            out.append(src[i:j])
            i = j
            continue

        # --- Lua: --[[ ]] va [[ ]] ---
        if lang.lua_long:
            m = LUA_COMMENT_RE.match(src, i)
            if m:
                k = find_end(m.end(), "]" + m.group(1) + "]")
                i = k + drop(i, k, True)
                continue
            m = LUA_STRING_RE.match(src, i)
            if m:
                k = find_end(m.end(), "]" + m.group(1) + "]")
                out.append(src[i:k])
                i = k
                continue

        # --- Raw string C++ / Rust ---
        if lang.raw_cpp and c in "RuUL":
            m = RAW_CPP_RE.match(src, i)
            if m:
                k = find_end(m.end(), ")" + m.group(1) + '"')
                out.append(src[i:k])
                i = k
                continue
        if lang.raw_rust and c in "br":
            m = RAW_RUST_RE.match(src, i)
            if m:
                k = find_end(m.end(), '"' + m.group(1))
                out.append(src[i:k])
                i = k
                continue

        # --- Comment khối ---
        handled = False
        for s, e in blocks:
            if not src.startswith(s, i):
                continue
            if s == "(*" and src.startswith("(*)", i):   # toán tử (*) của OCaml/F#
                continue
            if lang.block_line_start:
                after = i + len(s)
                if not at_line_start(i) or (after < n and _is_ident(src[after])):
                    continue
                m = re.compile(r"^[ \t]*" + re.escape(e) + r"(?![A-Za-z0-9_])[^\n]*", re.M).search(src, after)
                k = m.end() if m else n
            elif lang.nested:
                depth, k = 1, i + len(s)
                while k < n and depth:
                    if src.startswith(e, k):
                        depth -= 1
                        k += len(e)
                    elif src.startswith(s, k):
                        depth += 1
                        k += len(s)
                    else:
                        k += 1
            else:
                k = find_end(i + len(s), e)
            i = k + drop(i, k, True)
            handled = True
            break
        if handled:
            continue

        # --- Comment một dòng ---
        for mk in lines:
            if starts(mk, i) and line_ok(i, mk):
                k = src.find("\n", i)
                k = n if k < 0 else k
                if lang.name == "php":
                    q = src.find("?>", i, k)
                    if q >= 0:
                        k = q
                drop(i, k, False)
                i = k
                handled = True
                break
        if handled:
            continue

        # --- Chuỗi ký tự ---
        for op, cl, esc, ml in strings:
            if not src.startswith(op, i):
                continue
            prev = src[i - 1] if i > 0 else "\n"
            if op == "'" and lang.char_literal:
                m = CHAR_RE.match(src, i)
                if m:
                    out.append(m.group())
                    i = m.end()
                    handled = True
                break
            if lang.quote_boundary and op[0] in "'\"" and not (prev.isspace() or prev in ":[{,(=-|>"):
                continue
            if lang.transpose_quote and op == "'" and (prev.isalnum() or prev in ")]}'._"):
                continue
            if op == "`" and lang.regex_literal:
                k = scan_template(i + 1)
            else:
                k = scan_string(i + len(op), cl, esc, ml)
            out.append(src[i:k])
            i = k
            handled = True
            break
        if handled:
            continue

        # --- Regex literal JavaScript ---
        if lang.regex_literal and c == "/" and regex_allowed():
            k = scan_regex(i)
            if k:
                out.append(src[i:k])
                i = k
                continue

        out.append(c)
        i += 1

    return "".join(out), spans, count


# ---------------------------------------------------------------------------
# Hoàn thiện kết quả
# ---------------------------------------------------------------------------

def finalize(orig, new, spans):
    """Xóa dòng chỉ còn khoảng trắng sau khi bỏ comment, cắt khoảng trắng cuối dòng."""
    olines = orig.split("\n")
    nlines = new.split("\n")
    if len(olines) != len(nlines):
        return new
    starts, pos = [], 0
    for ln in olines:
        starts.append(pos)
        pos += len(ln) + 1
    touched = set()
    for a, b in spans:
        la = bisect.bisect_right(starts, a) - 1
        lb = bisect.bisect_right(starts, max(a, b - 1)) - 1
        touched.update(range(la, lb + 1))
    res = []
    for idx, ln in enumerate(nlines):
        if idx in touched:
            if not ln.strip():
                continue
            ln = ln.rstrip()
        res.append(ln)
    if 0 in touched:
        while len(res) > 1 and not res[0].strip():
            res.pop(0)
    text = "\n".join(res)
    if orig.endswith("\n") and text and not text.endswith("\n"):
        text += "\n"
    return text
