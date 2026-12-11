package cn.argjiemi.rubbish

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

internal data class SiteIdentity(
    val uid: Long?,
    val roles: Set<String> = emptySet(),
    val admin: Boolean = false,
) {
    fun allows(level: String): Boolean {
        if (level == "public") return true
        if (uid == null) return false
        if (admin) return true
        val chief = roles.any { it in setOf("chief_editor", "deputy_editor", "editor_in_chief") }
        val editor = chief || roles.any { it in setOf("editor", "section_editor", "board_editor") }
        return when (level) {
            "member" -> true
            "reviewer" -> editor || roles.any { it in reviewRoles }
            "editor" -> editor
            "chief" -> chief
            "economy" -> chief || "shop_manager" in roles
            else -> false
        }
    }
}

internal suspend fun JournalApi.siteIdentity(owner: Long?): SiteIdentity {
    if (owner == null) return SiteIdentity(null)
    val user = jsonOperation("auth/me", owner)
    if (user.getLong("id") != owner) throw ServiceError(401)
    val roles = user.optJSONArray("roles")
    return SiteIdentity(
        owner,
        (0 until (roles?.length() ?: 0)).map { roles!!.getString(it) }.toSet(),
        user.optBoolean("is_admin"),
    )
}

internal data class SiteModule(val key: String, val title: String, val actions: List<SiteAction>)

internal data class SiteAction(
    val module: String,
    val title: String,
    val role: String,
    val method: String,
    val path: String,
    val params: List<JSONObject>,
    val media: String,
    val body: JSONObject?,
) {
    val key = method.lowercase() + "." + path.replace('/', '~')
    val changes = method != "GET"
    val downloads =
        path in
            setOf(
                "users/me/export",
                "admin/audit-logs/export",
                "admin/ops/monthly/export",
                "catalog/{resource_id}/file",
                "catalog/{resource_id}/export",
                "submissions/{submission_id}/versions/{version}/file",
                "submissions/{submission_id}/files",
                "submissions/{submission_id}/files/{filename}",
                "submissions/studio-pdf",
                "review/reports/{report_id}/attachments/{attachment_index}",
                "export/documents",
                "export/issue",
                "export/jobs/{job_id}/download",
                "reader/file-assets/{file_asset_id}",
            ) && method != "PUT" && method != "DELETE"
    val pathKeys = params.filter { it.string("where") == "path" }.map { it.getString("key") }

    fun parts(values: JSONObject): List<String> =
        path.split('/').map { part ->
            if (!part.startsWith('{')) part
            else {
                val key = part.removeSurrounding("{", "}")
                values.opt(key)?.toString()?.takeIf { it.isNotBlank() && it != "." && it != ".." }
                    ?: throw IllegalArgumentException("请填写" + siteLabel(key))
            }
        }

    fun query(values: JSONObject): List<Pair<String, String>> = buildList {
        for (p in params.filter { it.string("where") == "query" }) {
            val k = p.getString("key")
            if (values.isNull(k)) continue
            when (val v = values.get(k)) {
                is JSONArray -> for (index in 0 until v.length()) add(k to v.get(index).toString())
                else -> add(k to v.toString())
            }
        }
    }

    fun route(seed: JSONObject = JSONObject()) = siteRoute(method, path, seed)
}

internal fun siteRoute(method: String, path: String, seed: JSONObject = JSONObject()): String =
    "task/" +
        method.lowercase() +
        "." +
        path.replace('/', '~') +
        "/" +
        java.net.URLEncoder.encode(seed.toString(), "UTF-8").replace("+", "%20")

internal class SiteCatalog(val modules: List<SiteModule>) {
    val actions = modules.flatMap { it.actions }.associateBy { it.key }

    fun find(method: String, path: String) =
        actions[method.lowercase() + "." + path.replace('/', '~')]

    companion object {
        fun parse(text: String): SiteCatalog =
            SiteCatalog(
                JSONArray(text).rows { m ->
                    val key = m.getString("key")
                    SiteModule(
                        key,
                        m.getString("title"),
                        m.getJSONArray("actions").rows {
                            SiteAction(
                                key,
                                it.getString("title"),
                                it.getString("role"),
                                it.getString("method"),
                                it.getString("path"),
                                it.getJSONArray("params").rows { p -> p },
                                it.string("media"),
                                it.optJSONObject("body"),
                            )
                        },
                    )
                }
            )

        fun load(context: Context): SiteCatalog =
            context.assets.open("native-workspace.json").bufferedReader().use {
                parse(it.readText())
            }
    }
}

