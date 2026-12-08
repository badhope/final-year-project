package cn.argjiemi.rubbish

import org.commonmark.node.Node
import org.commonmark.renderer.NodeRenderer
import org.commonmark.ext.gfm.tables.TablesExtension
import org.commonmark.node.Image
import org.commonmark.parser.Parser
import org.commonmark.renderer.html.HtmlRenderer

object Manuscript {
    private val extensions = listOf(TablesExtension.create())
    private val parser = Parser.builder().extensions(extensions)
        .customInlineContentParserFactory(MathParser).build()
    private val renderer = HtmlRenderer.builder().extensions(extensions)
        .escapeHtml(true).sanitizeUrls(true)
        .nodeRendererFactory { context ->
            object : NodeRenderer {
                override fun getNodeTypes(): Set<Class<out Node>> = setOf(Formula::class.java)
                override fun render(node: Node) {
                    val math = node as Formula
                    val css = if (math.display) "formula display" else "formula inline"
                    context.writer.tag("span", mapOf("class" to css))
                    context.writer.text(math.latex)
                    context.writer.tag("/span")
                }
            }
        }
        .attributeProviderFactory { _ ->
            org.commonmark.renderer.html.AttributeProvider { node, _, attrs ->
                if (node is Image) {
                    // Numbered images are resolved by the native client for this paper only.
                    if (Regex("""/api/catalog/[0-9]+/img/[0-9]+""").matches(node.destination))
                        attrs["src"] = node.destination
                    else attrs.remove("src")
                    attrs["loading"] = "lazy"
                }
            }
        }.build()

    fun html(markdown: String, night: Boolean): String {
        val body = renderer.render(parser.parse(markdown))
        val theme = if (night) "dark" else "light"
        return """<!doctype html><html lang="zh-CN" data-theme="$theme"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; font-src 'self'; connect-src 'none'; object-src 'none'; frame-src 'none'; base-uri 'none'; form-action 'none'">
<link rel="stylesheet" href="/assets/reader.css"><link rel="stylesheet" href="/assets/math/katex.min.css">
<script defer src="/assets/math/katex.min.js"></script><script defer src="/assets/reader.js"></script>
</head><body><main>$body</main></body></html>"""
    }
}
