package cn.argjiemi.rubbish

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import org.json.JSONObject

@Composable
internal fun ToolLibrary(
    api: JournalApi,
    owner: Long?,
    slug: String?,
    signIn: () -> Unit,
    open: (String) -> Unit,
) {
    var category by rememberSaveable { mutableStateOf("") }
    var entered by rememberSaveable { mutableStateOf("") }
    var query by rememberSaveable { mutableStateOf("") }
    var refresh by remember { mutableIntStateOf(0) }
    val handler = LocalUriHandler.current
    val action = rememberFormAction()
    val data =
        readResult(listOf(owner, slug, category, query), refresh) {
            if (slug == null)
                api.jsonOperation(
                    "toolbox",
                    owner,
                    params =
                        listOf("q" to query, "category" to category).filter {
                            it.second.isNotBlank()
                        },
                )
            else JSONObject(api.operation(listOf("toolbox", slug), owner).body)
        }
    fun detail(value: String) {
        open(siteRoute("GET", "toolbox/{slug}", JSONObject().put("slug", value)))
    }
    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(18.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        if (slug == null)
            item {
                Masthead("工具库", "RUBBISH")
                NativeText("查找工具", entered) { entered = it }
                TextButton({ query = entered.trim() }) { Text("搜索工具") }
            }
        when (data) {
            ResultState.Busy -> item { Loading("正在读取工具库…") }
            is ResultState.Failed -> item { Failure(data.error, signIn) { refresh++ } }
            is ResultState.Ready -> {
                val response = data.value
                if (slug == null) {
                    val categories = response.getJSONArray("categories").rows { it }
                    item {
                        NativeChoice(
                            "分类",
                            category,
                            listOf("" to "全部") +
                                categories.map { it.string("key") to it.string("label") },
                        ) {
                            category = it
                        }
                    }
                    val entries = response.getJSONArray("items").rows { it }
                    if (entries.isEmpty()) item { Notice("没有符合条件的工具。") }
                    items(entries, key = { it.getLong("id") }) { entry ->
                        ListItem(
                            headlineContent = { Text(entry.string("name")) },
                            supportingContent = { Text(entry.string("summary")) },
                            modifier = Modifier.clickable { detail(entry.getString("slug")) },
                        )
                        HorizontalDivider()
                    }
                } else {
                    val entry = response.getJSONObject("item")
                    item {
                        Masthead(entry.getString("name"), "RUBBISH  /  工具库")
                        Text(entry.string("summary"), style = MaterialTheme.typography.bodyLarge)
                        if (entry.string("caveat").isNotBlank())
                            Text(entry.string("caveat"), Modifier.padding(vertical = 8.dp))
                        val url = entry.string("url").toHttpUrlOrNull()
                        if (url != null && url.username.isEmpty() && url.password.isEmpty())
                            Button({ handler.openUri(url.toString()) }) { Text("打开工具网站") }
                        val usedCount = entry.optInt("used_count")
                        if (usedCount > 0) Text("$usedCount 人用过")
                        TextButton(
                            {
                                action.run {
                                    api.jsonOperation(
                                        "toolbox/items/" + entry.getLong("id") + "/used",
                                        owner,
                                        "POST",
                                    )
                                    refresh++
                                }
                            },
                            enabled = !entry.optBoolean("used_by_me") && !action.busy,
                        ) {
                            Text(if (entry.optBoolean("used_by_me")) "已标记用过" else "我用过")
                        }
                        TextButton({
                            if (owner == null) signIn()
                            else
                                open(
                                    siteRoute(
                                        "POST",
                                        "forum/topics",
                                        JSONObject()
                                            .put("toolbox_item_id", entry.getLong("id"))
                                            .put("title", "关于「" + entry.getString("name") + "」"),
                                    )
                                )
                        }) {
                            Text("讨论这项工具")
                        }
                        FormError(action.error)
                    }
                    val related = response.optJSONArray("related")?.rows { it }.orEmpty()
                    if (related.isNotEmpty())
                        item { Text("同类工具", style = MaterialTheme.typography.titleMedium) }
                    items(related, key = { "related-" + it.string("slug") }) { sibling ->
                        ListItem(
                            headlineContent = { Text(sibling.string("name")) },
                            supportingContent = { Text(sibling.string("summary")) },
                            modifier = Modifier.clickable { detail(sibling.getString("slug")) },
                        )
                    }
                    val users = response.optJSONArray("users")?.rows { it }.orEmpty()
                    if (users.isNotEmpty())
                        item { Text("用过的读者", style = MaterialTheme.typography.titleMedium) }
                    items(users, key = { "user-" + it.string("username") }) { user ->
                        TextButton({
                            open(
                                siteRoute(
                                    "GET",
                                    "users/{username}/public",
                                    JSONObject().put("username", user.getString("username")),
                                )
                            )
                        }) {
                            Text(user.string("display_name").ifBlank { user.string("username") })
                        }
                    }
                }
                val threads = response.optJSONArray("discussions")?.rows { it }.orEmpty()
                if (threads.isNotEmpty())
                    item { Text("相关讨论", style = MaterialTheme.typography.titleMedium) }
                items(threads, key = { "thread-" + it.getLong("id") }) { thread ->
                    TextButton({ open("topic/" + thread.getLong("id")) }) {
                        Text(thread.string("title"))
                    }
                }
            }
        }
    }
}
