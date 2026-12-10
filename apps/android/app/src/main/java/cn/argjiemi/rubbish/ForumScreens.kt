package cn.argjiemi.rubbish

import android.widget.Toast
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import kotlinx.coroutines.launch

private val visibleTopics = setOf("published", "approved", "auto_approved")

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun ForumScreen(api: JournalApi, account: Account?, open: (Long) -> Unit, login: () -> Unit) {
    var query by rememberSaveable { mutableStateOf("") }
    var draft by rememberSaveable { mutableStateOf("") }
    var sort by rememberSaveable { mutableStateOf("latest") }
    var page by rememberSaveable { mutableIntStateOf(1) }
    var revision by remember { mutableIntStateOf(0) }
    var composing by rememberSaveable { mutableStateOf(false) }
    val focus = LocalFocusManager.current
    val context = LocalContext.current
    val list = rememberLazyListState()
    val scope = rememberCoroutineScope()
    fun top() { scope.launch { list.scrollToItem(0) } }
    fun search() { focus.clearFocus(); query = draft.trim(); page = 1; revision++; top() }
    val result = readResult(Triple(query, sort, page), revision) { api.topics(query, sort, page) }
    PullToRefreshBox(isRefreshing = revision > 0 && result == ResultState.Busy,
        onRefresh = { revision++ }, modifier = Modifier.fillMaxSize()) {
        LazyColumn(state = list, modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(horizontal = 20.dp, vertical = 14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item { Masthead("论坛", "RUBBISH  /  讨论") }
            item {
                OutlinedTextField(draft, { draft = it.take(80) }, label = { Text("搜索主题") },
                    singleLine = true, modifier = Modifier.fillMaxWidth(),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    keyboardActions = KeyboardActions(onSearch = { search() }),
                    trailingIcon = { TextButton(onClick = { search() }) { Text("搜索") } })
            }
            item {
                Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    listOf("latest" to "最近讨论", "hot" to "热门", "unanswered" to "待回答").forEach { (value, label) ->
                        FilterChip(selected = sort == value, onClick = { sort = value; page = 1; top() }, label = { Text(label) })
                    }
                }
            }
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                    val found = (result as? ResultState.Ready)?.value?.total
                    Text(found?.let { "$it 个主题" }.orEmpty(), style = MaterialTheme.typography.labelMedium)
                    FilledTonalButton(onClick = { composing = true }) { Text("发起讨论") }
                }
            }
            when (result) {
                ResultState.Busy -> item { Loading("正在读取主题…") }
                is ResultState.Failed -> item { Failure(result.error, login) { revision++ } }
                is ResultState.Ready -> {
                    val data = result.value
                    if (data.items.isEmpty()) item { Notice("没有找到主题。") }
                    items(data.items, key = { it.id }) { topic ->
                        Column(Modifier.fillMaxWidth().clickable { focus.clearFocus(); open(topic.id) }.padding(vertical = 10.dp),
                            verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            Text(topic.board.ifEmpty { if (topic.question) "提问" else "讨论" },
                                color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelMedium)
                            Text(topic.title, style = MaterialTheme.typography.titleMedium, maxLines = 3, overflow = TextOverflow.Ellipsis)
                            Text("${topic.author}  ·  ${topic.replies} 条回复", style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        HorizontalDivider()
                    }
                    item { PageButtons(page, data.pages) { page = it; top() } }
                }
            }
        }
    }
    if (composing) MessageEditor(account, newTopic = true, close = { composing = false }) { title, body, question ->
        val created = api.publishTopic(title, body, question, account?.uid)
        composing = false
        revision++
        if (created.status in visibleTopics) open(created.id)
        else Toast.makeText(context, "已提交，主题等待审核。", Toast.LENGTH_LONG).show()
    }
}

