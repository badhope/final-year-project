package cn.argjiemi.rubbish

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.automirrored.filled.List
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.UriHandler
import androidx.compose.ui.unit.dp
import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

private enum class JournalTab(val label: String) { Library("文库"), Forum("论坛"), Shelf("书架"), Account("我的") }

internal fun nativeLink(address: String): String? {
    val url = address.toHttpUrlOrNull() ?: return null
    if (!url.isHttps || url.host != "rubbish.argjiemi.cn" || url.port != 443 || url.username.isNotEmpty() ||
        url.password.isNotEmpty() || url.query != null || url.fragment != null) return null
    val parts = url.pathSegments
    if (parts.size == 1) return when (parts.first()) {
        "forum" -> "forum"
        "privacy" -> "agreement"
        "workbench" -> "workbench"
        else -> null
    }
    val id = parts.getOrNull(1)?.toLongOrNull()?.takeIf { it > 0 } ?: return null
    if (parts.size != 2) return null
    return when (parts.first()) { "catalog" -> "paper/$id"; "forum" -> "topic/$id"; else -> null }
}

@Composable
private fun ForumIcon() {
    val ink = LocalContentColor.current
    Canvas(Modifier.size(24.dp)) {
        val w = size.width
        val outline = Path().apply {
            moveTo(w * .13f,w * .17f); lineTo(w * .87f,w * .17f); lineTo(w * .87f,w * .69f)
            lineTo(w * .4f,w * .69f); lineTo(w * .19f,w * .88f); lineTo(w * .19f,w * .69f)
            lineTo(w * .13f,w * .69f); close()
        }
        drawPath(outline, ink, style = Stroke(2.dp.toPx()))
    }
}

private fun screenTitle(page: String) = when (page.substringBefore('/')) {
    "login" -> "账号登录"
    "register" -> "注册期刊账号"
    "recover" -> "找回密码"
    "agreement" -> "隐私政策及用户协议"
    "forum" -> "论坛"
    "topic" -> "主题讨论"
    "workbench" -> "投稿与审稿工作台"
    "submission" -> "稿件进度"
    "reader" -> "正文阅读"
    else -> "作品详情"
}

