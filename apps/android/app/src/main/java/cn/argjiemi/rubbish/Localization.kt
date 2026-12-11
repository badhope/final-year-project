package cn.argjiemi.rubbish

import android.content.Context
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.TextUnit
import org.json.JSONObject
import java.util.Locale

/** The same curated Chinese → English layer the website uses. */
object I18n {
    @Volatile
    private var language = "zh"
    private var dictionary: Map<String, String> = emptyMap()

    val isEnglish: Boolean get() = language == "en"
    val tag: String get() = language

    fun init(context: Context) {
        val prefs = context.getSharedPreferences("reading", Context.MODE_PRIVATE)
        val saved = prefs.getString("language", null)
        language = when {
            saved == "en" || saved == "zh" -> saved
            Locale.getDefault().language == "en" -> "en"
            else -> "zh"
        }
        dictionary = runCatching {
            val raw = context.assets.open("i18n-en.json").bufferedReader().use { it.readText() }
            val json = JSONObject(raw)
            val app = JSONObject(
                context.assets.open("i18n-app.json").bufferedReader().use { it.readText() }
            )
            buildMap {
                for (source in listOf(json, app)) {
                    val keys = source.keys()
                    while (keys.hasNext()) {
                        val key = keys.next()
                        put(normalize(key), source.optString(key))
                    }
                }
            }
        }.getOrElse { emptyMap() }
    }

    fun set(value: String) {
        if (value == language) return
        language = if (value == "en") "en" else "zh"
    }

    fun persist(context: Context, value: String) {
        set(value)
        context.getSharedPreferences("reading", Context.MODE_PRIVATE).edit()
            .putString("language", language).apply()
    }

    private fun normalize(value: String) = value.trim().replace(Regex("\\s+"), " ")

    fun translate(source: String, lang: String = language): String {
        if (lang != "en" || source.isBlank()) return source
        dictionary[normalize(source)]?.let { return it }
        return patterns(source)
    }

