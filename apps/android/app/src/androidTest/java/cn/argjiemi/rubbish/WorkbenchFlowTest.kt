package cn.argjiemi.rubbish

import android.os.Bundle
import android.os.SystemClock
import android.view.accessibility.AccessibilityNodeInfo
import androidx.activity.compose.setContent
import androidx.test.core.app.ActivityScenario
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.util.concurrent.CopyOnWriteArrayList
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Protocol
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class WorkbenchFlowTest {
    private val automation = InstrumentationRegistry.getInstrumentation().uiAutomation

    private fun <T : Any> await(label: String, find: () -> T?): T {
        val until = SystemClock.uptimeMillis() + 12_000
        do {
            find()?.let { return it }
            SystemClock.sleep(120)
        } while (SystemClock.uptimeMillis() < until)
        throw AssertionError("Missing Android control: $label")
    }
    private fun visible(text: String) = await(text) {
        automation.rootInActiveWindow?.findAccessibilityNodeInfosByText(text)?.firstOrNull { it.text?.toString() == text }
    }
    private fun press(text: String) {
        val node = visible(text)
        val button = generateSequence(node) { it.parent }.first { it.isClickable && it.isEnabled }
        assertTrue(button.performAction(AccessibilityNodeInfo.ACTION_CLICK))
    }
    private fun fields(node: AccessibilityNodeInfo): List<AccessibilityNodeInfo> =
        if (node.isEditable) listOf(node) else (0 until node.childCount).mapNotNull(node::getChild).flatMap(::fields)
    private fun enter(index: Int, text: String) {
        val field = await("editable field $index") { automation.rootInActiveWindow?.let(::fields)?.getOrNull(index) }
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text) }
        assertTrue(field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args))
    }

    @Test fun signingInReturnsToTheNativeWorkbenchWithTheCorrectTasks() {
        val paths = CopyOnWriteArrayList<String>()
        val sample = """{"id":37,"title":"测试稿件甲","status":"under_review","abstract":"测试稿件摘要"}"""
        val store = object : SessionStore {
            private var state: Session? = null
            override fun read() = state
            override fun write(session: Session?) { state = session }
        }
        val client = OkHttpClient.Builder().addInterceptor { chain ->
            val request = chain.request()
            val path = request.url.encodedPath.removePrefix("/api/")
            paths += path
            val fixture = when (path) {
                "catalog" -> """{"data":[],"meta":{"page":1,"total_pages":0,"total":0}}"""
                "auth/login" -> Session(8725, "测试作者", "fixture-access", "fixture-refresh").toJson().toString()
                "auth/me" -> """{"id":8725,"roles":["reviewer"]}"""
                "me/profile" -> """{"username":"测试作者"}"""
                "submissions/me" -> """{"data":[$sample],"meta":{"page":1,"total_pages":1,"total":1}}"""
                "submissions/37" -> sample
                "review/workbench" -> """{"pending":{"items":[{"assignment_id":14,"title":"审稿任务乙","status":"pending","due_label":"剩 2 天"}]},"completed":{"items":[]}}"""
                else -> throw java.io.IOException("No local fixture for $path")
            }
            Response.Builder().request(request).protocol(Protocol.HTTP_1_1).code(200).message("OK")
                .body(fixture.toResponseBody("application/json".toMediaType())).build()
        }.build()
        val api = JournalApi(store, client = client)
        ActivityScenario.launch(MainActivity::class.java).use { scenario ->
            scenario.onActivity { activity ->
                activity.setContent {
                    JournalTheme("松绿") { JournalNavigation(api, LibraryStore(activity), "松绿") {} }
                }
            }
            press("我的")
            press("投稿与审稿工作台")
            visible("登录后查看自己的投稿和审稿任务。")
            press("登录")
            visible("登录期刊账号")
            enter(0, "sample")
            enter(1, "example-password")
            press("登录")
            visible("我的投稿")
            press("测试稿件甲")
            visible("测试稿件摘要")
            scenario.onActivity { it.onBackPressedDispatcher.onBackPressed() }
            press("审稿任务")
            visible("审稿任务乙")
            visible("已审（0）")
            assertEquals(1, paths.count { it == "auth/login" })
            assertTrue("submissions/37" in paths && "review/workbench" in paths)
        }
    }
}