@Composable
internal fun JournalNavigation(api: JournalApi, library: LibraryStore, palette: String, changePalette: (String) -> Unit) {
    val account by api.account.collectAsState()
    var tab by rememberSaveable { mutableStateOf(JournalTab.Library) }
    var stack by rememberSaveable { mutableStateOf<List<String>>(arrayListOf()) }
    var loginOwner by rememberSaveable { mutableStateOf<Long?>(null) }
    val screen = stack.lastOrNull()
    val holder = key(account?.uid) { rememberSaveableStateHolder() }
    val focus = LocalFocusManager.current
    val context = LocalContext.current

    fun open(page: String) {
        focus.clearFocus()
        if (page == "login") loginOwner = account?.uid
        val old = stack.indexOf(page)
        if (old < 0) stack = ArrayList(stack + page)
        else {
            stack.drop(old + 1).forEach(holder::removeState)
            stack = ArrayList(stack.take(old + 1))
        }
    }
    fun back() {
        val top = stack.lastOrNull()
        if (top == null) tab = JournalTab.Library
        else { holder.removeState(top); stack = ArrayList(stack.dropLast(1)) }
    }
    BackHandler(screen != null || tab != JournalTab.Library) { back() }
    // Switching account replaces the private screen state, including the login form's coroutine.
    LaunchedEffect(account?.uid, screen) {
        if (stack.lastOrNull() == "login" && account != null && account?.uid != loginOwner) back()
    }

    var query by rememberSaveable { mutableStateOf("") }
    var section by rememberSaveable { mutableStateOf(Section.All) }
    val catalog = remember(api, account?.uid) { CatalogState(api) }
    val catalogScroll = key(query, section) { rememberLazyListState() }
    LaunchedEffect(catalog, query, section) { catalog.find(query, section) }
    var shelf by remember(account?.uid) { mutableStateOf(account?.let { library.load(it.uid) }.orEmpty()) }
    val openLink by rememberUpdatedState<(String) -> Unit> { url ->
        nativeLink(url)?.let(::open) ?: openBrowser(context, url)
    }
    val handler = remember { object : UriHandler { override fun openUri(uri: String) = openLink(uri) } }
    val login = { open("login") }
    val paper: (Long) -> Unit = { open("paper/$it") }
    val topic: (Long) -> Unit = { open("topic/$it") }

    // Recreate the visible shell when the account changes so its subcompositions discard the old session.
    key(account?.uid) {
        CompositionLocalProvider(LocalUriHandler provides handler) {
            Scaffold(modifier = Modifier.imePadding(), topBar = {
                if (screen != null) Surface {
                    Column(Modifier.fillMaxWidth().statusBarsPadding(), horizontalAlignment = Alignment.CenterHorizontally) {
                        Row(Modifier.widthIn(max = 760.dp).fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            IconButton(onClick = ::back) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "返回") }
                            Text(screenTitle(screen), style = MaterialTheme.typography.titleMedium)
                        }
                        HorizontalDivider()
                    }
                }
            }, bottomBar = {
                if (screen == null) NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                    JournalTab.entries.forEach { item ->
                        NavigationBarItem(selected = tab == item, onClick = { focus.clearFocus(); tab = item },
                            icon = { when (item) {
                                JournalTab.Library -> Icon(Icons.Default.Search, null)
                                JournalTab.Forum -> ForumIcon()
                                JournalTab.Shelf -> Icon(Icons.AutoMirrored.Filled.List, null)
                                JournalTab.Account -> Icon(Icons.Default.Person, null)
                            } }, label = { Text(item.label) })
                    }
                }
            }) { padding ->
                Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.TopCenter) {
                    Column(Modifier.widthIn(max = 760.dp).fillMaxSize()) {
                        holder.SaveableStateProvider(screen ?: "tab/${tab.name}") {
                            val id = screen?.substringAfter('/', "")?.toLongOrNull()
                            when (screen?.substringBefore('/')) {
                                "login" -> LoginScreen(api, { open("register") }, { open("recover") }) {
                                    if (stack.lastOrNull() == "login") back()
                                }
                                "register" -> RegisterScreen(api, ::back)
                                "recover" -> RecoveryScreen(api, ::back)
                                "agreement" -> AgreementScreen(api)
                                "workbench" -> WorkbenchScreen(api, account, login) { open("submission/$it") }
                                "submission" -> SubmissionScreen(api, requireNotNull(id), account, login)
                                "topic" -> TopicScreen(api, requireNotNull(id), account, login, paper)
                                "forum" -> ForumScreen(api, account, topic, login)
                                "reader" -> ReaderScreen(api, requireNotNull(id), account, login)
                                "paper" -> DetailScreen(api, requireNotNull(id), account, shelf.any { it.id == id },
                                    onRead = { open("reader/$id") }, onSignIn = login, onBookmark = { item ->
                                        val uid = account?.uid
                                        if (uid == null) login() else {
                                            shelf = if (shelf.any { it.id == item.id }) shelf.filterNot { it.id == item.id }
                                            else listOf(Bookmark(item.id, item.title, item.authors.joinToString("、"))) + shelf
                                            library.save(uid, shelf)
                                        }
                                    })
                                else -> when (tab) {
                                    JournalTab.Library -> CatalogScreen(catalog, catalogScroll, query, section,
                                        { query = it }, { section = it }, paper, login)
                                    JournalTab.Forum -> ForumScreen(api, account, topic, login)
                                    JournalTab.Shelf -> ShelfScreen(account, shelf, paper, login)
                                    JournalTab.Account -> AccountScreen(api, account, palette, changePalette, login,
                                        { open("workbench") }, { open("agreement") })
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