internal val fieldLabels =
    mapOf(
        "id" to "编号",
        "resource_id" to "作品编号",
        "submission_id" to "稿件编号",
        "assignment_id" to "评审任务编号",
        "user_id" to "成员编号",
        "reviewer_id" to "评审人编号",
        "topic_id" to "主题编号",
        "reply_id" to "回复编号",
        "board_id" to "版块编号",
        "report_id" to "报告或举报编号",
        "comment_id" to "评论编号",
        "appeal_id" to "申诉编号",
        "application_id" to "申请编号",
        "claim_id" to "认领编号",
        "list_id" to "书单编号",
        "file_asset_id" to "阅读文件编号",
        "item_id" to "条目编号",
        "announcement_id" to "公告编号",
        "notification_id" to "消息编号",
        "role_name" to "角色",
        "token_id" to "令牌编号",
        "credential_id" to "凭据编号",
        "job_id" to "导出任务编号",
        "attachment_index" to "附件序号",
        "q" to "搜索词",
        "search" to "搜索",
        "query" to "关键词",
        "page" to "页码",
        "page_size" to "每页数量",
        "limit" to "条数",
        "offset" to "跳过条数",
        "order" to "顺序",
        "sort" to "排序",
        "status" to "状态",
        "title" to "标题",
        "name" to "名称",
        "username" to "用户名",
        "display_name" to "显示名称",
        "author_name" to "作者",
        "body" to "内容",
        "content" to "正文",
        "abstract" to "摘要",
        "description" to "说明",
        "email" to "邮箱",
        "bio" to "个人简介",
        "institution" to "所属机构",
        "discipline" to "学科",
        "subdiscipline" to "细分学科",
        "year" to "年份",
        "volume" to "卷",
        "issue" to "期",
        "type" to "类型",
        "kind" to "类别",
        "tags" to "标签",
        "action" to "操作",
        "decision" to "决定",
        "reason" to "原因",
        "note" to "说明",
        "editor_note" to "编辑意见",
        "message" to "消息",
        "text" to "文字",
        "roles" to "角色",
        "is_active" to "是否启用",
        "is_admin" to "管理员",
        "file" to "文件",
        "filename" to "文件名",
        "slug" to "短名称",
        "sub_slug" to "子分类短名称",
        "url" to "链接",
        "target_type" to "目标类型",
        "target_id" to "目标编号",
        "parent_id" to "上级编号",
        "created_at" to "创建时间",
        "updated_at" to "更新时间",
        "published_at" to "发表时间",
        "due_date" to "截止时间",
        "total" to "总数",
        "data" to "条目",
        "items" to "记录",
        "meta" to "分页",
        "enabled" to "启用",
        "enabled_modules" to "已启用模块",
        "old_password" to "当前密码",
        "current_password" to "当前密码",
        "new_password" to "新密码",
        "password" to "密码",
        "code" to "验证码",
        "token" to "令牌",
        "secret" to "验证器密钥",
        "backup_codes" to "恢复码",
        "scopes" to "授权范围",
        "author" to "作者",
        "authors" to "作者",
        "keywords" to "关键词",
        "comments_to_author" to "给作者的意见",
        "comments_to_editor" to "仅编辑可见",
        "recommendation" to "建议",
        "summary" to "摘要",
        "level" to "等级",
        "total_pages" to "总页数",
        "count" to "数量",
        "file_path" to "文件路径",
        "is_public" to "是否公开",
        "is_published" to "已发布",
        "role" to "角色",
        "format" to "文件格式",
        "version" to "版本",
        "reviewer_ids" to "评审人编号",
        "submission_ids" to "稿件编号",
        "resource_ids" to "作品编号",
        "topic_ids" to "主题编号",
        "ids" to "编号列表",
        "points" to "贡献值",
        "amount" to "数量",
        "value" to "值",
        "key" to "名称",
        "score" to "评分",
        "visibility" to "可见范围",
        "category" to "分类",
        "priority" to "优先级",
        "show_in_home" to "在首页展示",
        "updated_by" to "更新人",
        "start" to "开始",
        "end" to "结束",
        "since" to "起始时间",
        "until" to "结束时间",
        "days" to "天数",
        "source" to "来源",
        "format_report" to "格式检查",
        "feedback_id" to "反馈编号",
        "record_id" to "记录编号",
    )

internal fun siteLabel(key: String) = fieldLabels[key] ?: key.replace('_', ' ')

internal fun isSecretField(name: String) =
    name.contains("password", true) ||
        name.endsWith("_secret") ||
        name.endsWith("_token") ||
        name.endsWith("invite_code") ||
        name in
            setOf(
                "token",
                "secret",
                "api_key",
                "backup_codes",
                "recovery_codes",
                "otpauth_url",
                "otpauth_uri",
                "provisioning_uri",
                "qr_code",
            )

