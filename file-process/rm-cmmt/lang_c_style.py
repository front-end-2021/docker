# -*- coding: utf-8 -*-
"""
lang_c_style.py - Họ "//" và "/* */"

Ngôn ngữ: C, C++, Objective-C, CUDA, GLSL, C#, Java, Kotlin, Scala, Swift, Dart,
Groovy, Go, Rust, JavaScript/TypeScript, JSONC, Solidity, Verilog, Zig, PHP, CSS, SCSS/LESS, Terraform/HCL.

Muốn thêm ngôn ngữ cùng kiểu comment: thêm một dòng register(Lang(...), exts=(...)).
"""
from core import C_BLOCK, DQ, SQ, Lang, S, language_table

LANGUAGES, register = language_table()

register(Lang("c", line=("//",), block=C_BLOCK, strings=(DQ, SQ), char_literal=True, raw_cpp=True),
         exts=(".c", ".h", ".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp",
               ".ino", ".cu", ".cuh", ".m", ".mm", ".glsl", ".vert", ".frag", ".geom", ".comp", ".tesc",
               ".tese", ".hlsl", ".fx", ".metal", ".wgsl", ".proto", ".idl"))
register(Lang("csharp", line=("//",), block=C_BLOCK, char_literal=True,
              strings=(S('"""', esc=None, ml=True), S('@$"', '"', None, True), S('$@"', '"', None, True),
                       S('@"', '"', None, True), DQ, SQ)),
         exts=(".cs", ".csx"))
register(Lang("java", line=("//",), block=C_BLOCK, strings=(S('"""', ml=True), DQ, SQ), char_literal=True),
         exts=(".java", ".jav"))
register(Lang("kotlin", line=("//",), block=C_BLOCK, nested=True, strings=(S('"""', esc=None, ml=True), DQ, SQ),
              char_literal=True),
         exts=(".kt", ".kts"))
register(Lang("scala", line=("//",), block=C_BLOCK, nested=True, strings=(S('"""', esc=None, ml=True), DQ, SQ),
              char_literal=True),
         exts=(".scala", ".sc", ".sbt"))
register(Lang("swift", line=("//",), block=C_BLOCK, nested=True, strings=(S('"""', ml=True), DQ)),
         exts=(".swift",))
register(Lang("dart", line=("//",), block=C_BLOCK, strings=(S('"""', ml=True), S("'''", ml=True), DQ, SQ)),
         exts=(".dart",))
register(Lang("groovy", line=("//",), block=C_BLOCK, strings=(S('"""', ml=True), S("'''", ml=True), DQ, SQ)),
         exts=(".groovy", ".gradle", ".gvy"), names=("Jenkinsfile",))
register(Lang("go", line=("//",), block=C_BLOCK, strings=(DQ, S("`", esc=None, ml=True), SQ), char_literal=True,
              keep_prefix=("//go:", "// +build", "//export ", "//line ")),
         exts=(".go",))
register(Lang("rust", line=("//",), block=C_BLOCK, nested=True, strings=(S('"', ml=True), SQ), char_literal=True,
              raw_rust=True),
         exts=(".rs",))
register(Lang("javascript", line=("//",), block=C_BLOCK, strings=(DQ, SQ, S("`", ml=True)), regex_literal=True,
              keep_prefix=("/// <reference", "/// <amd")),
         exts=(".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".es6"))
register(Lang("jsonc", line=("//",), block=C_BLOCK, strings=(DQ, SQ)),
         exts=(".jsonc", ".json5"))
register(Lang("solidity", line=("//",), block=C_BLOCK, strings=(DQ, SQ)), exts=(".sol",))
register(Lang("verilog", line=("//",), block=C_BLOCK, strings=(DQ,)), exts=(".v", ".vh", ".sv", ".svh"))
register(Lang("zig", line=("//",), strings=(DQ, SQ, S("\\\\", "\n", None)), char_literal=True), exts=(".zig",))
register(Lang("php", line=("//", "#"), block=C_BLOCK, line_next_forbid="[",
              strings=(S('"', ml=True), S("'", ml=True), S("`", ml=True))),
         exts=(".php", ".phtml", ".php3", ".php4", ".php5", ".php7", ".phps", ".inc"))
register(Lang("css", block=C_BLOCK, strings=(DQ, SQ)), exts=(".css",))
register(Lang("scss", line=("//",), block=C_BLOCK, strings=(DQ, SQ), line_prev_forbid=":"),
         exts=(".scss", ".sass", ".less", ".styl"))
register(Lang("hcl", line=("#", "//"), block=C_BLOCK, strings=(DQ,)), exts=(".tf", ".tfvars", ".hcl", ".nomad"))
