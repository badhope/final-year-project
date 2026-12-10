package cn.argjiemi.rubbish

import android.content.Intent
import android.content.Context
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch

internal fun shareLink(context: Context, title: String, url: String) {
    val send = Intent(Intent.ACTION_SEND).setType("text/plain")
        .putExtra(Intent.EXTRA_SUBJECT, title).putExtra(Intent.EXTRA_TEXT, "$title\n$url")
    context.startActivity(Intent.createChooser(send, "分享链接"))
}

internal fun Exception.actionMessage(): String {
    if (this is ServiceError && status in setOf(400, 403, 409, 422, 428) && reason.isNotBlank() &&
        !reason.matches(Regex("[a-z_]+"))) return reason.take(240)
    return readerMessage()
}

internal class FormAction(private val scope: CoroutineScope) {
    var busy by mutableStateOf(false)
        private set
    var error by mutableStateOf("")
    fun run(onError: (Exception) -> String = { it.actionMessage() }, block: suspend () -> Unit) {
        if (busy) return
        busy = true
        error = ""
        scope.launch {
            try { block() }
            catch (e: CancellationException) { throw e }
            catch (e: Exception) { error = onError(e) }
            finally { busy = false }
        }
    }
}

@Composable
internal fun rememberFormAction(): FormAction {
    val scope = rememberCoroutineScope()
    return remember(scope) { FormAction(scope) }
}

@Composable
internal fun FormError(text: String) {
    if (text.isNotBlank()) Text(text, Modifier.semantics { liveRegion = LiveRegionMode.Polite },
        color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodyMedium)
}

@Composable
internal fun <T> LoadResult(result: ResultState<T>, label: String, retry: () -> Unit,
                            signIn: (() -> Unit)? = null, ready: @Composable (T) -> Unit) {
    when (result) {
        ResultState.Busy -> Loading(label)
        is ResultState.Ready -> ready(result.value)
        is ResultState.Failed -> if (signIn != null && (result.error as? ServiceError)?.signInNeeded == true)
            Notice(result.error.readerMessage(), "登录", signIn)
        else Notice(result.error.actionMessage(), "重试", retry)
    }
}

@Composable
internal fun PageButtons(page: Int, pages: Int, change: (Int) -> Unit) {
    if (pages <= 1) return
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
        TextButton(enabled = page > 1, onClick = { change(page - 1) }) { Text("上一页") }
        Text("$page / $pages", style = MaterialTheme.typography.labelMedium)
        TextButton(enabled = page < pages, onClick = { change(page + 1) }) { Text("下一页") }
    }
}