internal fun JSONObject.fields(): List<JSONObject> = optJSONArray("fields")?.rows { it }.orEmpty()

internal fun JSONObject.withValue(key: String, value: Any?): JSONObject =
    JSONObject(toString()).apply {
        if (value == null || value == JSONObject.NULL || value is String && value.isEmpty())
            remove(key)
        else put(key, value)
    }

internal fun invalidField(schema: JSONObject, value: Any?, label: String): String? {
    val blank = value == null || value == JSONObject.NULL || value is String && value.isBlank()
    if (blank) return if (schema.optBoolean("required")) "请填写$label" else null
    val type = schema.string("type")
    val choices = schema.optJSONArray("enum")
    if (
        choices != null &&
            (0 until choices.length()).none { choices.get(it).toString() == value.toString() }
    )
        return "请选择有效的$label"
    if (
        type == "array" && value !is JSONArray ||
            type == "object" && value !is JSONObject ||
            type == "boolean" && value !is Boolean
    )
        return "请检查$label 的格式"
    if (type == "integer" || type == "number") {
        val number = value.toString().toDoubleOrNull()
        if (
            number == null ||
                !number.isFinite() ||
                type == "integer" && value.toString().toLongOrNull() == null
        )
            return "$label 需要数字"
        if (
            schema.has("minimum") && number < schema.getDouble("minimum") ||
                schema.has("maximum") && number > schema.getDouble("maximum")
        )
            return "$label 超出允许范围"
    }
    if (
        value is String &&
            ((schema.has("minLength") && value.length < schema.getInt("minLength")) ||
                (schema.has("maxLength") && value.length > schema.getInt("maxLength")))
    )
        return "请检查$label 的长度"
    if (value is JSONArray) {
        if (
            value.length() < schema.optInt("minItems", 0) ||
                value.length() > schema.optInt("maxItems", Int.MAX_VALUE)
        )
            return "请检查$label 的条数"
        val item = schema.optJSONObject("items")
        if (item != null)
            for (i in 0 until value.length()) invalidField(
                    item.withValue("required", true),
                    value.opt(i),
                    "$label 第${i+1}项",
                )
                ?.let {
                    return it
                }
    }
    if (value is JSONObject && type == "object")
        for (child in schema.fields()) {
            val k = child.getString("key")
            invalidField(child, value.opt(k), siteLabel(k))?.let {
                return it
            }
        }
    return null
}

internal fun rowContext(action: SiteAction, row: JSONObject, base: JSONObject): JSONObject {
    val out = JSONObject(base.toString())
    for (k in row.keys()) {
        val value = row.opt(k)
        if (
            (k.endsWith("_id") ||
                k in
                    setOf(
                        "username",
                        "author_name",
                        "discipline",
                        "version",
                        "filename",
                        "slug",
                        "volume",
                        "issue",
                    )) && (value is String || value is Number)
        )
            out.put(k, value)
    }
    val type =
        when (action.path) {
            "catalog",
            "catalog/{resource_id}/related",
            "recommendations/me" -> "resource_id"
            "forum/topics",
            "forum/topics/bookmarks" -> "topic_id"
            "gamification/shop/items",
            "gamification/admin/shop/items" -> "item_id"
            "gamification/shop/purchases",
            "gamification/admin/shop/purchases" -> "purchase_id"
            "admin/users",
            "editor/workbench/reviewers",
            "submissions/reviewer-candidates" -> "user_id"
            "submissions",
            "submissions/me",
            "submissions/triage",
            "submissions/pending" -> "submission_id"
            "review/assignments/me",
            "submissions/{submission_id}/assignments" -> "assignment_id"
            "reading-lists",
            "reading-lists/public",
            "reading-lists/subscribed" -> "list_id"
            "notifications" -> "notification_id"
            "forum/boards",
            "forum/admin/boards" -> "board_id"
            "toolbox",
            "toolbox/admin/items" -> "item_id"
            "comments",
            "admin/comments" -> "comment_id"
            "forum/reports" -> "report_id"
            "catalog/admin/appeals" -> "appeal_id"
            "announcements",
            "announcements/active" -> "announcement_id"
            "gamification/admin/applications" -> "application_id"
            "admin/claims" -> "claim_id"
            "ai/tokens" -> "token_id"
            "reader/file-assets" -> "file_asset_id"
            else -> null
        }
    if (type != null && !row.isNull("id")) out.put(type, row.get("id"))
    if (
        action.path in setOf("submissions/reviewer-candidates", "editor/workbench/reviewers") &&
            out.has("user_id")
    )
        out.put("reviewer_id", out.get("user_id"))
    return out
}
