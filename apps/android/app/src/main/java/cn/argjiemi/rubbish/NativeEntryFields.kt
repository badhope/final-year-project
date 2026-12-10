package cn.argjiemi.rubbish

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.*
import androidx.compose.ui.unit.dp
import org.json.JSONArray
import org.json.JSONObject

internal val choiceLabels =
    mapOf(
        "true" to "是",
        "false" to "否",
        "pending" to "待处理",
        "accepted" to "已接受",
        "completed" to "已完成",
        "approve" to "批准",
        "accept" to "通过",
        "reject" to "不通过",
        "decline" to "拒绝",
        "dismiss" to "驳回",
        "public" to "公开",
        "private" to "仅自己",
        "published" to "已发布",
        "draft" to "草稿",
        "all" to "全部",
        "paper" to "论文",
        "book" to "书籍",
        "dataset" to "数据集",
        "tutorial" to "教程",
        "serious" to "实证研究",
        "absurd" to "荒诞写作",
        "academic" to "学术作品",
        "major_revision" to "大改",
        "minor_revision" to "小改",
        "reviewer" to "审稿人",
        "editor" to "编辑",
        "chief_editor" to "主编",
        "asc" to "升序",
        "desc" to "降序",
        "discussion" to "讨论",
        "question" to "提问",
        "member" to "成员",
        "global" to "全站",
        "anonymous" to "匿名",
        "send_to_review" to "送互评",
        "return_for_revision" to "退回修改",
        "desk_reject" to "初审不通过",
        "request_materials" to "补充材料",
        "ok" to "通过",
        "warn" to "提醒",
        "fail" to "未通过",
        "latest" to "最近",
        "hot" to "热门",
        "unanswered" to "待回答",
    )

internal fun choiceLabel(value: String) = choiceLabels[value] ?: value

@Composable
internal fun NativeChoice(
    label: String,
    value: String,
    choices: List<Pair<String, String>>,
    enabled: Boolean = true,
    select: (String) -> Unit,
) {
    var expanded by remember { mutableStateOf(false) }
    Box {
        OutlinedButton({ expanded = true }, enabled = enabled) {
            Text(label + "  ·  " + (choices.firstOrNull { it.first == value }?.second ?: "请选择"))
        }
        DropdownMenu(expanded, { expanded = false }, modifier = Modifier.heightIn(max = 420.dp)) {
            for ((k, title) in choices) DropdownMenuItem(
                text = { Text(title) },
                onClick = {
                    expanded = false
                    select(k)
                },
            )
        }
    }
}

@Composable
internal fun NativeText(
    label: String,
    value: String,
    enabled: Boolean = true,
    lines: Int = 1,
    secret: Boolean = false,
    number: Boolean = false,
    hint: String = "",
    change: (String) -> Unit,
) {
    OutlinedTextField(
        value,
        change,
        Modifier.fillMaxWidth(),
        enabled = enabled,
        label = { Text(label) },
        singleLine = lines == 1,
        minLines = lines,
        maxLines = if (lines == 1) 1 else 12,
        supportingText =
            if (hint.isEmpty()) null
            else {
                { Text(hint) }
            },
        keyboardOptions =
            KeyboardOptions(
                keyboardType =
                    when {
                        secret -> KeyboardType.Password
                        number -> KeyboardType.Decimal
                        else -> KeyboardType.Text
                    }
            ),
        visualTransformation =
            if (secret) PasswordVisualTransformation() else VisualTransformation.None,
    )
}

@Composable
internal fun NativeFields(
    schema: JSONObject,
    values: JSONObject,
    enabled: Boolean,
    change: (JSONObject) -> Unit,
) {
    schema.fields().forEach { field ->
        val name = field.getString("key")
        key(name) {
            NativeField(field, siteLabel(name), values.opt(name), enabled) {
                change(values.withValue(name, it))
            }
        }
    }
}

private fun plainValue(v: Any?) = if (v == null || v == JSONObject.NULL) "" else v.toString()

private fun updatedArray(array: JSONArray, index: Int, item: Any?, remove: Boolean = false) =
    JSONArray().apply {
        for (i in 0 until array.length()) if (i != index) put(array.opt(i))
        else if (!remove) put(item ?: JSONObject.NULL)
    }

