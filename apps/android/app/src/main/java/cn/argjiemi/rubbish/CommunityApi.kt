package cn.argjiemi.rubbish

import org.json.JSONArray
import org.json.JSONObject

internal suspend fun JournalApi.registrationPolicy() = RegistrationPolicy.from(JSONObject(read("capabilities")))

internal suspend fun JournalApi.agreement(): Agreement {
    val json = JSONObject(read("privacy/registration-agreement"))
    return Agreement(json.getString("version"), json.getString("markdown")).also {
        require(it.version.isNotBlank() && it.markdown.isNotBlank())
    }
}

internal suspend fun JournalApi.captcha(): Captcha {
    val json = JSONObject(read("auth/captcha"))
    return Captcha(json.getString("token"), json.getString("question"))
}

internal suspend fun JournalApi.sendRegistrationCode(email: String) {
    publicPost("auth/register/email-code/request", JSONObject().put("email", email.trim()))
}

internal suspend fun JournalApi.register(
    email: String, username: String, password: String, agreementVersion: String,
    emailCode: String?, invite: String?, captcha: Captcha?, answer: String
) {
    val data = JSONObject().put("email", email.trim()).put("username", username.trim())
        .put("password", password).put("accepted_agreement_version", agreementVersion)
    emailCode?.let { data.put("email_code", it.trim()) }
    invite?.let { data.put("invite_code", it.trim()) }
    captcha?.let { data.put("captcha_token", it.token).put("captcha_answer", answer.trim()) }
    publicPost("auth/register", data)
}

internal suspend fun JournalApi.requestPasswordReset(email: String) {
    publicPost("auth/forgot-password", JSONObject().put("email", email.trim()))
}

internal suspend fun JournalApi.resetPassword(token: String, password: String) {
    publicPost("auth/reset-password", JSONObject().put("token", token).put("new_password", password))
}

internal suspend fun JournalApi.topics(query: String, sort: String, page: Int): NativePage<Topic> {
    val params = mutableMapOf("page" to page.toString(), "page_size" to PAGE_SIZE.toString(), "sort" to sort)
    query.trim().takeIf { it.isNotEmpty() }?.let { params["q"] = it }
    return NativePage.from(JSONObject(read("forum/topics", params)), Topic::from)
}

internal suspend fun JournalApi.topic(id: Long): Topic = Topic.from(JSONObject(read("forum/topics/$id")))

internal suspend fun JournalApi.replies(id: Long, before: Long? = null, focus: Long? = null): ReplyPage {
    val params = mutableMapOf("limit" to "30")
    before?.let { params["before_id"] = it.toString() }
    focus?.let { params["focus_id"] = it.toString() }
    val response = readPayload("forum/topics/$id/replies", params)
    val next = if (response.headers["X-Has-More"] == "1") {
        requireNotNull(response.headers["X-Next-Before-Id"]?.toLongOrNull()?.takeIf { it > 0 && it != before })
    } else null
    return ReplyPage(JSONArray(response.body).rows(ForumReply::from), next)
}

internal suspend fun JournalApi.uploadForumImage(
    owner: Long,
    resolver: android.content.ContentResolver,
    document: PickedDocument,
): String {
    require(owner > 0) { "登录后才能上传图片。" }
    val mime = document.mime.lowercase().substringBefore(';')
    val allowed = setOf("image/png", "image/jpeg", "image/jpg", "image/gif", "image/webp")
    require(mime in allowed) { "只支持 PNG / JPEG / GIF / WebP 图片" }
    val form = okhttp3.MultipartBody.Builder()
        .setType(okhttp3.MultipartBody.FORM)
        .addFormDataPart("file", document.name, document.body(resolver, 5L * 1024 * 1024))
        .build()
    val result = operation(
        listOf("media", "images"), owner, "POST",
        params = listOf("purpose" to "forum"), body = form,
    ).body
    return JSONObject(result).getString("url")
}

internal suspend fun JournalApi.publishTopic(title: String, body: String, question: Boolean, owner: Long?): Topic {
    val payload = JSONObject().put("title", title.trim()).put("body", body.trim())
        .put("kind", if (question) "question" else "discussion")
    return Topic.from(JSONObject(forumPost("forum/topics", payload, owner)))
}

internal suspend fun JournalApi.publishReply(id: Long, body: String, owner: Long?, parent: Long? = null): ForumReply {
    val payload = JSONObject().put("body", body.trim())
    parent?.let { payload.put("parent_id", it) }
    return ForumReply.from(JSONObject(forumPost("forum/topics/$id/replies", payload, owner)))
}

internal suspend fun JournalApi.mySubmissions(page: Int): NativePage<SubmissionItem> =
    NativePage.from(JSONObject(read("submissions/me", mapOf("page" to page.toString(), "page_size" to PAGE_SIZE.toString()))),
        SubmissionItem::from)

internal suspend fun JournalApi.submission(id: Long) = SubmissionItem.from(JSONObject(read("submissions/$id")))

internal suspend fun JournalApi.canReview(): Boolean {
    val me = JSONObject(read("auth/me"))
    val roles = me.optJSONArray("roles") ?: JSONArray()
    return me.optBoolean("is_admin") || (0 until roles.length()).any { roles.optString(it) in reviewRoles }
}

internal suspend fun JournalApi.reviewDesk(): ReviewDesk {
    val json = JSONObject(read("review/workbench"))
    fun tasks(name: String) = json.getJSONObject(name).getJSONArray("items").rows(ReviewTask::from)
    return ReviewDesk(tasks("pending"), tasks("completed"))
}
