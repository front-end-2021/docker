# -*- coding: utf-8 -*-
"""
lang_hash.py - Họ "#"

Ngôn ngữ: Shell, Ruby, Perl, R, YAML, TOML, INI, .properties, .conf, .env, Dockerfile, .gitignore,
Makefile, CMake, PowerShell, Nim, Julia, Elixir, Crystal, CoffeeScript, GraphQL, Tcl, Awk, Nix.

Muốn thêm ngôn ngữ cùng kiểu comment: thêm một dòng register(Lang(...), exts=(...)).
"""
from core import C_BLOCK, DQ, SQ, Lang, S, language_table

LANGUAGES, register = language_table()

register(Lang("shell", line=("#",), line_prev_need=";|&()",
              strings=(S('"', ml=True), S("'", esc=None, ml=True), S("`", ml=True))),
         exts=(".sh", ".bash", ".zsh", ".ksh", ".fish", ".csh", ".tcsh", ".bats", ".command"),
         names=(".bashrc", ".bash_profile", ".bash_aliases", ".zshrc", ".zprofile", ".profile", ".envrc",
                "PKGBUILD", "APKBUILD"))
register(Lang("ruby", line=("#",), block=(("=begin", "=end"),), block_line_start=True,
              strings=(S('"', ml=True), S("'", ml=True), S("`", ml=True))),
         exts=(".rb", ".rake", ".gemspec", ".ru", ".rbw", ".podspec", ".jbuilder"),
         names=("Gemfile", "Rakefile", "Vagrantfile", "Podfile", "Fastfile", "Brewfile", "Guardfile",
                "Capfile", "Dangerfile"))
POD = tuple((s, "=cut") for s in ("=pod", "=head1", "=head2", "=head3", "=head4", "=over", "=item",
                                  "=begin", "=for", "=encoding"))
register(Lang("perl", line=("#",), block=POD, block_line_start=True, line_prev_forbid="$",
              strings=(S('"', ml=True), S("'", ml=True), S("`", ml=True))),
         exts=(".pl", ".pm", ".t", ".psgi", ".cgi"))
register(Lang("r", line=("#",), strings=(S('"', ml=True), S("'", ml=True), S("`", ml=True))), exts=(".r", ".rmd"))
register(Lang("yaml", line=("#",), line_prev_need="", quote_boundary=True,
              strings=(S('"', ml=True), S("'", esc=None, ml=True))),
         exts=(".yaml", ".yml"), names=(".clang-format", ".clang-tidy"))
register(Lang("toml", line=("#",), strings=(S('"""', ml=True), S("'''", esc=None, ml=True), DQ,
                                            S("'", esc=None))),
         exts=(".toml",), names=("Pipfile", "Cargo.lock", "poetry.lock"))
register(Lang("ini", line=(";", "#"), line_start_only=True),
         exts=(".ini", ".cfg", ".inf", ".desktop", ".service", ".timer", ".socket", ".gitconfig", ".reg"),
         names=(".editorconfig", ".gitmodules", ".npmrc", ".pylintrc", ".flake8", ".coveragerc", "setup.cfg",
                "tox.ini", ".gitconfig"))
register(Lang("properties", line=("#", "!"), line_start_only=True), exts=(".properties",))
register(Lang("conf", line=("#",), line_prev_need=";", quote_boundary=True, strings=(DQ, SQ)),
         exts=(".conf", ".nginx"))
register(Lang("dotenv", line=("#",), line_prev_need="", quote_boundary=True, strings=(DQ, SQ)),
         exts=(".env",), patterns=(".env", ".env.*", "requirements*.txt", "constraints*.txt"))
register(Lang("dockerfile", line=("#",), line_start_only=True),
         exts=(".dockerfile",), names=("Dockerfile", "Containerfile"), patterns=("dockerfile.*", "*.dockerfile"))
register(Lang("ignore", line=("#",), line_start_only=True),
         names=(".gitignore", ".dockerignore", ".npmignore", ".prettierignore", ".eslintignore",
                ".gitattributes", ".hgignore", ".helmignore", "CODEOWNERS"))
register(Lang("makefile", line=("#",), line_prev_forbid="\\", strings=(DQ,)),
         exts=(".mk", ".mak", ".make"), names=("Makefile", "makefile", "GNUmakefile"))
register(Lang("cmake", line=("#",), block=(("#[[", "]]"),), strings=(S('"', ml=True),)),
         exts=(".cmake",), names=("CMakeLists.txt",))
register(Lang("powershell", line=("#",), block=(("<#", "#>"),),
              strings=(S('@"', '"@', None, True), S("@'", "'@", None, True), S('"', esc="`", ml=True),
                       S("'", esc=None, ml=True))),
         exts=(".ps1", ".psm1", ".psd1"))
register(Lang("nim", line=("#",), block=(("#[", "]#"),), nested=True,
              strings=(S('"""', esc=None, ml=True), DQ, SQ), char_literal=True),
         exts=(".nim", ".nims", ".nimble"))
register(Lang("julia", line=("#",), block=(("#=", "=#"),), nested=True,
              strings=(S('"""', ml=True), S('"', ml=True), S("`", ml=True), SQ), char_literal=True),
         exts=(".jl",))
register(Lang("elixir", line=("#",), strings=(S('"""', ml=True), S("'''", ml=True), S('"', ml=True),
                                              S("'", ml=True))),
         exts=(".ex", ".exs"))
register(Lang("crystal", line=("#",), strings=(S('"', ml=True), SQ), char_literal=True), exts=(".cr",))
register(Lang("coffeescript", line=("#",), block=(("###", "###"),),
              strings=(S('"""', ml=True), S("'''", ml=True), S('"', ml=True), S("'", ml=True), S("`", ml=True))),
         exts=(".coffee", ".litcoffee"))
register(Lang("graphql", line=("#",), strings=(S('"""', ml=True), DQ)), exts=(".graphql", ".gql"))
register(Lang("tcl", line=("#",), line_prev_need=";", strings=(S('"', ml=True),)), exts=(".tcl", ".tk"))
register(Lang("awk", line=("#",), strings=(DQ,)), exts=(".awk",))
register(Lang("nix", line=("#",), block=C_BLOCK, strings=(S("''", "''", None, True), S('"', ml=True))),
         exts=(".nix",))
