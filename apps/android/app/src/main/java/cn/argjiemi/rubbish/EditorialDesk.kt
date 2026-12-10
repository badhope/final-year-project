package cn.argjiemi.rubbish

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import org.json.JSONObject

private val stages =
    linkedMapOf(
        "to_assign" to "待指派",
        "in_review" to "评审中",
        "rework" to "修改中",
        "to_decide" to "待裁决",
        "decided" to "已决定",
    )

@Composable
internal fun EditorialDesk(
    api: JournalApi,
    identity: SiteIdentity,
    catalog: SiteCatalog,
    recordId: Long?,
    open: (String) -> Unit,
) {
    val owner = identity.uid
    var refresh by remember { mutableIntStateOf(0) }
    val data =
        readResult(recordId, refresh) {
            if (recordId == null)
                api.jsonOperation("editor/workbench", owner).getJSONObject("columns")
            else api.jsonOperation("submissions/$recordId", owner)
        }
    var stage by rememberSaveable { mutableStateOf("to_assign") }
    LoadResult(data, "正在打开编辑工作台…", { refresh++ }) { json ->
        LazyColumn(
            Modifier.fillMaxSize(),
            contentPadding = PaddingValues(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item {
                Masthead(if (recordId == null) "编辑工作台" else json.string("title"), "RUBBISH  /  编辑")
                TextButton({ refresh++ }) { Text("刷新进度") }
            }
            if (recordId == null) {
                item {
                    NativeChoice(
                        "稿件阶段",
                        stage,
                        stages.map { (key, label) ->
                            key to "$label（${json.optJSONObject(key)?.optInt("count") ?: 0}）"
                        },
                    ) {
                        stage = it
                    }
                }
                val rows = json.optJSONObject(stage)?.optJSONArray("items")?.rows { it }.orEmpty()
                if (rows.isEmpty()) item { Notice("这个阶段暂时没有稿件。") }
                items(rows, key = { it.getLong("submission_id") }) { row ->
                    ListItem(
                        headlineContent = { Text(row.string("title")) },
                        supportingContent = {
                            Text(
                                listOf(
                                        row.string("discipline"),
                                        workflowStatus(row.string("status")),
                                    )
                                    .filter(String::isNotBlank)
                                    .joinToString(" · ")
                            )
                        },
                        modifier =
                            Modifier.clickable { open("editor/" + row.getLong("submission_id")) },
                    )
                    HorizontalDivider()
                }
                item { OutlinedButton({ open("space/editor") }) { Text("全部编辑功能") } }
            } else {
                item {
                    Text(
                        listOf(json.string("discipline"), workflowStatus(json.string("status")))
                            .filter(String::isNotBlank)
                            .joinToString(" · ")
                    )
                    if (json.string("abstract").isNotBlank())
                        Text(json.string("abstract"), modifier = Modifier.padding(vertical = 8.dp))
                    ManuscriptDownloadButtons(recordId, open, source = true)
                }
                val related =
                    listOf(
                        "GET" to "submissions/{submission_id}/timeline",
                        "GET" to "submissions/{submission_id}/reports",
                        "POST" to "submissions/{submission_id}/triage",
                        "GET" to "submissions/reviewer-candidates",
                        "GET" to "submissions/{submission_id}/assignments",
                        "POST" to "submissions/{submission_id}/assignments",
                        "POST" to "review/submissions/{submission_id}/assign",
                        "GET" to "review/submissions/{submission_id}/matrix",
                        "POST" to "review/submissions/{submission_id}/adjudicate",
                        "POST" to "submissions/{submission_id}/rework",
                        "PATCH" to "submissions/{submission_id}/decision",
                        "GET" to "submissions/{submission_id}/versions",
                    )
                for ((method, path) in related) {
                    val action = catalog.find(method, path) ?: continue
                    if (identity.allows(action.role))
                        item {
                            OutlinedButton({
                                open(action.route(JSONObject().put("submission_id", recordId)))
                            }) {
                                Text(action.title)
                            }
                        }
                }
            }
        }
    }
}

@Composable
internal fun ManagementDesk(who: SiteIdentity, catalog: SiteCatalog, open: (String) -> Unit) {
    val work =
        listOf(
            "staffcontent" to "内容、公告与申诉",
            "moderate" to "核验与举报",
            "people" to "成员与角色",
            "economy" to "贡献值与兑换",
            "issueplan" to "卷期与发布",
            "system" to "设置、运行状态与审计",
        )
    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(18.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        item { Masthead("管理后台", "RUBBISH  /  站务") }
        for ((module, title) in work) {
            val actions =
                catalog.modules
                    .find { it.key == module }
                    ?.actions
                    ?.filter { who.allows(it.role) }
                    .orEmpty()
            if (actions.isEmpty()) continue
            item {
                ElevatedCard(Modifier.fillMaxWidth()) {
                    Column(
                        Modifier.padding(14.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        Text(title, style = MaterialTheme.typography.titleMedium)
                        for (action in
                            actions
                                .filter { !it.changes && it.pathKeys.isEmpty() && !it.downloads }
                                .take(2)) TextButton({ open(action.route()) }) {
                            Text(action.title)
                        }
                        OutlinedButton({ open("space/$module") }) {
                            Text("进入" + title.substringBefore("、").substringBefore("与"))
                        }
                    }
                }
            }
        }
    }
}
