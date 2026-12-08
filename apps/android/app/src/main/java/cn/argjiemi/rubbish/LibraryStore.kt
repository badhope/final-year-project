package cn.argjiemi.rubbish

import android.content.Context
import androidx.core.content.edit
import org.json.JSONArray
import org.json.JSONObject

data class Bookmark(val id: Long, val title: String, val byline: String)

class LibraryStore(context: Context) {
    private val prefs = context.getSharedPreferences("reading", Context.MODE_PRIVATE)

    fun palette() = prefs.getString("palette", "松绿") ?: "松绿"
    fun setPalette(value: String) { prefs.edit { putString("palette", value) } }
    fun load(uid: Long): List<Bookmark> {
        val list = runCatching { JSONArray(prefs.getString("shelf.$uid", "[]")) }.getOrElse { JSONArray() }
        return (0 until list.length()).mapNotNull { index ->
            list.optJSONObject(index)?.let {
                Bookmark(it.optLong("id"), it.string("title"), it.string("byline"))
            }?.takeIf { it.id > 0 && it.title.isNotEmpty() }
        }
    }
    fun save(uid: Long, books: List<Bookmark>) {
        val list = JSONArray()
        books.forEach { list.put(JSONObject().put("id", it.id).put("title", it.title).put("byline", it.byline)) }
        prefs.edit { putString("shelf.$uid", list.toString()) }
    }
}
