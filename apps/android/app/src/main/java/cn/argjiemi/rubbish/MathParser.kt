package cn.argjiemi.rubbish

import org.commonmark.node.CustomNode
import org.commonmark.parser.beta.InlineContentParser
import org.commonmark.parser.beta.InlineContentParserFactory
import org.commonmark.parser.beta.ParsedInline

class Formula(val latex: String, val display: Boolean) : CustomNode()

// Handle math as inline Markdown nodes. Code spans and link destinations keep their own parser.
object MathParser : InlineContentParserFactory {
    override fun getTriggerCharacters() = setOf('$', '\\')

    override fun create() = InlineContentParser { state ->
        val scanner = state.scanner()
        val close = when {
            scanner.next("$$") -> "$$"
            scanner.next('$') -> "$"
            scanner.next("\\[") -> "\\]"
            scanner.next("\\(") -> "\\)"
            else -> return@InlineContentParser ParsedInline.none()
        }
        val display = close == "$$" || close == "\\]"
        if (!display && scanner.peek().isWhitespace()) return@InlineContentParser ParsedInline.none()
        val source = StringBuilder()
        while (scanner.hasNext() && source.length < 16384) {
            val c = scanner.peek()
            if (scanner.next(close)) {
                if (source.isEmpty() || (!display && source.last().isWhitespace()) ||
                    (close == "$" && scanner.peek().isDigit())) return@InlineContentParser ParsedInline.none()
                return@InlineContentParser ParsedInline.of(Formula(source.toString(), display), scanner.position())
            }
            if (c == '\n' && !display) break
            source.append(c)
            scanner.next()
            if (c == '\\' && scanner.hasNext()) {
                source.append(scanner.peek())
                scanner.next()
            }
        }
        ParsedInline.none()
    }
}
