# -*- coding: utf-8 -*-
"""
lang_markup.py - Họ "<!-- -->"

Ngôn ngữ: HTML, XML, SVG, Vue/Svelte (chỉ phần HTML), JSP, Razor, các template engine...

Muốn thêm ngôn ngữ cùng kiểu comment: thêm một dòng register(Lang(...), exts=(...)).
"""
from core import Lang, S, language_table

LANGUAGES, register = language_table()

register(Lang("html", block=(("<!--", "-->"),), strings=(S("<![CDATA[", "]]>", None, True),),
              keep_prefix=("<!--[if", "<!--<![endif]", "<!--#")),
         exts=(".html", ".htm", ".xhtml", ".xml", ".svg", ".xsl", ".xslt", ".xsd", ".wsdl", ".plist", ".xaml",
               ".csproj", ".vbproj", ".fsproj", ".vcxproj", ".props", ".targets", ".resx", ".storyboard", ".xib",
               ".pom", ".vue", ".svelte", ".jsp", ".aspx", ".cshtml", ".razor", ".hbs", ".handlebars",
               ".mustache", ".ejs", ".twig", ".jinja", ".j2", ".njk", ".kml", ".gpx", ".rss", ".atom"),
         names=("pom.xml", "web.config", "app.config"))