@Composable
internal fun TopicScreen(api: JournalApi, id: Long, account: Account?, login: () -> Unit, openPaper: (Long) -> Unit, focus:Long?=null, open:(String)->Unit={}) {
    var revision by remember { mutableIntStateOf(0) }
    val result = readResult(id, revision) { api.topic(id) }
    Column(Modifier.fillMaxSize().padding(horizontal = 20.dp)) {
        LoadResult(result, "正在读取主题…", { revision++ }, login) { topic ->
            TopicThread(api, topic, account, login, openPaper,focus,open)
        }
    }
}

@Composable
private fun TopicThread(api: JournalApi, topic: Topic, account: Account?, login: () -> Unit, openPaper: (Long) -> Unit, focus:Long?, open:(String)->Unit) {
    val context = LocalContext.current
    var revision by remember { mutableIntStateOf(0) }
    var focused by rememberSaveable(topic.id,focus) {mutableStateOf(focus)}
    val result = readResult(focused, revision) { api.replies(topic.id,focus=focused) }
    var replying by rememberSaveable { mutableStateOf(false) }
    var parent by rememberSaveable { mutableStateOf<Long?>(null) }
    val canReply = !topic.locked && topic.status in visibleTopics
    val body = remember(topic.body) { NativeMarkdown.blocks(topic.body) }
    val list = rememberLazyListState()
    val more = rememberFormAction()
    var extra by remember(result) { mutableStateOf(emptyList<ForumReply>()) }
    val first = (result as? ResultState.Ready)?.value
    var cursor by remember(result) { mutableStateOf(first?.next) }
    LaunchedEffect(first,focused) {
        val index=first?.items?.indexOfFirst {it.id==focused} ?: -1
        if(index>=0) list.scrollToItem(3+body.size+(if(topic.hasPassage) 1 else 0)+1+index)
    }
    LazyColumn(state = list, modifier = Modifier.fillMaxSize(), contentPadding = PaddingValues(vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Text(listOf(topic.board, topic.author).filter { it.isNotEmpty() }.joinToString("  ·  "),
                style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
            Text(topic.title, Modifier.semantics { heading() }.padding(top = 6.dp), style = MaterialTheme.typography.headlineSmall)
        }
        if (topic.hasPassage) item {
            Surface(color = MaterialTheme.colorScheme.surfaceContainer, shape = MaterialTheme.shapes.medium) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text("作品引文", style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                    if (topic.quote.isNotBlank()) androidx.compose.foundation.text.selection.SelectionContainer {
                        Text(topic.quote, style = MaterialTheme.typography.bodyLarge)
                    } else Text("请打开关联作品查看原文。", style = MaterialTheme.typography.bodyMedium)
                    topic.paper?.let { paper -> TextButton({open("margins/$paper/${topic.id}")}) {Text("在原文里读")} }
                }
            }
        }
        items(body) { BlockText(it) }
        item {
            Row(Modifier.horizontalScroll(rememberScrollState())) {
                TextButton({open("space/community/"+topic.id)}) {Text("主题操作")}
                if (topic.status in visibleTopics) TextButton(onClick = { shareLink(context, topic.title, "$SITE/forum/${topic.id}") }) { Text("分享主题") }
                topic.paper?.let { paper -> TextButton(onClick = { openPaper(paper) }) { Text("查看关联作品") } }
            }
            HorizontalDivider()
        }
        item {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                Text(if (topic.question) "回答与回复" else "回复", style = MaterialTheme.typography.titleLarge)
                if (canReply) Button(onClick = { parent = null; replying = true }) { Text("写回复") }
                else if (topic.locked) Text("已锁帖", style = MaterialTheme.typography.labelMedium)
            }
        }
        if (first == null) item { LoadResult(result, "正在读取回复…", { revision++ }, login) {} }
        else {
            if(focused!=null) item {TextButton({focused=null}) { Text("查看全部回复") } }
            val replies = if (topic.question) first.items + extra else extra + first.items
            if (replies.isEmpty()) item { Notice("还没有回复。") }
            val loadNext: () -> Unit = {
                val next = cursor
                if (next != null) more.run {
                    val batch = api.replies(topic.id, next)
                    extra = (if (topic.question) extra + batch.items else batch.items + extra)
                        .filterNot { row -> first.items.any { it.id == row.id } }.distinctBy { it.id }
                    cursor = batch.next
                }
            }
            if (cursor != null && !topic.question) item { TextButton(onClick = loadNext, enabled = !more.busy) { Text("加载更早的回复") } }
            items(replies, key = { "reply-${it.id}" }) { reply ->
                Column(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text(reply.author, style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
                    if (reply.parentExcerpt.isNotBlank()) Text("回复「${reply.parentExcerpt}」",
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    remember(reply.body) { NativeMarkdown.blocks(reply.body) }.forEach { BlockText(it) }
                    if (canReply) TextButton(onClick = { parent = reply.id; replying = true }) { Text("回复这条") }
                }
                HorizontalDivider()
            }
            if (cursor != null && topic.question) item { TextButton(onClick = loadNext, enabled = !more.busy) { Text("加载更多回答") } }
            item { FormError(more.error) }
        }
    }
    if (replying) MessageEditor(account, newTopic = false, close = { replying = false }) { _, text, _ ->
        api.publishReply(topic.id, text, account?.uid, parent)
        replying = false
        revision++
        Toast.makeText(context, "回复已提交", Toast.LENGTH_SHORT).show()
    }
}

@Composable
private fun MessageEditor(account: Account?, newTopic: Boolean, close: () -> Unit,
                          send: suspend (String, String, Boolean) -> Unit) {
    var title by rememberSaveable { mutableStateOf("") }
    var body by rememberSaveable { mutableStateOf("") }
    var question by rememberSaveable { mutableStateOf(false) }
    var discard by rememberSaveable { mutableStateOf(false) }
    val action = rememberFormAction()
    fun leave() {
        if (!action.busy) {
            if (title.isBlank() && body.isBlank()) close() else discard = true
        }
    }
    Dialog(onDismissRequest = ::leave, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize()) {
            Column(Modifier.fillMaxSize().safeDrawingPadding().imePadding().verticalScroll(rememberScrollState()).padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                    TextButton(onClick = ::leave, enabled = !action.busy) { Text("取消") }
                    Text(if (newTopic) "发起讨论" else "写回复", style = MaterialTheme.typography.titleMedium)
                    Button(enabled = !action.busy && body.trim().length >= (if (newTopic) 2 else 1) &&
                        (!newTopic || title.trim().length >= 2), onClick = {
                        action.run(onError = { e ->
                            if (e is java.io.IOException && e !is ServiceError)
                                "未收到发送确认，请先查看论坛再决定是否重发。"
                            else e.actionMessage()
                        }) { send(title, body, question) }
                    }) { Text(if (action.busy) "发送中…" else "发布") }
                }
                Text(account?.let { "署名发布 · ${it.name}" } ?: "将以匿名身份发布",
                    style = MaterialTheme.typography.labelMedium)
                if (newTopic) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        FilterChip(!question, { question = false }, { Text("讨论") }, enabled = !action.busy)
                        FilterChip(question, { question = true }, { Text("提问") }, enabled = !action.busy)
                    }
                    OutlinedTextField(title, { title = it.take(200) }, enabled = !action.busy, singleLine = true,
                        label = { Text("标题") }, modifier = Modifier.fillMaxWidth())
                }
                OutlinedTextField(body, { body = it.take(if (newTopic) 20000 else 10000) }, enabled = !action.busy,
                    minLines = 6, label = { Text(if (newTopic) "讨论内容" else "回复内容") }, modifier = Modifier.fillMaxWidth())
                FormError(action.error)
            }
        }
    }
    if (discard) AlertDialog(onDismissRequest = { discard = false }, title = { Text("放弃这段未发布的文字？") },
        confirmButton = { TextButton(onClick = close) { Text("放弃") } },
        dismissButton = { TextButton(onClick = { discard = false }) { Text("继续编辑") } })
}
