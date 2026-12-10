package cn.argjiemi.rubbish

import androidx.compose.ui.text.LinkAnnotation
import org.junit.Assert.*
import org.junit.Test

class ManuscriptTest {
    @Test
    fun headingsTablesAndInternalFiguresUseNativeBlocks() {
        val blocks =
            NativeMarkdown.blocks(
                "# 小节\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n![实验图](/api/catalog/7/img/1)"
            )
        assertEquals(1, blocks[0].heading)
        assertFalse(blocks[0].numbered)
        assertEquals(listOf("1", "2"), blocks[1].table.last().map { it.text })
        val figure = blocks.last().text
        assertEquals(
            "/api/catalog/7/img/1",
            figure.getStringAnnotations("figure", 0, figure.length).single().item,
        )
        assertTrue(figure.getLinkAnnotations(0, figure.length).isEmpty())
    }

    @Test
    fun inlineAndDisplayMathAreSeparateFromCodeAndLinks() {
        val tick = 96.toChar()
        val blocks =
            NativeMarkdown.blocks(
                "公式 \$A_i+B_j\$ 以及 $tick\$plain\$$tick。\n\n\\[x < y\\]\n\n[source](https://example.org/\$file\$)"
            )
        val inline = blocks.first().text
        assertEquals("A_i+B_j", inline.getStringAnnotations("math", 0, inline.length).single().item)
        val display = blocks[1].text
        assertEquals(
            "x < y",
            display.getStringAnnotations("display-math", 0, display.length).single().item,
        )
        val link = blocks.last().text
        assertEquals(
            "https://example.org/\$file\$",
            (link.getLinkAnnotations(0, link.length).single().item as LinkAnnotation.Url).url,
        )
        assertTrue(link.getStringAnnotations("math", 0, link.length).isEmpty())
    }

    @Test
    fun markupIsInertAndOnlyExplicitExternalFigureLinksLeaveTheApp() {
        val blocks =
            NativeMarkdown.blocks(
                "<iframe>example</iframe>\n\n![外图](https://example.org/image.png)"
            )
        assertTrue(blocks.first().text.text.contains("<iframe>"))
        val image = blocks.last().text
        assertTrue(image.getStringAnnotations("figure", 0, image.length).isEmpty())
        assertEquals(
            "https://example.org/image.png",
            (image.getLinkAnnotations(0, image.length).single().item as LinkAnnotation.Url).url,
        )
    }

    @Test
    fun summaryAndListsAreExcludedFromNumbering() {
        val blocks = NativeMarkdown.blocks("摘要：背景。\n\n正文段落。\n\n- 列表条目")
        assertEquals(listOf(false, true, false), blocks.map { it.numbered })
    }
}
