package cn.argjiemi.rubbish

import android.os.Bundle
import android.os.SystemClock
import android.graphics.Rect
import android.view.InputDevice
import android.view.MotionEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.view.accessibility.AccessibilityEvent
import androidx.activity.compose.setContent
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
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
        val labels = automation.rootInActiveWindow?.let(::tree).orEmpty()
            .mapNotNull { it.text?.toString() }.filter { it.isNotBlank() }.take(24)
        throw AssertionError("Missing Android control: $label. Visible: $labels")
    }
    private fun tree(node: AccessibilityNodeInfo): List<AccessibilityNodeInfo> = buildList {
        if (!node.refresh()) return@buildList
        add(node)
        for (i in 0 until node.childCount) node.getChild(i)?.let { addAll(tree(it)) }
    }
    private fun visible(text: String) = await(text) {
        automation.rootInActiveWindow?.let(::tree)?.firstOrNull {
            it.text?.toString() == text || it.contentDescription?.toString() == text
        }
    }
    private fun press(text: String) {
        val button = await("enabled $text") {
            val node = visible(text)
            generateSequence(node) { it.parent }.firstOrNull { it.isClickable }?.takeIf { it.isEnabled }
        }
        InstrumentationRegistry.getInstrumentation().waitForIdleSync()
        tap(button)
    }
    private fun tap(node: AccessibilityNodeInfo) {
        val box = Rect().also(node::getBoundsInScreen)
        assertFalse("Control has no touch target", box.isEmpty)
        val time = SystemClock.uptimeMillis()
        for (action in listOf(MotionEvent.ACTION_DOWN, MotionEvent.ACTION_UP)) {
            val event = MotionEvent.obtain(time, SystemClock.uptimeMillis(), action, box.exactCenterX(), box.exactCenterY(), 0)
            event.source = InputDevice.SOURCE_TOUCHSCREEN
            try { InstrumentationRegistry.getInstrumentation().sendPointerSync(event) } finally { event.recycle() }
        }
    }
    private fun enter(index: Int, text: String) {
        val field = await("editable field $index") {
            automation.rootInActiveWindow?.let(::tree)?.filter { it.isEditable }?.getOrNull(index)
        }
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text) }
        if (!field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) {
            tap(field)
            InstrumentationRegistry.getInstrumentation().sendStringSync(text)
        }
    }

    @Test fun signingInReturnsToTheNativeWorkbenchWithTheCorrectTasks() {
        automation.serviceInfo = automation.serviceInfo.apply { eventTypes = AccessibilityEvent.TYPES_ALL_MASK }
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
            visible("共 0 篇作品")
            press("我的")
            press("投稿与审稿工作台")
            visible("登录后查看自己的投稿和审稿任务。")
            press("登录")
            visible("登录期刊账号")
            enter(0, "sample")
            enter(1, "example-password")
            scenario.onActivity {
                WindowInsetsControllerCompat(it.window, it.window.decorView).hide(WindowInsetsCompat.Type.ime())
            }
            await("keyboard dismissal") {
                var hidden = false
                scenario.onActivity {
                    hidden = ViewCompat.getRootWindowInsets(it.window.decorView)?.isVisible(WindowInsetsCompat.Type.ime()) == false
                }
                true.takeIf { hidden }
            }
            press("登录")
            await("login request") { true.takeIf { "auth/login" in paths } }
            await("fixture session") { api.account.value?.uid?.takeIf { it == 8725L } }
            await("workbench after login") { true.takeIf { "submissions/me" in paths } }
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
