package cn.argjiemi.rubbish

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull
import org.json.JSONObject

private const val OFFICIAL_SLUG = "rubbish-android"

private fun installedVersion(context: Context): String? =
    runCatching {
        context.packageManager.getPackageInfo(context.packageName, 0).versionName
    }.getOrNull()

private fun versionParts(value: String?): List<Int> =
    value.orEmpty().trim().removePrefix("v").split('.', '-', '+')
        .mapNotNull { it.toIntOrNull() }

private fun compareVersion(a: String?, b: String?): Int {
    val left = versionParts(a)
    val right = versionParts(b)
    if (right.isEmpty()) return 0
    for (i in 0 until maxOf(left.size, right.size)) {
        val x = left.getOrElse(i) { 0 }
        val y = right.getOrElse(i) { 0 }
        if (x != y) return x.compareTo(y)
    }
    return 0
}

private fun remoteVersion(url: String): String? =
    Regex("(\\d+(?:\\.\\d+){1,3})\\.apk", RegexOption.IGNORE_CASE)
        .find(url)?.groupValues?.get(1)

private fun openApk(context: Context, url: String) {
    val uri = url.toHttpUrlOrNull() ?: return
    if (!uri.isHttps || uri.username.isNotEmpty() || uri.password.isNotEmpty()) return
    openBrowser(context, uri.toString())
}

@Composable
private fun OfficialMark() {
    Row(
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        Icon(
            Icons.Default.CheckCircle, null,
            tint = MaterialTheme.colorScheme.primary,
            modifier = Modifier.size(15.dp),
        )
        Tr("官方客户端", style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.primary)
    }
}

@Composable
private fun OfficialClientCard(
    entry: JSONObject,
    installed: String?,
    onOpen: () -> Unit,
) {
    val context = LocalContext.current
    val remote = remoteVersion(entry.string("url"))
    val upToDate = installed != null && compareVersion(installed, remote) >= 0
    val tint = MaterialTheme.colorScheme.primaryContainer
    val ink = MaterialTheme.colorScheme.onPrimaryContainer
    Surface(color = tint, shape = RoundedCornerShape(22.dp)) {
        Column(
            Modifier.fillMaxWidth().padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(9.dp),
        ) {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                OfficialMark()
                Spacer(Modifier.weight(1f))
                Tr("ANDROID", style = MaterialTheme.typography.labelSmall,
                    color = MaterialTheme.colorScheme.primary)
            }
            Tr(entry.string("name"), style = MaterialTheme.typography.headlineSmall,
                fontWeight = FontWeight.Bold, color = ink)
            Tr(entry.string("summary"), style = MaterialTheme.typography.bodyMedium,
                color = ink.copy(alpha = .82f))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically) {
                Tr(
                    buildString {
                        append(if (remote != null) "版本 $remote" else "官方安装包")
                        if (installed != null) append("  ·  已安装 $installed")
                    },
                    style = MaterialTheme.typography.labelMedium,
                    color = ink.copy(alpha = .72f),
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { openApk(context, entry.string("url")) }) {
                    Tr(
                        when {
                            upToDate -> "重新下载"
                            installed == null -> "下载安装"
                            else -> "下载更新"
                        }
                    )
                }
                TextButton(onClick = onOpen) { Tr("查看详情") }
            }
        }
    }
}

