package cn.argjiemi.rubbish

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject

private val guideNames =
    linkedMapOf(
        "authors" to "写作指南",
        "policies" to "写作与发布规范",
        "help" to "论坛使用指南",
        "about" to "关于 Rubbish",
        "invite" to "一封来自 Rubbish 的邀请",
        "accessibility" to "无障碍使用",
        "agreement" to "隐私政策及用户协议",
    )

@Composable
internal fun NativeGuide(page: String, open: (String) -> Unit) {
    val context = LocalContext.current.applicationContext
    var version by remember { mutableIntStateOf(0) }
    var english by rememberSaveable { mutableStateOf(false) }
    val guides =
        readResult(context, version) {
            withContext(Dispatchers.IO) {
                context.assets.open("journal-guides.json").bufferedReader().use {
                    JSONObject(it.readText())
                }
            }
        }
    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item { Masthead(guideNames[page] ?: "使用指南", "RUBBISH") }
        when (page) {
            "authors",
            "policies",
            "help" ->
                item {
                    TextButton({ english = !english }) { Text(if (english) "中文" else "English") }
                    LoadResult(guides, "正在打开…", { version++ }) { catalog ->
                        val sections =
                            catalog.getJSONObject(page).getJSONArray(if (english) "en" else "zh")
                        for (i in 0 until sections.length()) {
                            val section = sections.getJSONArray(i)
                            Text(
                                section.getString(0),
                                style = MaterialTheme.typography.titleMedium,
                                modifier = Modifier.padding(vertical = 8.dp),
                            )
                            for (j in 1 until section.length()) Text(
                                section.getString(j),
                                modifier = Modifier.padding(bottom = 6.dp),
                            )
                            HorizontalDivider()
                        }
                    }
                }
            "about" ->
                item {
                    Text("Rubbish 是一个公开写作与讨论社区。作品进入文库，短话题和回应留在论坛。")
                    TextButton({ open("guide/policies") }) { Text("社区边界与处理") }
                    TextButton({ open("space/status") }) { Text("站点状态") }
                }
            "invite" ->
                item {
                    Text("我们邀请研究生、青年研究者和独立写作者，把失败复现、阴性结果、讽刺论文和未竟随笔带到这里。作品有稳定的归档链接，也可以在论坛里继续讨论。")
                    Button({ open("studio/new") }) { Text("打开投稿台") }
                    TextButton({ open("forum") }) { Text("进入主题论坛") }
                    TextButton({ open("home") }) { Text("浏览文库") }
                    TextButton({ open("register") }) { Text("注册账号") }
                }
            "accessibility" ->
                item {
                    Text("手机的系统字号适用于原生页面。TalkBack 可以读出表单标签、按钮和评审条目。")
                    TextButton({ open("space/paper") }) { Text("作品反馈") }
                }
            else ->
                for ((key, title) in guideNames) item {
                    OutlinedButton({
                        open(if (key == "agreement") "agreement" else "guide/$key")
                    }) {
                        Text(title)
                    }
                }
        }
    }
}
