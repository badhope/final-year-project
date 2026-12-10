package cn.argjiemi.rubbish

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import kotlin.math.roundToInt
import org.json.JSONObject

internal data class Criterion(val key: String, val label: String, val weight: Int)

internal val rubrics =
    mapOf(
        "academic" to
            listOf(
                Criterion("question", "主题与问题", 20),
                Criterion("argument", "结构与逻辑", 25),
                Criterion("method", "材料与写法", 20),
                Criterion("evidence", "表达与完成度", 20),
                Criterion("integrity", "规范与诚信", 15),
            ),
        "absurd" to
            listOf(
                Criterion("absurdity", "荒诞度", 20),
                Criterion("concept", "荒诞设定与原创", 20),
                Criterion("coherence", "内部自洽", 15),
                Criterion("execution", "一本正经的执行", 20),
                Criterion("material", "材料与梗的可核查", 15),
                Criterion("voice", "文风与节奏", 10),
            ),
    )
private val recommendations =
    listOf("accept" to "接受", "minor_revision" to "小改", "major_revision" to "大改", "reject" to "拒稿")

internal fun reviewPayload(draft: JSONObject): JSONObject {
    val track = draft.getString("track")
    val criteria = requireNotNull(rubrics[track]) { "请选择评审标准。" }
    val inputs = draft.optJSONObject("dimensions") ?: JSONObject()
    val dimensions = JSONObject()
    val scores =
        criteria.map { criterion ->
            val item = inputs.optJSONObject(criterion.key) ?: JSONObject()
            val score = item.opt("score")?.toString()?.toIntOrNull()
            require(score != null && score in 0..100) { "请为「${criterion.label}」填写 0 至 100 的整数。" }
            dimensions.put(
                criterion.key,
                JSONObject().put("score", score).apply {
                    for (key in listOf("reason", "evidence", "suggestion")) setText(
                        key,
                        item.string(key),
                    )
                },
            )
            score
        }
    val weighted =
        (criteria.indices.sumOf { criteria[it].weight * scores[it] } / 10.0).roundToInt() / 10.0
    val complete = scores.all { it >= 50 }
    val total =
        when {
            track == "academic" && dimensions.getJSONObject("integrity").getInt("score") == 0 -> 0.0
            complete && scores.any { it < 60 } -> minOf(weighted, 79.0)
            else -> weighted
        }
    val grade =
        when {
            !complete -> "NA"
            total >= 95 -> "T1+"
            total >= 90 -> "T1"
            total >= 80 -> "Q1"
            total >= 70 -> "Q2"
            total >= 60 -> "Q3"
            total >= 50 -> "Q4"
            else -> "R"
        }
    val rec = draft.string("recommendation")
    require(recommendations.any { it.first == rec }) { "请选择评审建议。" }
    val special = draft.optBoolean("special_issue")
    val reason = draft.string("special_issue_reason").trim()
    require(!special || reason.length in 10..500) { "特别篇理由需填写 10 至 500 字。" }
    return JSONObject()
        .put("recommendation", rec)
        .put(
            "scores",
            JSONObject()
                .put("rubric_version", "5.1")
                .put("track", track)
                .put("dimensions", dimensions)
                .put("score", total)
                .put("grade", grade),
        )
        .put("is_anonymous", draft.optBoolean("is_anonymous", true))
        .put("special_issue", special)
        .apply {
            for (key in listOf("comments_to_author", "comments_to_editor")) {
                require(draft.string(key).length <= 20000) { "评审意见超过字数上限。" }
                setText(key, draft.string(key))
            }
            if (special) put("special_issue_reason", reason)
        }
}

internal class ReviewState : TaskState() {
    var assignment by mutableStateOf<JSONObject?>(null)
    var manuscript by mutableStateOf<JSONObject?>(null)
    var initialized = false
    var notice by mutableStateOf("")
    var confirm by mutableStateOf("")
    var uncertain by mutableStateOf(false)
    var pendingAttachment: PickedDocument? = null
    var attachmentCountBefore = 0
}

internal val reviewFiles =
    FilePolicy(
        50L * 1024 * 1024,
        "pdf docx doc md txt zip png jpg jpeg xlsx csv py ipynb r do sql sh js ts tsx jsx json yaml yml tex"
            .split(' ')
            .map { "." + it }
            .toSet(),
    )

