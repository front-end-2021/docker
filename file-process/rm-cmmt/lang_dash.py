# -*- coding: utf-8 -*-
"""
lang_dash.py - Họ "--"

Ngôn ngữ: SQL, Lua, Haskell/Elm/PureScript, Ada/VHDL.

Muốn thêm ngôn ngữ cùng kiểu comment: thêm một dòng register(Lang(...), exts=(...)).
"""
from core import C_BLOCK, DQ, SQ, Lang, S, language_table

LANGUAGES, register = language_table()

register(Lang("sql", line=("--",), block=C_BLOCK,
              strings=(S("'", esc=None, ml=True), S('"', esc=None), S("`", esc=None))),
         exts=(".sql", ".pgsql", ".psql", ".ddl", ".dml", ".hql", ".plsql", ".pls", ".pkb", ".pks"))
register(Lang("lua", line=("--",), lua_long=True, strings=(DQ, SQ)), exts=(".lua", ".rockspec", ".luau"))
register(Lang("haskell", line=("--",), block=(("{-", "-}"),), nested=True, strings=(DQ, SQ), char_literal=True,
              line_next_forbid="!#$%&*+./<=>?@\\^|~:", keep_prefix=("{-#",)),
         exts=(".hs", ".elm", ".purs", ".agda", ".idr"))
register(Lang("ada", line=("--",), strings=(S('"', esc=None),)), exts=(".adb", ".ads", ".ada", ".vhd", ".vhdl"))
