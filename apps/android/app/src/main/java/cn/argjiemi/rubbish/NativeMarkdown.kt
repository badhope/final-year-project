package cn.argjiemi.rubbish

import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.*
import androidx.compose.ui.text.font.*
import okhttp3.HttpUrl.Companion.toHttpUrl
import org.commonmark.node.*
import org.commonmark.node.Text as MarkdownText
import org.commonmark.parser.Parser

internal data class ReadingBlock(val text: AnnotatedString, val heading: Int = 0)

internal object NativeMarkdown {
    private val parser = Parser.builder().build()
    fun blocks(source: String): List<ReadingBlock> {
        val result = mutableListOf<ReadingBlock>()
        fun render(node: Node, prefix: String = "") {
            when (node) {
                is Document, is BlockQuote, is ListItem -> children(node) { render(it) }
                is BulletList, is OrderedList -> {
                    var number = (node as? OrderedList)?.markerStartNumber ?: 1
                    children(node) { item ->
                        var first = true
                        children(item) { child ->
                            val marker = if (!first) "" else if (node is OrderedList) "${number}. " else "• "
                            render(child, marker)
                            first = false
                        }
                        number++
                    }
                }
                else -> {
                    val text = buildAnnotatedString { append(prefix); appendNode(node) }
                    if (text.isNotBlank()) result += ReadingBlock(text, (node as? Heading)?.level ?: 0)
                }
            }
        }
        render(parser.parse(source))
        return result
    }

    private fun children(node: Node, visit: (Node) -> Unit) {
        var child = node.firstChild
        while (child != null) { visit(child); child = child.next }
    }

    private fun AnnotatedString.Builder.appendNode(node: Node) {
        fun contents() = children(node) { appendNode(it) }
        fun target(url: String) = SITE.toHttpUrl().resolve(url)?.takeIf { it.isHttps && it.username.isEmpty() && it.password.isEmpty() }
        when (node) {
            is MarkdownText -> append(node.literal)
            is SoftLineBreak -> append(" ")
            is HardLineBreak -> append("\n")
            is Code -> withStyle(SpanStyle(fontFamily = FontFamily.Monospace)) { append(node.literal) }
            is FencedCodeBlock -> append(node.literal.trimEnd())
            is IndentedCodeBlock -> append(node.literal.trimEnd())
            is StrongEmphasis -> withStyle(SpanStyle(fontWeight = FontWeight.Bold)) { contents() }
            is Emphasis -> withStyle(SpanStyle(fontStyle = FontStyle.Italic)) { contents() }
            is Link -> {
                val url = target(node.destination)
                if (url == null) contents() else withLink(LinkAnnotation.Url(url.toString())) { contents() }
            }
            is Image -> {
                val url = target(node.destination)
                if (url != null) withLink(LinkAnnotation.Url(url.toString())) {
                    append("查看插图"); if (node.firstChild != null) { append(" · "); contents() }
                } else contents()
            }
            is HtmlInline -> append(node.literal)
            is HtmlBlock -> append(node.literal.trimEnd())
            else -> contents()
        }
    }
}

@Composable
internal fun BlockText(block: ReadingBlock) {
    val style = when (block.heading) {
        1, 2 -> MaterialTheme.typography.headlineSmall
        0 -> MaterialTheme.typography.bodyLarge
        else -> MaterialTheme.typography.titleMedium
    }
    SelectionContainer {
        Text(block.text, modifier = if (block.heading > 0) Modifier.semantics { heading() } else Modifier, style = style)
    }
}
