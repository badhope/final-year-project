package cn.argjiemi.rubbish

import android.app.Application
import android.content.ActivityNotFoundException
import android.content.Context
import android.content.Intent
import androidx.core.net.toUri
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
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
            JournalNavigation(api, model.library, palette) { value -> palette = value; model.library.setPalette(value) }
        }
    }
}