    private fun patterns(source: String): String {
        var out = source
        fun replace(pattern: String, replacement: (MatchResult) -> String) {
            out = Regex(pattern).replace(out, replacement)
        }
        replace("^约\\s*(\\d+)\\s*分钟$") { "${it.groupValues[1]} min read" }
        replace("^(\\d+)\\s*条页边讨论$") { "${it.groupValues[1]} margin threads" }
        replace("^(\\d+)\\s*回复$") { "${it.groupValues[1]} replies" }
        replace("^(\\d+)\\s*条回复$") { "${it.groupValues[1]} replies" }
        replace("^(\\d+)\\s*个主题$") { "${it.groupValues[1]} topics" }
        replace("^(\\d+)\\s*人用过$") { "${it.groupValues[1]} people used this" }
        replace("^等级\\s*(\\d+)$") { "Level ${it.groupValues[1]}" }
        replace("^已发表\\s*(\\d+)\\s*篇$") { "${it.groupValues[1]} published" }
        replace("^(\\d+)\\s*秒后可重发$") { "Resend in ${it.groupValues[1]}s" }
        replace("^第\\s*(\\d+)\\s*页$") { "Page ${it.groupValues[1]}" }
        replace("^(\\d+)\\s*分钟前$") { "${it.groupValues[1]} min ago" }
        replace("^(\\d+)\\s*小时前$") { "${it.groupValues[1]} hr ago" }
        replace("^(\\d+)\\s*天前$") { "${it.groupValues[1]} days ago" }
        replace("^刚刚$") { "Just now" }
        replace("^(\\d+)\\s*条未读$") { "${it.groupValues[1]} unread" }
        replace("^(\\d+)\\s*个话题$") { "${it.groupValues[1]} topics" }
        replace("^(\\d+)\\s*个合集$") { "${it.groupValues[1]} collections" }
        replace("^(\\d+)\\s*个标签$") { "${it.groupValues[1]} tags" }
        replace("^(\\d+)\\s*条评论$") { "${it.groupValues[1]} comments" }
        replace("^共\\s*(\\d+)\\s*篇作品$") { "${it.groupValues[1]} works" }
        replace("^(\\d+)\\s*篇作品$") { "${it.groupValues[1]} works" }
        replace("^(\\d+)\\s*关注者$") { "${it.groupValues[1]} followers" }
        replace("^(\\d+)\\s*条投稿记录$") { "${it.groupValues[1]} submissions" }
        replace("^(\\d+)\\s*条回应$") { "${it.groupValues[1]} replies" }
        replace("^(\\d+)\\s*阅读$") { "${it.groupValues[1]} reads" }
        replace("^(\\d+)\\s*关注$") { "${it.groupValues[1]} followers" }
        replace("^共\\s*(\\d+)\\s*条$") { "${it.groupValues[1]} items" }
        replace("^共\\s*(\\d+)\\s*人$") { "${it.groupValues[1]} people" }
        replace("^(\\d+)\\s*年\\s*(\\d{1,2})\\s*月\\s*(\\d{1,2})\\s*日$") {
            val months = listOf("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
            val m = it.groupValues[2].toIntOrNull()?.coerceIn(1, 12) ?: 1
            "${months[m - 1]} ${it.groupValues[3].toIntOrNull() ?: 1}, ${it.groupValues[1]}"
        }
        replace("^(\\d{1,2})\\s*月\\s*(\\d{1,2})\\s*日$") {
            val months = listOf("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
            val m = it.groupValues[1].toIntOrNull()?.coerceIn(1, 12) ?: 1
            "${months[m - 1]} ${it.groupValues[2].toIntOrNull() ?: 1}"
        }
        replace("^(\\d{4})\\s*年\\s*(\\d{1,2})\\s*月$") {
            val months = listOf("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
            val m = it.groupValues[2].toIntOrNull()?.coerceIn(1, 12) ?: 1
            "${months[m - 1]} ${it.groupValues[1]}"
        }
        return out
    }
}

val LocalLanguage = staticCompositionLocalOf { "zh" }

/** Drop-in replacement for Material 3 Text that translates interface copy only. */
@Composable
fun Tr(
    text: String,
    modifier: Modifier = Modifier,
    color: Color = Color.Unspecified,
    fontSize: TextUnit = TextUnit.Unspecified,
    fontStyle: FontStyle? = null,
    fontWeight: FontWeight? = null,
    fontFamily: FontFamily? = null,
    letterSpacing: TextUnit = TextUnit.Unspecified,
    textDecoration: TextDecoration? = null,
    textAlign: TextAlign? = null,
    lineHeight: TextUnit = TextUnit.Unspecified,
    overflow: TextOverflow = TextOverflow.Clip,
    softWrap: Boolean = true,
    maxLines: Int = Int.MAX_VALUE,
    minLines: Int = 1,
    onTextLayout: (TextLayoutResult) -> Unit = {},
    style: TextStyle = LocalTextStyle.current,
) {
    Text(
        text = I18n.translate(text, LocalLanguage.current), modifier = modifier, color = color, fontSize = fontSize,
        fontStyle = fontStyle, fontWeight = fontWeight, fontFamily = fontFamily,
        letterSpacing = letterSpacing, textDecoration = textDecoration, textAlign = textAlign,
        lineHeight = lineHeight, overflow = overflow, softWrap = softWrap, maxLines = maxLines,
        minLines = minLines, onTextLayout = onTextLayout, style = style,
    )
}

@Composable
fun Tr(
    text: AnnotatedString,
    modifier: Modifier = Modifier,
    color: Color = Color.Unspecified,
    fontSize: TextUnit = TextUnit.Unspecified,
    fontStyle: FontStyle? = null,
    fontWeight: FontWeight? = null,
    fontFamily: FontFamily? = null,
    letterSpacing: TextUnit = TextUnit.Unspecified,
    textDecoration: TextDecoration? = null,
    textAlign: TextAlign? = null,
    lineHeight: TextUnit = TextUnit.Unspecified,
    overflow: TextOverflow = TextOverflow.Clip,
    softWrap: Boolean = true,
    maxLines: Int = Int.MAX_VALUE,
    minLines: Int = 1,
    onTextLayout: (TextLayoutResult) -> Unit = {},
    style: TextStyle = LocalTextStyle.current,
) {
    // Author-written annotated content is never machine-translated.
    Text(
        text = text, modifier = modifier, color = color, fontSize = fontSize,
        fontStyle = fontStyle, fontWeight = fontWeight, fontFamily = fontFamily,
        letterSpacing = letterSpacing, textDecoration = textDecoration, textAlign = textAlign,
        lineHeight = lineHeight, overflow = overflow, softWrap = softWrap, maxLines = maxLines,
        minLines = minLines, onTextLayout = onTextLayout, style = style,
    )
}
