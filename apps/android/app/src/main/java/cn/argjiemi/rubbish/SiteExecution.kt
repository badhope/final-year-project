package cn.argjiemi.rubbish

import android.content.ContentResolver
import okhttp3.FormBody
import okhttp3.MultipartBody
import okhttp3.RequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject
import org.json.JSONTokener

internal fun SiteAction.bodyFor(
    values: JSONObject,
    files: Map<String, PickedDocument>,
    resolver: ContentResolver?,
    limit: Long,
): RequestBody? {
    if (media == "multipart/form-data") {
        val builder = MultipartBody.Builder().setType(MultipartBody.FORM)
        for (k in values.keys()) {
            val value = values.get(k)
            if (value is JSONArray)
                for (i in 0 until value.length()) builder.addFormDataPart(
                    k,
                    value.get(i).toString(),
                )
            else builder.addFormDataPart(k, value.toString())
        }
        for ((k, doc) in files) builder.addFormDataPart(
            k,
            doc.name,
            doc.body(requireNotNull(resolver), limit),
        )
        return builder.build()
    }
    if (media == "application/x-www-form-urlencoded")
        return FormBody.Builder()
            .apply { values.keys().forEach { add(it, values.get(it).toString()) } }
            .build()
    if (media == "application/json") return jsonRequest(values)
    return if (method in setOf("POST", "PUT", "PATCH")) ByteArray(0).toRequestBody() else null
}

internal fun parseSiteResult(raw: String): Any {
    if (raw.isBlank()) return JSONObject()
    return runCatching { JSONTokener(raw).nextValue() }.getOrNull() ?: raw
}

private val adminChecks =
    mapOf(
        "admin/users" to "member_create",
        "admin/users/{user_id}/active" to "member_active",
        "admin/users/{user_id}/admin" to "member_admin",
        "admin/users/{user_id}/roles" to "member_role",
        "admin/users/{user_id}/roles/{role_name}" to "member_role",
        "admin/users/{user_id}/areas" to "member_areas",
        "gamification/admin/users/{user_id}/grant" to "member_xp",
        "admin/claims/{claim_id}/decision" to "claim_decision",
        "admin/resources/{resource_id}/assign-owner" to "claim_assign",
        "gamification/admin/applications/{application_id}/decision" to "role_application",
        "gamification/admin/coin/rules/{reason}" to "coin_rule",
        "gamification/admin/coin/policy" to "coin_policy",
        "forum/topics/{topic_id}" to "forum_topic",
        "admin/comments/{comment_id}/moderate" to "comment_moderation",
        "catalog/admin/appeals/{appeal_id}" to "appeal_decision",
        "forum/reports/{report_id}" to "report_disposition",
        "forum/content-reports/{report_id}" to "report_disposition",
        "gamification/admin/shop/items" to "shop_item",
        "gamification/admin/shop/items/{item_id}" to "shop_item",
    )

internal suspend fun JournalApi.checkSiteChange(
    action: SiteAction,
    owner: Long?,
    params: JSONObject,
    data: JSONObject,
): String {
    if (!action.changes) return ""
    val payload = JSONObject(data.toString())
    for (k in params.keys()) if (!params.isNull(k)) payload.put(k, params.get(k))
    val check: JSONObject =
        when {
            action.path == "forum/moderation/batch" -> {
                val preview = jsonOperation("forum/moderation/batch/preflight", owner, "POST", data)
                return "本次选择 ${preview.getInt("count")} 条，将更改 ${preview.getInt("will_change_count")} 条。"
            }
            action.path == "admin/settings/site" ->
                jsonOperation("admin/settings/site/check", owner, "POST", data)
            action.path == "admin/settings/invite-code" ->
                jsonOperation(
                    "admin/settings/site/check",
                    owner,
                    "POST",
                    JSONObject()
                        .put(
                            "registration_invite_code",
                            data.opt("code") ?: data.opt("registration_invite_code"),
                        ),
                )
            action.path.startsWith("announcements") && action.method in setOf("POST", "PATCH") ->
                jsonOperation("announcements/preflight", owner, "POST", payload)
            action.path.startsWith("forum/admin/boards") &&
                action.method in setOf("POST", "PATCH") ->
                jsonOperation("forum/admin/boards/preflight", owner, "POST", payload)
            action.role !in setOf("chief", "admin", "economy", "editor") -> return ""
            else -> {
                val kind = adminChecks[action.path] ?: return ""
                when (kind) {
                    "member_create" ->
                        payload
                            .keys()
                            .asSequence()
                            .toList()
                            .filterNot { it in setOf("email", "username", "role", "note") }
                            .forEach { payload.remove(it) }
                    "member_role" -> {
                        payload.put("role", payload.opt("role") ?: payload.opt("role_name"))
                        payload.put("action", if (action.method == "DELETE") "revoke" else "assign")
                    }
                    "report_disposition" -> {
                        payload.put("id", params.get("report_id"))
                        payload.put(
                            "source",
                            if (action.path.contains("content-reports")) "content" else "forum",
                        )
                    }
                }
                jsonOperation(
                    "admin/actions/preflight",
                    owner,
                    "POST",
                    JSONObject().put("kind", kind).put("payload", payload),
                )
            }
        }
    val status = check.string("status")
    val message = check.string("summary").ifBlank { "服务器未返回检查说明。" }
    require(status in setOf("ok", "warn")) { message }
    val items =
        check
            .optJSONArray("items")
            ?.rows { item -> item.string("detail").takeIf { item.string("status") == "warn" } }
            .orEmpty()
            .filterNotNull()
    return (listOf(message) + items).distinct().joinToString("\n")
}