@Composable
internal fun NativeField(
    schema: JSONObject,
    label: String,
    current: Any?,
    enabled: Boolean,
    change: (Any?) -> Unit,
) {
    val type = schema.string("type")
    val fieldKey = schema.string("key")
    val caption = if (schema.optBoolean("required")) "$label *" else label
    val value = plainValue(current)
    val enums = schema.optJSONArray("enum")
    if (enums != null) {
        val choices =
            (0 until enums.length()).map {
                enums.get(it).toString() to choiceLabel(enums.get(it).toString())
            }
        NativeChoice(
            caption,
            value,
            if (schema.optBoolean("required")) choices else listOf("" to "默认") + choices,
            enabled,
        ) { v ->
            change(if (v.isEmpty()) null else if (type == "integer") v.toLongOrNull() else v)
        }
    } else
        when (type) {
            "boolean" ->
                NativeChoice(
                    caption,
                    value,
                    listOf("" to "默认", "true" to "是", "false" to "否"),
                    enabled,
                ) {
                    change(it.takeIf(String::isNotEmpty)?.toBooleanStrict())
                }
            "array" -> {
                val array = current as? JSONArray ?: JSONArray()
                val itemSchema = schema.optJSONObject("items") ?: JSONObject().put("type", "string")
                Text("$caption（${array.length()}）", style = MaterialTheme.typography.labelLarge)
                for (i in 0 until array.length()) key(i) {
                    Column(
                        Modifier.fillMaxWidth().padding(start = 10.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        NativeField(itemSchema, "$label ${i+1}", array.opt(i), enabled) {
                            change(updatedArray(array, i, it))
                        }
                        TextButton(
                            onClick = { change(updatedArray(array, i, null, true)) },
                            enabled = enabled,
                        ) {
                            Text("移除此项")
                        }
                    }
                }
                TextButton(
                    onClick = {
                        change(
                            JSONArray(array.toString())
                                .put(
                                    if (itemSchema.string("type") == "object") JSONObject() else ""
                                )
                        )
                    },
                    enabled = enabled && array.length() < schema.optInt("maxItems", Int.MAX_VALUE),
                ) {
                    Text("添加$label")
                }
            }
            "object" -> {
                val obj = current as? JSONObject ?: JSONObject()
                var expanded by rememberSaveable {
                    mutableStateOf(schema.optBoolean("required") || obj.length() > 0)
                }
                TextButton(onClick = { expanded = !expanded }) {
                    Text(if (expanded) "收起$caption" else "填写$caption")
                }
                if (expanded)
                    Column(
                        Modifier.padding(start = 12.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        NativeFields(schema, obj, enabled, change)
                        val extra = schema.optJSONObject("values")
                        if (extra != null) MapFields(extra, obj, enabled, change)
                    }
            }
            "any" -> {
                val kind =
                    when (current) {
                        is JSONObject -> "object"
                        is JSONArray -> "array"
                        is Number -> "number"
                        is Boolean -> "boolean"
                        else -> "string"
                    }
                var selected by remember(current?.javaClass?.name) { mutableStateOf(kind) }
                NativeChoice(
                    caption,
                    selected,
                    listOf(
                        "string" to "文字",
                        "number" to "数字",
                        "boolean" to "是或否",
                        "array" to "列表",
                        "object" to "多项资料",
                    ),
                    enabled,
                ) {
                    selected = it
                    change(
                        when (it) {
                            "object" -> JSONObject()
                            "array" -> JSONArray()
                            "boolean" -> false
                            "number" -> 0
                            else -> ""
                        }
                    )
                }
                val actual = JSONObject().put("type", selected)
                if (selected == "array") actual.put("items", JSONObject().put("type", "any"))
                if (selected == "object") actual.put("values", JSONObject().put("type", "any"))
                NativeField(actual, label, current, enabled, change)
            }
            else -> {
                val numeric = type in setOf("integer", "number")
                val long =
                    fieldKey in
                        setOf(
                            "note",
                            "body",
                            "content",
                            "abstract",
                            "description",
                            "editor_note",
                            "reason",
                            "message",
                            "response",
                            "bio",
                            "comments_to_author",
                            "comments_to_editor",
                        )
                val hint =
                    when (schema.string("format")) {
                        "date-time" -> "例如 2026-12-10T12:00:00+08:00"
                        "date" -> "年-月-日"
                        "uri" -> "完整网址"
                        else ->
                            schema
                                .opt("default")
                                ?.let { "默认值  ${choiceLabel(it.toString())}" }
                                .orEmpty()
                    }
                NativeText(
                    caption,
                    value,
                    enabled,
                    if (long) 3 else 1,
                    isSecretField(fieldKey),
                    numeric,
                    hint,
                ) { v ->
                    change(
                        when (type) {
                            "integer" -> v.toLongOrNull() ?: v
                            "number" -> v.toDoubleOrNull()?.takeIf(Double::isFinite) ?: v
                            else -> v
                        }
                    )
                }
            }
        }
}

@Composable
private fun MapFields(
    item: JSONObject,
    value: JSONObject,
    enabled: Boolean,
    change: (JSONObject) -> Unit,
) {
    var newKey by remember { mutableStateOf("") }
    value.keys().asSequence().toList().forEach { k ->
        key(k) {
            NativeField(item, siteLabel(k), value.opt(k), enabled) {
                change(JSONObject(value.toString()).put(k, it ?: ""))
            }
            TextButton({ change(value.withValue(k, null)) }, enabled = enabled) {
                Text("移除" + siteLabel(k))
            }
        }
    }
    NativeText("项目名称", newKey, enabled) { newKey = it }
    TextButton(
        {
            change(JSONObject(value.toString()).put(newKey.trim(), ""))
            newKey = ""
        },
        enabled = enabled && newKey.isNotBlank() && !value.has(newKey.trim()),
    ) {
        Text("加入项目")
    }
}
