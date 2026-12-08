package cn.argjiemi.rubbish

import android.app.Application
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import androidx.core.net.toUri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.unit.dp
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent { JournalApp() }
    }
}

class ReaderModel(app: Application) : AndroidViewModel(app) {
    val library = LibraryStore(app)
    var api by mutableStateOf<JournalApi?>(null)
        private set
    var startupError by mutableStateOf(false)
        private set
    init { start() }
    fun start() {
        startupError = false
        viewModelScope.launch {
            try { api = withContext(Dispatchers.IO) { JournalApi(SecureStore(getApplication())) } }
            catch (e: CancellationException) { throw e }
            catch (_: Exception) { startupError = true }
        }
    }
}

fun openBrowser(context: Context, url: String) {
    val uri = url.toUri()
    if (uri.scheme != "https" || uri.host.isNullOrEmpty() || uri.userInfo != null) return
    try { context.startActivity(Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)) }
    catch (_: ActivityNotFoundException) { Toast.makeText(context, "设备上没有可打开链接的浏览器", Toast.LENGTH_LONG).show() }
}

@Composable
fun JournalApp(model: ReaderModel = viewModel()) {
    var palette by remember { mutableStateOf(model.library.palette()) }
    JournalTheme(palette) {
        val api = model.api
        if (api == null) {
            Surface(Modifier.fillMaxSize()) {
                Box(Modifier.safeDrawingPadding().padding(24.dp), contentAlignment=Alignment.Center) {
                    if (model.startupError) Notice("无法打开本机的加密账号存储。", "重试", model::start)
                    else Loading("正在打开期刊…")
                }
            }
        } else {
            val account by api.account.collectAsState()
            var tab by rememberSaveable { mutableIntStateOf(0) }
            var article by rememberSaveable { mutableStateOf<Long?>(null) }
            var fullText by rememberSaveable { mutableStateOf(false) }
            var signingIn by rememberSaveable { mutableStateOf(false) }
            var query by rememberSaveable { mutableStateOf("") }
            var section by rememberSaveable { mutableStateOf(Section.All) }
            val catalogScroll = androidx.compose.foundation.lazy.rememberLazyListState()
            val catalog = remember(api, account?.uid) { CatalogState(api) }
            var lastQuery by rememberSaveable { mutableStateOf(query) }
            var lastSection by rememberSaveable { mutableStateOf(section) }
            LaunchedEffect(catalog, query, section) {
                val changed = query != lastQuery || section != lastSection
                lastQuery = query
                lastSection = section
                if (changed) catalogScroll.scrollToItem(0)
                catalog.find(query, section)
            }
            var shelf by remember(account?.uid) { mutableStateOf(account?.let { model.library.load(it.uid) }.orEmpty()) }
            fun back() {
                when { signingIn -> signingIn = false; fullText -> fullText = false
                    article != null -> article = null; else -> tab = 0 }
            }
            BackHandler(signingIn || article != null || tab != 0) { back() }
            val focus = LocalFocusManager.current
            Scaffold(modifier=Modifier.imePadding(), topBar = {
                if (signingIn || article != null) {
                    Surface {
                        Column(Modifier.fillMaxWidth().statusBarsPadding(), horizontalAlignment=Alignment.CenterHorizontally) {
                            Row(Modifier.widthIn(max=760.dp).fillMaxWidth().padding(horizontal=6.dp),
                                verticalAlignment=Alignment.CenterVertically) {
                                IconButton(onClick={ back() }) { Icon(Icons.AutoMirrored.Filled.ArrowBack, "返回") }
                                Text(if (signingIn) "账号登录" else if (fullText) "正文阅读" else "作品详情",
                                    style=MaterialTheme.typography.titleMedium)
                            }
                            HorizontalDivider()
                        }
                    }
                }
            }, bottomBar = {
                if (article == null && !signingIn) NavigationBar(containerColor=MaterialTheme.colorScheme.surface) {
                    listOf("文库", "书架", "我的").forEachIndexed { index, label ->
                        NavigationBarItem(selected=tab == index, onClick={ focus.clearFocus(force=true); tab=index },
                            icon={ Icon(listOf(Icons.Default.Search, Icons.Default.List, Icons.Default.Person)[index], null) },
                            label={ Text(label) })
                    }
                }
            }) { padding ->
                Box(Modifier.fillMaxSize().padding(padding), contentAlignment=Alignment.TopCenter) {
                    Column(Modifier.widthIn(max=760.dp).fillMaxSize()) {
                        val id = article
                        when {
                            signingIn -> LoginScreen(api) { signingIn=false }
                            id != null && fullText -> key(id, account?.uid) { ReaderScreen(api, id, account) { signingIn=true } }
                            id != null -> key(id, account?.uid) {
                                DetailScreen(api, id, account, shelf.any { it.id == id },
                                    onRead={ fullText=true }, onSignIn={ signingIn=true },
                                    onBookmark={ paper ->
                                        val uid = account?.uid
                                        if (uid == null) signingIn = true else {
                                            shelf = if (shelf.any { it.id == id }) shelf.filterNot { it.id == id }
                                            else listOf(Bookmark(id, paper.title, paper.authors.joinToString("、"))) + shelf
                                            model.library.save(uid, shelf)
                                        }
                                    })
                            }
                            tab == 0 -> CatalogScreen(catalog, catalogScroll, query, section,
                                onQuery={ query=it }, onSection={ section=it }, open={ article=it }, signIn={ signingIn=true })
                            tab == 1 -> ShelfScreen(account, shelf, { article=it }, { signingIn=true })
                            else -> key(account?.uid) { AccountScreen(api, account, palette,
                                changePalette={ palette=it; model.library.setPalette(it) }, onSignIn={ signingIn=true }) }
                        }
                    }
                }
            }
        }
    }
}
