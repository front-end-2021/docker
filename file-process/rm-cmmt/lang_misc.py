# -*- coding: utf-8 -*-
"""
lang_misc.py - Các kiểu comment khác: ; % ! ' REM :: (* *) { }

Ngôn ngữ: Lisp/Clojure/Scheme/Racket, Assembly, Erlang, MATLAB/Octave, LaTeX, Fortran,
Visual Basic, Batch (.bat/.cmd), OCaml, F#, Pascal/Delphi.

Muốn thêm ngôn ngữ cùng kiểu comment: thêm một dòng register(Lang(...), exts=(...)).
"""
from core import DQ, SQ, Lang, S, language_table

LANGUAGES, register = language_table()

register(Lang("lisp", line=(";",), block=(("#|", "|#"),), nested=True, line_prev_forbid="\\",
              strings=(S('"', ml=True),)),
         exts=(".lisp", ".lsp", ".cl", ".el", ".scm", ".ss", ".rkt", ".clj", ".cljs", ".cljc", ".edn",
               ".fnl", ".hy", ".sld"))
register(Lang("asm", line=(";",), strings=(DQ, SQ)), exts=(".asm", ".nasm", ".inc.asm"))
register(Lang("erlang", line=("%",), line_prev_forbid="$", strings=(S('"', ml=True),)), exts=(".erl", ".hrl"))
register(Lang("matlab", line=("%",), block=(("%{", "%}"),), block_line_start=True, transpose_quote=True,
              strings=(DQ, S("'", esc=None))))   # .m trùng với Objective-C -> dùng --lang matlab
register(Lang("latex", line=("%",), line_prev_forbid="\\"), exts=(".tex", ".sty", ".cls", ".ltx", ".dtx", ".bbx"))
register(Lang("fortran", line=("!",), strings=(S("'", esc=None), S('"', esc=None))),
         exts=(".f90", ".f95", ".f03", ".f08", ".f18"))
register(Lang("vb", line=("'",), strings=(S('"', esc=None),)), exts=(".vb", ".vbs", ".bas", ".vba"))
register(Lang("batch", line=("rem", "@rem", "::"), case_insensitive=True, line_start_only=True),
         exts=(".bat", ".cmd"))
register(Lang("ocaml", block=(("(*", "*)"),), nested=True, strings=(S('"', ml=True), SQ), char_literal=True),
         exts=(".ml", ".mli", ".mll", ".mly"))
register(Lang("fsharp", line=("//",), block=(("(*", "*)"),),
              strings=(S('"""', esc=None, ml=True), S('@"', '"', None, True), S('"', ml=True), SQ),
              char_literal=True),
         exts=(".fs", ".fsi", ".fsx"))
register(Lang("pascal", line=("//",), block=(("{", "}"), ("(*", "*)")), strings=(S("'", esc=None),),
              keep_prefix=("{$", "(*$")),
         exts=(".pas", ".pp", ".dpr", ".lpr", ".dpk"))
