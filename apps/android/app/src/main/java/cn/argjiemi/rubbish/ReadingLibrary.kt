package cn.argjiemi.rubbish

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlin.math.roundToInt
import kotlinx.coroutines.CancellationException
import org.json.JSONObject

@Composable
internal fun CloudLibrary(api: JournalApi, resource: Long, owner: Long, open: (String) -> Unit) {
    var mode by rememberSaveable(resource, owner) { mutableStateOf("") }
    var selected by rememberSaveable(resource, owner) { mutableStateOf<Long?>(null) }
    var page by rememberSaveable { mutableIntStateOf(1) }
    var refresh by remember { mutableIntStateOf(0) }
    val action = rememberFormAction()
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        OutlinedButton({
            selected = null
            mode = "list"
        }) {
            Text("收藏到云书单")
        }
        TextButton({ mode = "progress" }) { Text("阅读进度") }
    }
    if (mode.isEmpty()) return
    val title = if (mode == "list") "云书单" else "阅读进度"
    AlertDialog(
        onDismissRequest = { if (!action.busy) mode = "" },
        title = { Text(title) },
        confirmButton = { TextButton({ mode = "" }, enabled = !action.busy) { Text("关闭") } },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                if (mode == "list") {
                    val listId = selected
                    if (listId == null) {
                        val result =
                            readResult(page, refresh) {
                                api.jsonOperation(
                                    "reading-lists",
                                    owner,
                                    params = listOf("page" to page.toString(), "page_size" to "12"),
                                )
                            }
                        LoadResult(result, "正在读取你的书单…", { refresh++ }) { lists ->
                            val rows = lists.getJSONArray("data").rows { it }
                            if (rows.isEmpty()) Text("还没有云书单。创建后，可以在网站和手机上打开同一份书单。")
                            for (row in rows) TextButton({ selected = row.getLong("id") }) {
                                Text(row.getString("name"))
                            }
                            PageButtons(page, lists.getJSONObject("meta").getInt("total_pages")) {
                                page = it
                            }
                            TextButton({
                                mode = ""
                                open(siteRoute("POST", "reading-lists"))
                            }) {
                                Text("新建书单")
                            }
                        }
                    } else {
                        val result =
                            readResult(listId, refresh) {
                                api.jsonOperation("reading-lists/$listId", owner)
                            }
                        LoadResult(result, "正在核对收藏状态…", { refresh++ }) { list ->
                            Text(
                                list.getString("name"),
                                style = MaterialTheme.typography.titleMedium,
                            )
                            val included =
                                list
                                    .getJSONArray("items")
                                    .rows { it.getLong("resource_id") }
                                    .contains(resource)
                            Text(if (included) "这篇作品已加入这份书单。" else "这篇作品尚未加入这份书单。")
                            if (list.optBoolean("is_owner"))
                                Button(
                                    {
                                        action.run {
                                            if (included)
                                                api.jsonOperation(
                                                    "reading-lists/$listId/items/$resource",
                                                    owner,
                                                    "DELETE",
                                                )
                                            else
                                                api.jsonOperation(
                                                    "reading-lists/$listId/items",
                                                    owner,
                                                    "POST",
                                                    JSONObject().put("resource_id", resource),
                                                )
                                            refresh++
                                        }
                                    },
                                    enabled = !action.busy,
                                ) {
                                    Text(if (included) "从这份书单移除" else "加入这份书单")
                                }
                            TextButton({ selected = null }, enabled = !action.busy) {
                                Text("选择其他书单")
                            }
                        }
                    }
                } else {
                    val result =
                        readResult(resource, refresh) {
                            try {
                                api.jsonOperation("reader/history/$resource/progress", owner)
                            } catch (e: ServiceError) {
                                if (e.status == 404) JSONObject() else throw e
                            }
                        }
                    LoadResult(result, "正在读取上次进度…", { refresh++ }) { last ->
                        var number by
                            rememberSaveable(resource) {
                                mutableStateOf(last.optInt("page", 1).toString())
                            }
                        var percent by
                            rememberSaveable(resource) {
                                mutableFloatStateOf(
                                    last
                                        .optDouble("progress_percent", 0.0)
                                        .toFloat()
                                        .coerceIn(0f, 100f)
                                )
                            }
                        NativeText("页码", number, !action.busy, number = true) { number = it }
                        Text("已读 ${percent.roundToInt()}%")
                        Slider(
                            value = percent,
                            onValueChange = { percent = it },
                            valueRange = 0f..100f,
                            enabled = !action.busy,
                        )
                        Button(
                            {
                                action.run {
                                    val n =
                                        requireNotNull(number.toIntOrNull()?.takeIf { it > 0 }) {
                                            "页码须为正整数。"
                                        }
                                    api.jsonOperation(
                                        "reader/history/$resource/progress",
                                        owner,
                                        "PUT",
                                        JSONObject()
                                            .put("page", n)
                                            .put("progress_percent", percent.roundToInt()),
                                    )
                                    mode = ""
                                }
                            },
                            enabled = !action.busy,
                        ) {
                            Text("保存进度")
                        }
                    }
                }
                FormError(action.error)
            }
        },
    )
}

@Composable
internal fun RecordPaperView(api: JournalApi, id: Long, owner: Long?) {
    var recorded by rememberSaveable(id, owner) { mutableStateOf(false) }
    LaunchedEffect(id, owner) {
        if (owner != null && !recorded) {
            recorded = true
            try {
                api.jsonOperation("reader/history/$id", owner, "POST")
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                /* History is supplementary; reading can continue offline after a failed update. */
            }
        }
    }
}
