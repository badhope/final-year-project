package cn.argjiemi.rubbish

import android.content.ContentResolver
import android.net.Uri
import android.provider.OpenableColumns
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.*
import androidx.compose.runtime.*
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.RequestBody
import okio.BufferedSink
import org.json.JSONArray
import org.json.JSONObject

internal fun serviceReason(raw: String): String {
    val detail = runCatching { JSONObject(raw).opt("detail") }.getOrNull()
    return when (detail) {
        is String -> detail
        is JSONObject -> detail.string("message").ifEmpty { detail.string("code") }
        is JSONArray -> detail.optJSONObject(0)?.string("msg").orEmpty()
        else -> ""
    }.take(400)
}

internal data class PickedDocument(
    val uri: Uri,
    val name: String,
    val size: Long?,
    val mime: String,
) {
    companion object {
        fun from(resolver: ContentResolver, uri: Uri): PickedDocument {
            require(uri.scheme == ContentResolver.SCHEME_CONTENT) { "请选择系统文件管理器中的文件。" }
            val columns = arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE)
            var name = "document"
            var size: Long? = null
            resolver.query(uri, columns, null, null, null)?.use {
                if (it.moveToFirst()) {
                    val label = it.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    val bytes = it.getColumnIndex(OpenableColumns.SIZE)
                    if (label >= 0 && !it.isNull(label)) name = it.getString(label)
                    if (bytes >= 0 && !it.isNull(bytes))
                        size = it.getLong(bytes).takeIf { n -> n >= 0 }
                }
            }
            name =
                name
                    .substringAfterLast('/')
                    .substringAfterLast('\\')
                    .filterNot { it.isISOControl() }
                    .take(220)
            return PickedDocument(
                uri,
                name.ifBlank { "document" },
                size,
                resolver.getType(uri) ?: "application/octet-stream",
            )
        }
    }

    fun body(resolver: ContentResolver, limit: Long): RequestBody {
        require(limit > 0 && (size == null || size <= limit)) { "文件超过本站的大小上限。" }
        return object : RequestBody() {
            override fun contentType() = mime.toMediaTypeOrNull()

            override fun contentLength() = size ?: -1L

            override fun isOneShot() = true

            override fun writeTo(sink: BufferedSink) {
                val input = resolver.openInputStream(uri) ?: throw IOException("无法读取所选文件，请重新选择。")
                input.use {
                    val buf = ByteArray(32768)
                    var total = 0L
                    while (true) {
                        val count = it.read(buf)
                        if (count < 0) break
                        total += count
                        if (total > limit) throw IOException("文件超过本站的大小上限。")
                        sink.write(buf, 0, count)
                    }
                }
            }
        }
    }
}

@Composable
internal fun DocumentPicker(
    label: String,
    picked: PickedDocument?,
    enabled: Boolean = true,
    change: (PickedDocument?) -> Unit,
) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val action = rememberFormAction()
    val currentChange by rememberUpdatedState(change)
    val launcher =
        rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
            if (uri != null)
                action.run {
                    val doc =
                        withContext(Dispatchers.IO) {
                            runCatching {
                                context.contentResolver.takePersistableUriPermission(
                                    uri,
                                    android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION,
                                )
                            }
                            PickedDocument.from(context.contentResolver, uri)
                        }
                    currentChange(doc)
                }
        }
    OutlinedButton(
        enabled = enabled && !action.busy,
        onClick = { launcher.launch(arrayOf("*/*")) },
    ) {
        Text(picked?.name ?: label)
    }
    if (picked != null) TextButton(enabled = enabled, onClick = { change(null) }) { Text("移除所选文件") }
    FormError(action.error)
}

internal suspend fun JournalApi.jsonOperation(
    path: String,
    owner: Long?,
    method: String = "GET",
    data: JSONObject? = null,
    params: List<Pair<String, String>> = emptyList(),
): JSONObject {
    val body =
        if (method == "GET" || method == "DELETE" && data == null) null
        else jsonRequest(data ?: JSONObject())
    val result = operation(path.split('/'), owner, method, params, body).body
    return if (result.isBlank()) JSONObject() else JSONObject(result)
}

internal fun jsonRequest(value: Any): RequestBody =
    with(okhttp3.RequestBody.Companion) {
        value.toString().toRequestBody("application/json; charset=utf-8".toMediaTypeOrNull())
    }

internal fun JSONObject.setText(key: String, value: String) {
    if (value.isNotBlank()) put(key, value.trim())
}

internal suspend fun JournalApi.uploadDocument(
    path: String,
    owner: Long,
    resolver: ContentResolver,
    document: PickedDocument,
    limit: Long,
    method: String = "POST",
    note: String = "",
): JSONObject {
    val form =
        okhttp3.MultipartBody.Builder()
            .setType(okhttp3.MultipartBody.FORM)
            .addFormDataPart("file", document.name, document.body(resolver, limit))
    if (note.isNotBlank()) form.addFormDataPart("note", note.trim())
    val result = operation(path.split('/'), owner, method, body = form.build()).body
    return if (result.isBlank()) JSONObject() else JSONObject(result)
}
