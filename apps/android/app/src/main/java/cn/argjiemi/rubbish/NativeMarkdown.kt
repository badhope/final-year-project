package cn.argjiemi.rubbish

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.*
import androidx.compose.ui.text.font.*
import androidx.compose.ui.unit.dp
import okhttp3.HttpUrl.Companion.toHttpUrl
import org.commonmark.ext.gfm.tables.*
import org.commonmark.node.*
import org.commonmark.node.Text as MarkdownText
import org.commonmark.parser.Parser

internal data class ReadingBlock(
    val text: AnnotatedString,
    val heading: Int = 0,
    val numbered: Boolean = false,
    val table: List<List<AnnotatedString>> = emptyList(),
)

internal object NativeMarkdown {
    private val parser =
        Parser.builder()
            .extensions(listOf(TablesExtension.create()))
            .customInlineContentParserFactory(MathParser)
            .build()

    fun blocks(source: String): List<ReadingBlock> {
        val result = mutableListOf<ReadingBlock>()
        fun render(node: Node, prefix: String = "") {
            when (node) {
                is Document,
                is BlockQuote,
                is ListItem -> children(node) { render(it) }
                is TableBlock -> {
                    val rows = mutableListOf<List<AnnotatedString>>()
                    children(node) { part ->
                        children(part) { row ->
                            val cells = mutableListOf<AnnotatedString>()
                            children(row) { cell ->
                                cells += buildAnnotatedString { appendNode(cell) }
                            }
                            rows += cells
                        }
                    }
                    result +=
                        ReadingBlock(
                            AnnotatedString(rows.joinToString("\n") { it.joinToString(" | ") }),
                            table = rows,
                        )
                }
                is BulletList,
                is OrderedList -> {
                    var number = (node as? OrderedList)?.markerStartNumber ?: 1
                    children(node) { item ->
                        var first = true
                        children(item) { child ->
                            val marker =
                                if (!first) "" else if (node is OrderedList) "${number}. " else "• "
                            render(child, marker)
                            first = false
                        }
                        number++
                    }
                }
                else -> {
                    val text = buildAnnotatedString {
                        append(prefix)
                        appendNode(node)
                    }
                    val numbered =
                        node is org.commonmark.node.Paragraph &&
                            generateSequence(node.parent) { it.parent }.none { it is ListItem } &&
                            !text
                                .trimStart()
                                .matches(
                                    Regex("(?is)^(?:摘要|概要|Abstract|关键[词字]|Keywords?)\\s*[:：].*")
                                )
                    if (text.isNotBlank())
                        result += ReadingBlock(text, (node as? Heading)?.level ?: 0, numbered)
                }
            }
        }
        render(parser.parse(source))
        return result
    }

    private fun children(node: Node, visit: (Node) -> Unit) {
        var child = node.firstChild
        while (child != null) {
            visit(child)
            child = child.next
        }
    }

    private fun AnnotatedString.Builder.appendNode(node: Node) {
        fun contents() = children(node) { appendNode(it) }
        fun target(url: String) =
            SITE.toHttpUrl().resolve(url)?.takeIf {
                it.isHttps && it.username.isEmpty() && it.password.isEmpty()
            }
        when (node) {
            is MarkdownText -> append(node.literal)
            is Formula -> {
                pushStringAnnotation(if (node.display) "display-math" else "math", node.latex)
                append(node.latex)
                pop()
            }
            is SoftLineBreak -> append(" ")
            is HardLineBreak -> append("\n")
            is Code ->
                withStyle(SpanStyle(fontFamily = FontFamily.Monospace)) { append(node.literal) }
            is FencedCodeBlock -> append(node.literal.trimEnd())
            is IndentedCodeBlock -> append(node.literal.trimEnd())
            is StrongEmphasis -> withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { contents() }
            is Emphasis -> withStyle(SpanStyle(fontStyle = FontStyle.Italic)) { contents() }
            is Link -> {
                val url = target(node.destination)
                if (url == null) contents()
                else withLink(LinkAnnotation.Url(url.toString())) { contents() }
            }
            is Image -> {
                val url = target(node.destination)
                val start = length
                val internal =
                    url != null &&
                        url.host == "rubbish.argjiemi.cn" &&
                        url.port == 443 &&
                        Regex("/api/catalog/[1-9][0-9]*/img/[1-9][0-9]*").matches(url.encodedPath)
                if (internal) {
                    if (node.firstChild == null) append("插图") else contents()
                    addStringAnnotation("figure", requireNotNull(url).encodedPath, start, length)
                } else if (url != null && url.host == "rubbish.argjiemi.cn" &&
                    url.port == 443 && Regex("/api/media/images/[0-9a-f]{32}\\.(?:png|jpg|jpeg|gif|webp)").matches(url.encodedPath)) {
                    if (node.firstChild == null) append("图片") else contents()
                    addStringAnnotation("media-image", url.encodedPath, start, length)
                } else if (url != null)
                    withLink(LinkAnnotation.Url(url.toString())) {
                        append("查看插图")
                        if (node.firstChild != null) {
                            append(" · ")
                            contents()
                        }
                    }
                else contents()
            }
            is HtmlInline -> append(node.literal)
            is HtmlBlock -> append(node.literal.trimEnd())
            else -> contents()
        }
    }
}

@Composable
internal fun BlockText(block: ReadingBlock, size: Int = 17) {
    val style =
        when (block.heading) {
            1,
            2 -> MaterialTheme.typography.headlineSmall
            0 -> MaterialTheme.typography.bodyLarge
            else -> MaterialTheme.typography.titleMedium
        }
    if (block.heading > 0) {
        Tr(block.text, modifier = Modifier.semantics { heading() }, style = style)
    } else if (block.table.isEmpty()) {
        ArticleText(block.text, size)
    } else
        Column(Modifier.horizontalScroll(rememberScrollState())) {
            for (row in block.table) {
                Row {
                    for (cell in row) Box(Modifier.width(155.dp).padding(5.dp)) {
                        ArticleText(cell, size)
                    }
                }
                HorizontalDivider()
            }
        }
}
