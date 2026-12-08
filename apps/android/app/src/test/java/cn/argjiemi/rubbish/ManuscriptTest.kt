package cn.argjiemi.rubbish

import org.junit.Assert.*
import org.junit.Test

class ManuscriptTest {
    @Test fun rendersHeadingsTablesAndNumberedFigures() {
        val text = "# 小节\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n![图](/api/catalog/7/img/1)"
        val html=Manuscript.html(text, false)
        assertTrue("<h1>小节</h1>" in html)
        assertTrue("<table>" in html)
        assertTrue("src=\"/api/catalog/7/img/1\"" in html)
    }
    @Test fun keepsMathAndCodeDistinct() {
        val tick=96.toChar()
        val text="公式 ${'$'}A_i+B_j${'$'} 以及 $tick${'$'}plain${'$'}$tick。\n\n\\[x < y\\]"
        val html=Manuscript.html(text, true)
        assertTrue("<span class=\"formula inline\">A_i+B_j</span>" in html)
        assertTrue("<code>${'$'}plain${'$'}</code>" in html)
        assertTrue("<span class=\"formula display\">x &lt; y</span>" in html)
        assertTrue("data-theme=\"dark\"" in html)
    }
    @Test fun mathInLinkDestinationsStaysInsideTheLink() {
        val html = Manuscript.html("[source](https://example.org/\$file\$)", false)
        assertFalse("<span class=\"formula" in html)
        assertTrue("https://example.org/" in html)
    }

    @Test fun embeddedMarkupIsTextAndExternalFiguresAreNotFetched() {
        val html=Manuscript.html("<iframe>example</iframe>\n\n![外图](https://example.org/image.png)", false)
        assertFalse("<iframe>" in html)
        assertTrue("&lt;iframe&gt;" in html)
        assertFalse("src=\"https://example.org" in html)
        assertTrue("alt=\"外图\"" in html)
    }
}