@Composable
private fun OfficialInstallPanel(entry: JSONObject) {
    val context = LocalContext.current
    val installed = remember { installedVersion(context) }
    val remote = remoteVersion(entry.string("url"))
    val upToDate = installed != null && compareVersion(installed, remote) >= 0
    Surface(
        color = MaterialTheme.colorScheme.primaryContainer,
        shape = RoundedCornerShape(18.dp),
        modifier = Modifier.fillMaxWidth(),
    ) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            OfficialMark()
            Tr(
                if (installed != null) "当前已安装 $installed" else "尚未安装官方客户端",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
            )
            Tr(
                if (remote != null) "最新版本 $remote · Android 8.0 及以上" else "Android 8.0 及以上",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            if (entry.string("caveat").isNotBlank())
                Tr(entry.string("caveat"), style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = { openApk(context, entry.string("url")) }) {
                    Tr(
                        when {
                            upToDate -> "重新下载安装包"
                            installed == null -> "下载安装"
                            else -> "下载更新"
                        }
                    )
                }
                if (upToDate) Tr("已是最新版本", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.align(Alignment.CenterVertically))
            }
        }
    }
}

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
    val context = LocalContext.current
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
                TextButton({ query = entered.trim() }) { Tr("搜索工具") }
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
                    val official = entries.firstOrNull {
                        it.optString("slug") == OFFICIAL_SLUG || it.optString("category") == "client"
                    }
                    if (official != null) item {
                        OfficialClientCard(official, installedVersion(context)) { detail(OFFICIAL_SLUG) }
                    }
                    val rest = entries.filterNot { it.optString("slug") == OFFICIAL_SLUG }
                    if (rest.isEmpty() && official == null) item { Notice("没有符合条件的工具。") }
                    items(rest, key = { it.getLong("id") }) { entry ->
                        ListItem(
                            headlineContent = { Tr(entry.string("name")) },
                            supportingContent = { Tr(entry.string("summary")) },
                            modifier = Modifier.clickable { detail(entry.getString("slug")) },
                        )
                        HorizontalDivider()
                    }
                } else {
                    val entry = response.getJSONObject("item")
                    val official = entry.optString("slug") == OFFICIAL_SLUG
                    item {
                        if (official) {
                            OfficialInstallPanel(entry)
                            Spacer(Modifier.height(4.dp))
                        }
                        Masthead(entry.getString("name"), "RUBBISH  /  工具库")
                        Tr(entry.string("summary"), style = MaterialTheme.typography.bodyLarge)
                        if (entry.string("caveat").isNotBlank())
                            Tr(entry.string("caveat"), Modifier.padding(vertical = 8.dp))
                        if (!official) {
                            val url = entry.string("url").toHttpUrlOrNull()
                            if (url != null && url.username.isEmpty() && url.password.isEmpty())
                                Button({ handler.openUri(url.toString()) }) { Tr("打开工具网站") }
                        }
                        val usedCount = entry.optInt("used_count")
                        if (usedCount > 0) Tr("$usedCount 人用过")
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
                            Tr(if (entry.optBoolean("used_by_me")) "已标记用过" else "我用过")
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
                            Tr("讨论这项工具")
                        }
                        FormError(action.error)
                    }
                    val related = response.optJSONArray("related")?.rows { it }.orEmpty()
                    if (related.isNotEmpty())
                        item { Tr("同类工具", style = MaterialTheme.typography.titleMedium) }
                    items(related, key = { "related-" + it.string("slug") }) { sibling ->
                        ListItem(
                            headlineContent = { Tr(sibling.string("name")) },
                            supportingContent = { Tr(sibling.string("summary")) },
                            modifier = Modifier.clickable { detail(sibling.getString("slug")) },
                        )
                    }
                    val users = response.optJSONArray("users")?.rows { it }.orEmpty()
                    if (users.isNotEmpty())
                        item { Tr("用过的读者", style = MaterialTheme.typography.titleMedium) }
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
                            Tr(user.string("display_name").ifBlank { user.string("username") })
                        }
                    }
                }
                val threads = response.optJSONArray("discussions")?.rows { it }.orEmpty()
                if (threads.isNotEmpty())
                    item { Tr("相关讨论", style = MaterialTheme.typography.titleMedium) }
                items(threads, key = { "thread-" + it.getLong("id") }) { thread ->
                    TextButton({ open("topic/" + thread.getLong("id")) }) {
                        Tr(thread.string("title"))
                    }
                }
            }
        }
    }
}
