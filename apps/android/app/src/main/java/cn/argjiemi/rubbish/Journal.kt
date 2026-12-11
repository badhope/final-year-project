package cn.argjiemi.rubbish

import java.io.IOException
import org.json.JSONObject

const val SITE = "https://rubbish.argjiemi.cn"
const val PAGE_SIZE = 20

enum class Section(val label: String, val track: String?, val kind: String?) {
    All("全部", null, null),
    Research("实证研究", "paper", "serious"),
    Absurd("荒诞写作", "paper", "absurd"),
    Essays("自由创作", "essay", null)
}

data class Paper(
    val id: Long, val title: String, val authors: List<String>, val abstract: String,
    val year: String, val discipline: String, val section: String, val siteId: String
) {
    companion object {
        fun from(value: JSONObject): Paper {
            val authors = value.optJSONArray("authors")
            val names = (0 until (authors?.length() ?: 0)).mapNotNull { i ->
                authors?.optString(i)?.trim()?.takeIf { it.isNotEmpty() }
            }
            val section = when {
                value.string("content_track") == "essay" -> Section.Essays
                value.string("track") == "absurd" -> Section.Absurd
                else -> Section.Research
            }
            return Paper(value.getLong("id"), value.getString("title"), names,
                value.string("abstract"), value.string("year"), value.string("discipline"),
                section.label, value.string("site_id"))
        }
    }
}

internal fun JSONObject.string(name: String): String =
    if (isNull(name)) "" else optString(name).trim()

data class Page(val papers: List<Paper>, val page: Int, val pages: Int, val total: Int) {
    companion object {
        fun from(body: String): Page {
            val json = JSONObject(body)
            val meta = json.getJSONObject("meta")
            val rows = json.getJSONArray("data")
            return Page((0 until rows.length()).map { Paper.from(rows.getJSONObject(it)) },
                meta.getInt("page"), meta.getInt("total_pages"), meta.getInt("total"))
        }
    }
}

data class Profile(val name: String, val role: String, val level: Int?, val published: Int?) {
    companion object {
        fun from(json: JSONObject) = Profile(json.getString("username"),
            json.string("permission_role_label").ifEmpty { json.string("permission_label") },
            json.optJSONObject("activity")?.takeIf { it.has("level") }?.getInt("level"),
            json.optJSONObject("work_stats")?.takeIf { it.has("published") }?.getInt("published"))
    }
}

class ServiceError(val status: Int, val reason: String = "") : IOException("HTTP $status") {
    val signInNeeded get() = status == 401 || reason == "authentication_required" || reason == "region_restricted"
}

internal fun Throwable.readerMessage(): String = when (this) {
    is ServiceError -> when (status) {
        401 -> "请先登录，再继续访问。"
        403 -> if (signInNeeded) "当前访问位置需要登录后继续阅读。" else "当前账号暂时无法访问这项内容。"
        404 -> "这项内容已移除，或当前不可见。"
        409 -> "这篇作品暂时没有可阅读的在线排版。"
        429 -> "访问较频繁，请稍后再试。"
        in 500..599 -> "期刊服务暂时无法响应，请稍后重试。"
        else -> "请求未完成（HTTP $status）。"
    }
    is java.net.SocketTimeoutException, is java.io.InterruptedIOException -> "连接超时，请检查网络后重试。"
    is IOException -> "连接未完成，请检查网络后重试。"
    else -> "收到的内容无法解析，请稍后重试。"
}

data class Session(val uid: Long, val name: String, val access: String, val refresh: String) {
    fun toJson() = JSONObject().put("user_id", uid).put("username", name)
        .put("access_token", access).put("refresh_token", refresh)
    // Sensitive fields must not appear in logs or crash reports.
    override fun toString() = "Session(user_id=$uid)"
    companion object {
        fun from(o: JSONObject): Session = Session(o.getLong("user_id"), o.getString("username"),
            o.getString("access_token"), o.getString("refresh_token")).also {
            require(it.access.isNotBlank() && it.refresh.isNotBlank())
        }
    }
}

interface SessionStore {
    fun read(): Session?
    fun write(session: Session?)
}

data class Account(val uid: Long, val name: String)
sealed interface LoginResult {
    data object SignedIn : LoginResult
    class Challenge(val pending: String) : LoginResult
}
