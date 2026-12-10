package cn.argjiemi.rubbish

import android.annotation.SuppressLint
import android.webkit.*
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import java.io.ByteArrayInputStream
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private const val READER = "reader.invalid"

@Composable
fun ReaderScreen(api: JournalApi, id: Long, account: Account?, signIn: () -> Unit) {
    val context = LocalContext.current
    val night = isSystemInDarkTheme()
    var revision by remember { mutableIntStateOf(0) }
    val source = readResult(id, revision) { api.manuscript(id) }
    Column(Modifier.fillMaxSize()) {
        when (source) {
            ResultState.Busy -> Box(Modifier.padding(horizontal=20.dp)) { Loading("正在获取正文…") }
            is ResultState.Failed -> Column(Modifier.padding(horizontal=20.dp)) {
                Failure(source.error, signIn) { revision++ }
                TextButton(onClick={ openBrowser(context, "$SITE/catalog/$id") }) { Text("在官网查看作品") }
            }
            is ResultState.Ready -> {
                val html = readResult(source.value, night) {
                    withContext(Dispatchers.Default) { Manuscript.html(source.value, night) }
                }
                when (html) {
                    is ResultState.Ready -> RichDocument(html.value, id, account?.uid, api)
                    ResultState.Busy -> Box(Modifier.padding(horizontal=20.dp)) { Loading("正在排版…") }
                    is ResultState.Failed -> Notice("暂时无法排版这篇作品。", "在官网阅读") { openBrowser(context, "$SITE/catalog/$id") }
                }
            }
        }
    }
}

@SuppressLint("SetJavaScriptEnabled")
@Composable
private fun RichDocument(html: String, id: Long, uid: Long?, api: JournalApi) {
    val fontScale = LocalDensity.current.fontScale
    val links by rememberUpdatedState(LocalUriHandler.current)
    var scrollY by rememberSaveable(id) { mutableIntStateOf(0) }
    key(html) {
        AndroidView(modifier=Modifier.fillMaxSize().clipToBounds(), factory={ ctx ->
            WebView(ctx).apply {
                settings.apply {
                    // Only the two bundled scripts can execute. Manuscript HTML is escaped.
                    javaScriptEnabled=true
                    allowFileAccess=false; allowContentAccess=false
                    domStorageEnabled=false; cacheMode=WebSettings.LOAD_NO_CACHE
                    mixedContentMode=WebSettings.MIXED_CONTENT_NEVER_ALLOW
                    setSupportMultipleWindows(false)
                    textZoom=(100 * fontScale).toInt()
                }
                val savedY=scrollY
                webViewClient=object : WebViewClient() {
                    override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                        val url = request.url
                        if (!request.isForMainFrame || !request.hasGesture()) return true
                        if (url.host != READER) {
                            if (url.scheme == "https") links.openUri(url.toString())
                        } else if (url.path == "/" && url.fragment != null) {
                            return false
                        } else if (url.path?.startsWith("/catalog/") == true || url.path?.startsWith("/forum/") == true) {
                            links.openUri(url.buildUpon().encodedAuthority("rubbish.argjiemi.cn").build().toString())
                        }
                        return true
                    }
                    override fun shouldInterceptRequest(view: WebView, req: WebResourceRequest): WebResourceResponse {
                        fun blank() = WebResourceResponse("text/plain", "UTF-8", 404, "Not Found",
                            emptyMap(), ByteArrayInputStream(ByteArray(0)))
                        val uri=req.url
                        if (uri.scheme != "https" || uri.host != READER || req.method != "GET") return blank()
                        val path=uri.encodedPath.orEmpty()
                        if (path.startsWith("/api/catalog/$id/img/")) {
                            val res = try { api.image(id, path.removePrefix("/api/catalog/$id/img/"), uid) }
                                catch (_: java.io.IOException) { null }
                            val body=res?.body
                            if (body == null) { res?.close(); return blank() }
                            return WebResourceResponse(body.contentType()?.toString()?.substringBefore(';'), null, body.byteStream())
                        }
                        if (!assetPath.matches(path)) return blank()
                        val mime = when { path.endsWith(".css") -> "text/css"; path.endsWith(".js") -> "application/javascript"
                            else -> "font/woff2" }
                        return try { WebResourceResponse(mime, null, ctx.assets.open(path.removePrefix("/assets/"))) }
                        catch (_: java.io.IOException) { blank() }
                    }
                    override fun onPageFinished(view: WebView, url: String) {
                        view.post { view.scrollTo(0, savedY) }
                    }
                }
                setOnScrollChangeListener { _, _, y, _, _ -> scrollY=y }
                loadDataWithBaseURL("https://$READER/", html, "text/html", "UTF-8", null)
            }
        }, onRelease={ it.stopLoading(); it.destroy() }, update={ it.settings.textZoom=(100 * fontScale).toInt() })
    }
}

private val assetPath = Regex("""/assets/(?:reader\.(?:css|js)|math/katex\.min\.(?:css|js)|math/fonts/[a-zA-Z0-9_-]+\.woff2)""")
