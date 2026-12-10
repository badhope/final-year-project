package cn.argjiemi.rubbish

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp

@Composable
internal fun WorkbenchScreen(api: JournalApi, account: Account?, login: () -> Unit, openSubmission: (Long) -> Unit) {
    if (account == null) {
        Column(Modifier.fillMaxSize().padding(20.dp)) { Notice("登录后查看自己的投稿和审稿任务。", "登录", login) }
        return
    }
    val context = LocalContext.current
    var review by rememberSaveable(account.uid) { mutableStateOf(false) }
    var page by rememberSaveable(account.uid) { mutableIntStateOf(1) }
    var revision by remember { mutableIntStateOf(0) }
    val roles = readResult(account.uid, revision) { api.canReview() }
    val reviewer = (roles as? ResultState.Ready)?.value == true
    val list = if (!review || !reviewer) readResult(page, revision) { api.mySubmissions(page) } else null
    val desk = if (review && reviewer) readResult(account.uid, revision) { api.reviewDesk() } else null
    val listState = key(review, page) { rememberLazyListState() }
    LazyColumn(state = listState, modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(!review || !reviewer, { review = false }, { Text("我的投稿") })
                if (reviewer) FilterChip(review, { review = true }, { Text("审稿任务") })
                Spacer(Modifier.weight(1f))
                TextButton(onClick = { revision++ }) { Text("刷新") }
            }
            if (roles is ResultState.Failed) Notice("暂时无法读取审稿权限。", "重试", { revision++ })
        }
        if (list != null) {
            item { OutlinedButton(onClick = { openBrowser(context, "$SITE/submissions/new") }) { Text("在官网提交新稿") } }
            if (list is ResultState.Ready) {
                val data = list.value
                if (data.items.isEmpty()) item { Notice("还没有投稿记录。") }
                items(data.items, key = { "submission-${it.id}" }) { item ->
                    Column(Modifier.fillMaxWidth().clickable { openSubmission(item.id) }.padding(vertical = 10.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(workflowStatus(item.status), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
                        Text(item.title, style = MaterialTheme.typography.titleMedium)
                        if (item.updated.isNotEmpty()) Text(item.updated, style = MaterialTheme.typography.bodySmall)
                    }
                    HorizontalDivider()
                }
                item { PageButtons(page, data.pages) { page = it } }
            } else item { LoadResult(list, "正在读取投稿…", { revision++ }, login) {} }
        }
        if (desk != null) {
            item { OutlinedButton(onClick = { openBrowser(context, "$SITE/review?tab=assignments") }) { Text("到官网处理审稿") } }
            if (desk is ResultState.Ready) {
                listOf("待审" to desk.value.pending, "已审" to desk.value.completed).forEach { (label, tasks) ->
                    item { Text("$label（${tasks.size}）", Modifier.semantics { heading() }, style = MaterialTheme.typography.titleLarge) }
                    items(tasks, key = { "review-${it.id}" }) { task ->
                        Text(task.title, style = MaterialTheme.typography.titleMedium)
                        Text(listOf(workflowStatus(task.status), task.due).filter(String::isNotBlank).joinToString(" · "),
                            style = MaterialTheme.typography.bodySmall)
                        HorizontalDivider()
                    }
                }
            } else item { LoadResult(desk, "正在读取审稿任务…", { revision++ }, login) {} }
        }
    }
}

@Composable
internal fun SubmissionScreen(api: JournalApi, id: Long, account: Account?, login: () -> Unit) {
    val context = LocalContext.current
    var revision by remember { mutableIntStateOf(0) }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        if (account == null) Notice("登录后查看稿件。", "登录", login)
        else LoadResult(readResult(id, revision) { api.submission(id) }, "正在读取稿件…", { revision++ }, login) { item ->
            Text(workflowStatus(item.status), color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelLarge)
            Text(item.title, Modifier.semantics { heading() }, style = MaterialTheme.typography.headlineSmall)
            if (item.updated.isNotBlank()) Text(item.updated, style = MaterialTheme.typography.bodySmall)
            if (item.abstract.isNotBlank()) {
                Text("摘要", style = MaterialTheme.typography.titleMedium)
                remember(item.abstract) { NativeMarkdown.blocks(item.abstract) }.forEach { BlockText(it) }
            }
            OutlinedButton(onClick = { openBrowser(context, "$SITE/submissions?submission=$id") }) { Text("到官网处理此稿件") }
        }
    }
}