@Composable
internal fun ReviewStudio(api: JournalApi, owner: Long, id: Long, open: (String) -> Unit) {
    val state: ReviewState = viewModel(key = "review-$owner-$id")
    val resolver = LocalContext.current.contentResolver
    val path = "review/assignments/$id"
    var pane by rememberSaveable { mutableStateOf("read") }
    suspend fun refresh() {
        val task = api.jsonOperation(path, owner)
        require(task.getLong("reviewer_id") == owner) { "这项邀请属于其他账号。" }
        state.assignment = task
        val status = task.string("status")
        state.pendingAttachment?.let { pending ->
            val attachments = task.optJSONArray("attachments")?.rows { it }.orEmpty()
            if (
                attachments.drop(state.attachmentCountBefore).any {
                    it.string("filename") == pending.name &&
                        (pending.size == null || it.optLong("size") == pending.size)
                }
            ) {
                state.files.remove("attachment")
                state.notice = "已核对，附件已上传。"
            }
            state.pendingAttachment = null
        }
        if (status in setOf("pending", "accepted", "completed") && state.manuscript == null)
            state.manuscript = api.jsonOperation("$path/submission", owner)
        if (status == "accepted" && !state.initialized) {
            val cloud = api.jsonOperation("$path/draft", owner).optJSONObject("payload")
            state.body =
                cloud
                    ?: JSONObject()
                        .put(
                            "track",
                            if (state.manuscript?.string("track") == "absurd") "absurd"
                            else "academic",
                        )
                        .put("is_anonymous", true)
                        .put("dimensions", JSONObject())
            state.initialized = true
        }
        state.uncertain = false
    }
    fun reload() = state.launchTask { refresh() }
    LaunchedEffect(state) { if (state.assignment == null && !state.working) reload() }
    val task = state.assignment
    val status = task?.string("status").orEmpty()
    val draft = state.body
    val allowed = !state.working && !state.uncertain
    fun set(k: String, v: Any?) {
        state.body = state.body.withValue(k, v)
        state.notice = ""
    }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        if (task == null) {
            if (state.working) Loading("正在读取评审任务…") else Notice(state.message, "重试", ::reload)
            return@Column
        }
        Text(
            task.string("submission_title").ifBlank { "评审任务 $id" },
            style = MaterialTheme.typography.headlineSmall,
        )
        Text(
            listOf(
                    workflowStatus(status),
                    "第 ${task.optInt("round",1)} 轮",
                    task.string("due_date").take(10),
                )
                .filter(String::isNotBlank)
                .joinToString(" · ")
        )
        if (status == "pending")
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Button({ state.confirm = "accept" }, enabled = allowed) { Text("接受邀请") }
                OutlinedButton({ state.confirm = "decline" }, enabled = allowed) { Text("婉拒邀请") }
            }
        if (status == "accepted" && state.initialized)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                FilterChip(pane == "read", { pane = "read" }, { Text("阅读稿件") })
                FilterChip(pane == "form", { pane = "form" }, { Text("填写评审") })
            }
        if (pane == "read" || status != "accepted")
            state.manuscript?.let { paper ->
                task
                    .optLong("submission_id")
                    .takeIf { it > 0 }
                    ?.let { ManuscriptDownloadButtons(it, open) }
                for ((k, title) in listOf("abstract" to "摘要", "manuscript_body" to "稿件正文")) {
                    val content = paper.string(k)
                    Text(title, style = MaterialTheme.typography.titleMedium)
                    if (content.isBlank()) Text("本轮没有可显示的$title。")
                    else
                        remember(content) { NativeMarkdown.blocks(content) }
                            .forEach { BlockText(it) }
                }
            }
        if (pane == "form" && status == "accepted" && state.initialized) {
            val track = draft.string("track")
            NativeChoice("评分标准", track, listOf("academic" to "研究长文", "absurd" to "荒诞写作"), allowed) {
                set("track", it)
            }
            for (c in rubrics[track].orEmpty()) key(c.key) {
                val all = draft.optJSONObject("dimensions") ?: JSONObject()
                val dim = all.optJSONObject(c.key) ?: JSONObject()
                Text("${c.label} · ${c.weight}%", style = MaterialTheme.typography.titleMedium)
                NativeText(
                    "${c.label}评分",
                    dim.opt("score")?.takeUnless { it == JSONObject.NULL }?.toString().orEmpty(),
                    allowed,
                    number = true,
                ) {
                    set(
                        "dimensions",
                        all.withValue(c.key, dim.withValue("score", it.toIntOrNull() ?: it)),
                    )
                }
                var notes by rememberSaveable {
                    mutableStateOf(
                        listOf("reason", "evidence", "suggestion").any {
                            dim.string(it).isNotBlank()
                        }
                    )
                }
                TextButton({ notes = !notes }) { Text(if (notes) "收起逐项意见" else "添加理由、证据或修改建议") }
                if (notes)
                    for ((k, label) in
                        listOf(
                            "reason" to "评分理由",
                            "evidence" to "正文证据",
                            "suggestion" to "修改建议",
                        )) NativeText(label, dim.string(k), allowed, 2) {
                        set("dimensions", all.withValue(c.key, dim.withValue(k, it)))
                    }
            }
            NativeChoice("评审建议", draft.string("recommendation"), recommendations, allowed) {
                set("recommendation", it)
            }
            NativeText("给作者的意见", draft.string("comments_to_author"), allowed, 3) {
                set("comments_to_author", it)
            }
            NativeText("仅编辑可见的意见", draft.string("comments_to_editor"), allowed, 3) {
                set("comments_to_editor", it)
            }
            Tick("匿名公开评审", draft.optBoolean("is_anonymous", true), allowed) {
                set("is_anonymous", it)
            }
            Tick("建议列为特别篇", draft.optBoolean("special_issue"), allowed) { set("special_issue", it) }
            if (draft.optBoolean("special_issue"))
                NativeText("特别篇理由", draft.string("special_issue_reason"), allowed, 2) {
                    set("special_issue_reason", it)
                }
            OutlinedButton(
                {
                    state.launchTask {
                        api.jsonOperation(
                            "$path/draft",
                            owner,
                            "PUT",
                            JSONObject().put("payload", state.body),
                        )
                        state.notice = "评审草稿已保存。"
                    }
                },
                enabled = allowed,
            ) {
                Text("保存评审草稿")
            }
            TextButton({ state.confirm = "discard" }, enabled = allowed) { Text("删除本轮云草稿") }
            Button(
                {
                    state.launchTask {
                        reviewPayload(state.body)
                        state.confirm = "submit"
                    }
                },
                enabled = allowed,
            ) {
                Text("核对并提交评审")
            }
        }
        if (status == "completed" && !task.isNull("report_id")) {
            val rid = task.getLong("report_id")
            val attachments = task.optJSONArray("attachments")
            Text("已提交评审 · 报告 $rid", style = MaterialTheme.typography.titleMedium)
            for (i in 0 until (attachments?.length() ?: 0)) {
                val label = attachments!!.getJSONObject(i).string("filename")
                TextButton({
                    open(
                        siteRoute(
                            "GET",
                            "review/reports/{report_id}/attachments/{attachment_index}",
                            JSONObject().put("report_id", rid).put("attachment_index", i),
                        )
                    )
                }) {
                    Text(label)
                }
            }
            if ((attachments?.length() ?: 0) < 5) {
                DocumentPicker("选择评审批注或附件", state.files["attachment"], allowed) {
                    if (it == null) state.files.remove("attachment")
                    else state.files["attachment"] = it
                }
                state.files["attachment"]?.let { file ->
                    Button(
                        {
                            state.launchTask {
                                reviewFiles.check(file)
                                try {
                                    api.uploadDocument(
                                        "review/reports/$rid/attachments",
                                        owner,
                                        resolver,
                                        file,
                                        reviewFiles.max,
                                    )
                                } catch (e: Exception) {
                                    if (e !is ServiceError || e.status >= 500) {
                                        state.pendingAttachment = file
                                        state.attachmentCountBefore = attachments?.length() ?: 0
                                        state.uncertain = true
                                        state.notice = "请先核对报告中的附件，再决定是否需要补传。"
                                    }
                                    throw e
                                }
                                state.files.remove("attachment")
                                state.notice = "附件已上传。"
                                refresh()
                            }
                        },
                        enabled = allowed,
                    ) {
                        Text("上传至此报告")
                    }
                }
            }
        }
        if (state.notice.isNotBlank()) Text(state.notice, color = MaterialTheme.colorScheme.primary)
        FormError(state.message)
        TextButton(::reload, enabled = !state.working) {
            Text(if (state.uncertain) "核对服务端提交状态" else "刷新任务")
        }
    }
    if (state.confirm.isNotBlank()) {
        val decision = state.confirm
        val label =
            when (decision) {
                "accept" -> "接受邀请"
                "decline" -> "婉拒邀请"
                "discard" -> "删除本轮云草稿"
                else -> "提交正式评审"
            }
        AlertDialog(
            onDismissRequest = { state.confirm = "" },
            title = { Text(label) },
            text = {
                if (decision == "submit") {
                    val scores = reviewPayload(state.body).getJSONObject("scores")
                    Text(
                        "${task?.string("submission_title").orEmpty()}\n${choiceLabel(draft.string("recommendation"))} · ${scores.get("score")} 分 · ${scores.get("grade")}"
                    )
                } else Text(task?.string("submission_title").orEmpty())
            },
            confirmButton = {
                TextButton({
                    state.confirm = ""
                    state.launchTask {
                        if (decision == "discard") {
                            api.jsonOperation("$path/draft", owner, "DELETE")
                            state.notice = "已删除云草稿，当前填写的内容仍可编辑。"
                            return@launchTask
                        }
                        try {
                            api.jsonOperation(
                                "$path/$decision",
                                owner,
                                "POST",
                                if (decision == "submit") reviewPayload(state.body) else null,
                            )
                        } catch (e: Exception) {
                            if (e !is ServiceError || e.status >= 500) state.uncertain = true
                            throw e
                        }
                        state.uncertain = true
                        refresh()
                        state.notice = if (decision == "submit") "正式评审已提交。" else "评审邀请已更新。"
                    }
                }) {
                    Text("确认$label")
                }
            },
            dismissButton = { TextButton({ state.confirm = "" }) { Text("返回") } },
        )
    }
}
