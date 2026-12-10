package cn.argjiemi.rubbish

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

internal fun passageSelection(paragraph: String, selected: String): JSONObject {
    val text = paragraph.replace(Regex("(?U)\\s+"), " ").trim()
    val quote = selected.replace(Regex("(?U)\\s+"), " ").trim()
    require(quote.isNotEmpty() && quote.codePointCount(0, quote.length) <= 600) {
        "引文须为原段落中连续的 1 至 600 个字。"
    }
    val start = text.indexOf(quote)
    require(start >= 0) { "请从所选段落引用连续的原文。" }
    val end = start + quote.length
    val before = text.substring(0, start)
    val after = text.substring(end)
    return JSONObject()
        .put("quote", quote)
        .put(
            "prefix",
            before.substring(
                before.offsetByCodePoints(
                    before.length,
                    -minOf(48, before.codePointCount(0, before.length)),
                )
            ),
        )
        .put(
            "suffix",
            after.substring(
                0,
                after.offsetByCodePoints(0, minOf(48, after.codePointCount(0, after.length))),
            ),
        )
}

private fun quotePrefix(text: String): String =
    text.substring(0, text.offsetByCodePoints(0, minOf(600, text.codePointCount(0, text.length))))

@Composable
internal fun PaperMargins(
    api: JournalApi,
    id: Long,
    focus: Long?,
    account: Account?,
    signIn: () -> Unit,
    open: (String) -> Unit,
) {
    val owner = account?.uid
    var refresh by remember { mutableIntStateOf(0) }
    val paper = readResult(id, refresh) { api.paper(id) }
    LoadResult(paper, "正在打开作品…", { refresh++ }, signIn) { item ->
        if (item.section != Section.Essays.label) {
            Notice("这篇作品的讨论收录在作品记录中。", "打开作品", { open("paper/$id") })
        } else {
            var page by rememberSaveable(id) { mutableIntStateOf(1) }
            var composing by rememberSaveable(id) { mutableStateOf(false) }
            val topics =
                readResult(page, refresh) {
                    val raw =
                        api.jsonOperation(
                            "forum/topics",
                            owner,
                            params =
                                listOf(
                                    "paper_id" to id.toString(),
                                    "page_size" to "20",
                                    "page" to page.toString(),
                                    "sort" to "latest",
                                ),
                        )
                    NativePage.from(raw, Topic::from)
                }
            val quoted =
                if (focus == null) null
                else
                    readResult(focus, refresh) { api.topic(focus).also { require(it.paper == id) } }
            fun thread(topic: Topic) {
                open("topic/" + topic.id)
            }
            LazyColumn(
                Modifier.fillMaxSize(),
                contentPadding = PaddingValues(18.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                item {
                    Text(item.title, style = MaterialTheme.typography.headlineSmall)
                    Button({ if (account == null) signIn() else composing = true }) {
                        Text("在页边提问")
                    }
                }
                if (quoted != null)
                    item {
                        LoadResult(quoted, "正在定位讨论…", { refresh++ }, signIn) { topic ->
                            Text(topic.title, style = MaterialTheme.typography.titleMedium)
                            if (topic.quote.isNotBlank()) {
                                val para =
                                    readResult(id, refresh) {
                                        val raw = api.manuscript(id)
                                        withContext(Dispatchers.Default) {
                                            NativeMarkdown.blocks(raw).filter { it.numbered }
                                        }
                                    }
                                LoadResult(para, "正在定位引文…", { refresh++ }, signIn) { blocks ->
                                    val i =
                                        matchQuotedParagraph(
                                            blocks,
                                            topic.quote,
                                            topic.prefix,
                                            topic.suffix,
                                        )
                                    if (i == null) Text("引文的位置可能已变更。")
                                    else {
                                        BlockText(blocks[i])
                                        TextButton({
                                            open(
                                                "reader/$id/${i+1}.${passageFingerprint(blocks[i].text.text)}"
                                            )
                                        }) {
                                            Text("在完整正文中阅读")
                                        }
                                    }
                                }
                            }
                            TextButton({ thread(topic) }) { Text("打开这条讨论") }
                        }
                        HorizontalDivider()
                    }
                when (topics) {
                    ResultState.Busy -> item { Loading("正在读取页边讨论…") }
                    is ResultState.Failed -> item { Failure(topics.error, signIn) { refresh++ } }
                    is ResultState.Ready -> {
                        if (topics.value.items.isEmpty()) item { Text("这篇作品还没有页边讨论。") }
                        items(topics.value.items, key = Topic::id) { topic ->
                            TextButton({ thread(topic) }) { Text(topic.title) }
                            if (topic.quote.isNotBlank())
                                Text(
                                    topic.quote,
                                    maxLines = 3,
                                    style = MaterialTheme.typography.bodyMedium,
                                )
                            HorizontalDivider()
                        }
                        item { PageButtons(page, topics.value.pages) { page = it } }
                    }
                }
            }
            if (composing && owner != null)
                MarginForm(api, id, owner, { composing = false }) { topic ->
                    composing = false
                    refresh++
                    thread(topic)
                }
        }
    }
}

internal fun matchQuotedParagraph(
    blocks: List<ReadingBlock>,
    quote: String,
    prefix: String,
    suffix: String,
): Int? {
    if (quote.isBlank()) return null
    var best: Int? = null
    var weight = -1
    for ((i, block) in blocks.withIndex()) {
        val text = block.text.text.replace(Regex("(?U)\\s+"), " ").trim()
        var pos = text.indexOf(quote)
        while (pos >= 0) {
            val left = text.substring(maxOf(0, pos - prefix.length), pos)
            val end = pos + quote.length
            val right = text.substring(end, minOf(text.length, end + suffix.length))
            val score = left.commonSuffixWith(prefix).length + right.commonPrefixWith(suffix).length
            if (score > weight) {
                best = i
                weight = score
            }
            pos = text.indexOf(quote, pos + 1)
        }
    }
    return best
}

@Composable
private fun MarginForm(
    api: JournalApi,
    id: Long,
    owner: Long,
    close: () -> Unit,
    published: (Topic) -> Unit,
) {
    val action = rememberFormAction()
    var title by rememberSaveable { mutableStateOf("") }
    var body by rememberSaveable { mutableStateOf("") }
    var quote by rememberSaveable { mutableStateOf("") }
    var quoting by rememberSaveable { mutableStateOf(false) }
    var paragraph by rememberSaveable { mutableIntStateOf(0) }
    var uncertain by rememberSaveable { mutableStateOf(false) }
    var refresh by remember { mutableIntStateOf(0) }
    val choices =
        if (quoting)
            readResult(id, refresh) {
                val raw = api.manuscript(id)
                withContext(Dispatchers.Default) {
                    NativeMarkdown.blocks(raw).filter { it.numbered }.map { it.text.text }
                }
            }
        else null
    val source = (choices as? ResultState.Ready)?.value?.getOrNull(paragraph)
    AlertDialog(
        onDismissRequest = { if (!action.busy) close() },
        title = { Text("在页边提问") },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                NativeText("问题标题", title, !action.busy) { title = it }
                NativeText("问题说明", body, !action.busy, 3) { body = it }
                Tick("引用一段原文", quoting, !action.busy) { quoting = it }
                if (choices != null)
                    LoadResult(choices, "正在读取可引用的正文…", { refresh++ }) { rows ->
                        if (rows.isEmpty()) Text("此文没有可引用的文字段落。")
                        else {
                            PageButtons(paragraph + 1, rows.size) {
                                paragraph = it - 1
                                quote = ""
                            }
                            Text(source.orEmpty())
                            OutlinedButton(
                                { quote = quotePrefix(source.orEmpty()) },
                                enabled = !action.busy,
                            ) {
                                Text("引用当前段落")
                            }
                            NativeText("引用的原文", quote, !action.busy, 3) { quote = it }
                        }
                    }
                FormError(action.error)
                if (uncertain) Text("提交结果尚未确认。请先返回这篇作品的讨论列表核对。")
            }
        },
        confirmButton = {
            TextButton(
                {
                    action.run {
                        val passage =
                            if (quoting) passageSelection(requireNotNull(source), quote) else null
                        require(
                            title.trim().length >= 2 && (passage != null || body.trim().length >= 2)
                        ) {
                            "请填写至少两个字的标题，无引文时还需填写问题说明。"
                        }
                        val data =
                            JSONObject()
                                .put("title", title.trim())
                                .put("body", body.trim())
                                .put("paper_id", id)
                                .put("board_slug", "records")
                                .put("passage", passage)
                        try {
                            val created =
                                try {
                                    api.jsonOperation("forum/topics", owner, "POST", data)
                                } catch (e: ServiceError) {
                                    if (e.status !in setOf(404, 409)) throw e
                                    data.remove("board_slug")
                                    api.jsonOperation("forum/topics", owner, "POST", data)
                                }
                            published(Topic.from(created))
                        } catch (e: CancellationException) {
                            throw e
                        } catch (e: Exception) {
                            if (e !is ServiceError || e.status >= 500) uncertain = true
                            throw e
                        }
                    }
                },
                enabled = !action.busy && !uncertain,
            ) {
                Text("发表问题")
            }
        },
        dismissButton = { TextButton(close, enabled = !action.busy) { Text("返回讨论列表") } },
    )
}
