package cn.argjiemi.rubbish

import android.content.Context
import android.content.ContextWrapper
import android.content.SharedPreferences
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.util.UUID
import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class DeviceStorageTest {
    private val target = InstrumentationRegistry.getInstrumentation().targetContext
    private val prefix = "reader-test-" + UUID.randomUUID()
    private val context = object : ContextWrapper(target) {
        override fun getSharedPreferences(name: String, mode: Int): SharedPreferences =
            target.getSharedPreferences("$prefix-$name", mode)
    }
    @After fun removeTestPreferences() {
        target.deleteSharedPreferences("$prefix-account")
        target.deleteSharedPreferences("$prefix-reading")
    }

    @Test fun encryptedSessionCanBeReopenedAndCleared() {
        val session=Session(7, "fixture", "example-device-access", "example-device-refresh")
        val store=SecureStore(context)
        store.write(session)
        val atRest=context.getSharedPreferences("account", Context.MODE_PRIVATE).getString("session", null)
        assertNotNull(atRest)
        assertFalse(atRest!!.contains(session.access))
        assertFalse(atRest.contains(session.refresh))
        val reopened=SecureStore(context)
        assertEquals(session, reopened.read())
        reopened.write(null)
        assertNull(SecureStore(context).read())
    }

    @Test fun bookmarksArePerAccountAndPaletteSurvivesReopening() {
        val storage=LibraryStore(context)
        val reference=Bookmark(337, "测试作品", "甲、乙")
        storage.save(7, listOf(reference))
        storage.setPalette("靛蓝")
        val reopened=LibraryStore(context)
        assertEquals(listOf(reference), reopened.load(7))
        assertTrue(reopened.load(8).isEmpty())
        assertEquals("靛蓝", reopened.palette())
        reopened.save(7, emptyList())
        assertTrue(LibraryStore(context).load(7).isEmpty())
    }
}
