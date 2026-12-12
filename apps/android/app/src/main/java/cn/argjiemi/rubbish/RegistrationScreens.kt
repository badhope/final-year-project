package cn.argjiemi.rubbish

import android.util.Patterns
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.autofill.ContentType
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.input.*
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import kotlinx.coroutines.delay

@Composable
internal fun AgreementScreen(api: JournalApi, accept: ((String) -> Unit)? = null) {
    var revision by remember { mutableIntStateOf(0) }
    val result = readResult(api, revision) { api.agreement() }
    Column(Modifier.fillMaxSize().padding(horizontal = 20.dp)) {
        LoadResult(result, "正在读取两份协议…", { revision++ }) { doc ->
            val blocks = remember(doc.markdown) { NativeMarkdown.blocks(doc.markdown) }
            LazyColumn(contentPadding = PaddingValues(vertical = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                item { Tr("版本 ${doc.version}", style = MaterialTheme.typography.labelMedium) }
                items(blocks) { BlockText(it) }
                if (accept != null) item {
                    Button(onClick = { accept(doc.version) }, modifier = Modifier.fillMaxWidth()) {
                        Tr("我已阅读并同意以上两份协议")
                    }
                }
            }
        }
    }
}

@Composable
private fun CredentialsField(value: String, change: (String) -> Unit, label: String, type: KeyboardType,
                             enabled: Boolean, autofill: ContentType? = null) {
    OutlinedTextField(value = value, onValueChange = change, enabled = enabled, singleLine = true,
        label = { Tr(label) }, modifier = Modifier.fillMaxWidth().semantics {
            if (autofill != null) contentType = autofill
        }, keyboardOptions = KeyboardOptions(keyboardType = type, imeAction = ImeAction.Next),
        visualTransformation = if (type == KeyboardType.Password) PasswordVisualTransformation() else VisualTransformation.None)
}

private fun validEmail(value: String) = Patterns.EMAIL_ADDRESS.matcher(value.trim()).matches()

@Composable
internal fun RegisterScreen(api: JournalApi, toLogin: () -> Unit) {
    var retry by remember { mutableIntStateOf(0) }
    val policy = readResult(api, retry) { api.registrationPolicy() }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        LoadResult(policy, "正在读取注册要求…", { retry++ }) { rules ->
            if (rules.open) RegistrationForm(api, rules, toLogin) else Notice("本站当前暂停新账号注册。")
        }
    }
}

@Composable
private fun RegistrationForm(api: JournalApi, policy: RegistrationPolicy, toLogin: () -> Unit) {
    var email by rememberSaveable { mutableStateOf("") }
    var name by rememberSaveable { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var confirmation by remember { mutableStateOf("") }
    var emailCode by remember { mutableStateOf("") }
    var invite by remember { mutableStateOf("") }
    var answer by remember { mutableStateOf("") }
    var challengeVersion by remember { mutableIntStateOf(0) }
    var accepted by rememberSaveable { mutableStateOf<String?>(null) }
    var showAgreement by rememberSaveable { mutableStateOf(false) }
    var finished by rememberSaveable { mutableStateOf(false) }
    val send = rememberFormAction()
    val submit = rememberFormAction()
    val enabled = !submit.busy && !send.busy
    var sent by rememberSaveable { mutableStateOf(android.os.Bundle()) }
    val recipient = email.trim().lowercase()
    val until = sent.getLong(recipient)
    var seconds by remember(until) { mutableIntStateOf(0) }
    LaunchedEffect(until) {
        do {
            seconds = ((until - System.currentTimeMillis() + 999) / 1000).toInt().coerceAtLeast(0)
            if (seconds > 0) delay(1000)
        } while (seconds > 0)
    }

    if (finished) {
        Tr("注册请求已处理", style = MaterialTheme.typography.headlineSmall)
        Tr(if (policy.emailDelivery && !policy.emailCode) "请查看邮箱中的验证提示，再用期刊账号登录。" else "可以返回登录，使用刚填写的账号和密码。")
        Button(onClick = toLogin) { Tr("返回登录") }
        return
    }

    CredentialsField(email, { if (it.trim().lowercase() != recipient) emailCode = ""; email = it },
        "邮箱", KeyboardType.Email, enabled, ContentType.EmailAddress)
    if (policy.emailCode) {
        CredentialsField(emailCode, { emailCode = it.filter(Char::isDigit).take(6) }, "邮箱验证码",
            KeyboardType.Number, enabled)
        TextButton(enabled = enabled && validEmail(email) && System.currentTimeMillis() >= until, onClick = {
            send.run {
                api.sendRegistrationCode(email)
                sent = android.os.Bundle(sent).apply { putLong(recipient, System.currentTimeMillis() + 60_000) }
            }
        }) { Tr(when { send.busy -> "正在发送…"; seconds > 0 -> "已发送，$seconds 秒后可重发"; else -> "发送邮箱验证码" }) }
        FormError(send.error)
    }
    CredentialsField(name, { name = it.take(100) }, "用户名（至少 3 个字符）", KeyboardType.Text, enabled, ContentType.NewUsername)
    CredentialsField(password, { password = it }, "密码（8–128 个字符）", KeyboardType.Password, enabled, ContentType.NewPassword)
    CredentialsField(confirmation, { confirmation = it }, "确认密码", KeyboardType.Password, enabled, ContentType.NewPassword)
    if (confirmation.isNotEmpty() && confirmation != password) FormError("两次输入的密码不一致。")
    if (policy.invite) CredentialsField(invite, { invite = it }, "邀请码", KeyboardType.Text, enabled)

    val challenge = if (policy.captcha) readResult(api, challengeVersion) { api.captcha() } else null
    if (challenge != null) LoadResult(challenge, "正在获取验证题…", { challengeVersion++ }) { value ->
        Tr(value.question)
        CredentialsField(answer, { answer = it }, "验证题答案", KeyboardType.Text, enabled)
        TextButton(enabled = enabled, onClick = { answer = ""; challengeVersion++ }) { Tr("换一道题") }
    }
    OutlinedButton(enabled = enabled, onClick = { showAgreement = true }, modifier = Modifier.fillMaxWidth()) {
        Tr(if (accepted == null) "阅读隐私政策和用户服务协议" else "重新阅读已同意的协议")
    }
    if (accepted != null) TextButton(enabled = enabled, onClick = { accepted = null }) { Tr("撤销同意") }
    if (showAgreement) Dialog(onDismissRequest = { showAgreement = false },
        properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(Modifier.fillMaxSize()) {
            Column(Modifier.safeDrawingPadding()) {
                TextButton(onClick = { showAgreement = false }) { Tr("关闭协议") }
                AgreementScreen(api) { version -> accepted = version; showAgreement = false }
            }
        }
    }
    FormError(submit.error)
    val blocker = when {
        !validEmail(email) -> "请先填写有效的邮箱地址。"
        policy.emailCode && emailCode.length != 6 -> "请填写 6 位邮箱验证码。"
        name.trim().length !in 3..100 -> "用户名需要 3–100 个字符。"
        password.length !in 8..128 -> "密码需要 8–128 个字符。"
        confirmation != password -> "两次输入的密码不一致。"
        policy.invite && invite.trim().length < 4 -> "请填写有效的邀请码。"
        policy.captcha && (challenge !is ResultState.Ready || answer.isBlank()) -> "请先完成验证题。"
        accepted == null -> "请先阅读并同意两份协议。"
        else -> null
    }
    // 按钮始终可点：缺什么就在点击后说清楚，避免用户面对一个不知道为什么灰掉的按钮。
    Button(enabled = enabled, modifier = Modifier.fillMaxWidth(), onClick = {
        if (blocker != null) {
            submit.error = blocker
            return@Button
        }
        val version = accepted ?: return@Button
        submit.run(onError = { e ->
            if (policy.captcha) { answer = ""; challengeVersion++ }
            if (e is ServiceError && e.status == 428) {
                accepted = null
                "协议已更新，请重新阅读并同意最新版本。"
            } else e.actionMessage()
        }) {
            api.register(email, name, password, version, emailCode.takeIf { policy.emailCode }, invite.takeIf { policy.invite },
                (challenge as? ResultState.Ready<Captcha>)?.value, answer)
            password = ""; confirmation = ""; emailCode = ""; invite = ""; finished = true
        }
    }) { Tr(if (submit.busy) "正在注册…" else "注册") }
}

@Composable
internal fun RecoveryScreen(api: JournalApi, toLogin: () -> Unit, mailToken:String?=null) {
    var reset by rememberSaveable { mutableStateOf(false) }
    var sent by rememberSaveable { mutableStateOf(false) }
    var done by rememberSaveable { mutableStateOf(false) }
    var email by rememberSaveable { mutableStateOf("") }
    var link by remember { mutableStateOf("") }
    LaunchedEffect(mailToken) { if(mailToken!=null) {
        reset=true
        link="$SITE/reset-password?token="+java.net.URLEncoder.encode(mailToken,"UTF-8")
    } }
    var password by remember { mutableStateOf("") }
    var confirmation by remember { mutableStateOf("") }
    var retry by remember { mutableIntStateOf(0) }
    val action = rememberFormAction()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)) {
        when {
            done -> {
                Tr("密码已重置", style = MaterialTheme.typography.headlineSmall)
                Button(onClick = toLogin) { Tr("用新密码登录") }
            }
            reset -> {
                Tr("把官方邮件里的重置链接粘贴到这里。")
                CredentialsField(link, { link = it }, "重置链接", KeyboardType.Uri, !action.busy)
                if (link.isNotBlank() && resetToken(link) == null) FormError("请粘贴本站邮件中的完整重置链接。")
                CredentialsField(password, { password = it }, "新密码（8–128 个字符）", KeyboardType.Password,
                    !action.busy, ContentType.NewPassword)
                CredentialsField(confirmation, { confirmation = it }, "确认新密码", KeyboardType.Password,
                    !action.busy, ContentType.NewPassword)
                if (confirmation.isNotEmpty() && confirmation != password) FormError("两次输入的密码不一致。")
                Button(enabled = !action.busy && resetToken(link) != null && password.length in 8..128 && confirmation == password,
                    onClick = {
                        val token = resetToken(link) ?: return@Button
                        action.run { api.resetPassword(token, password); link = ""; password = ""; confirmation = ""; done = true }
                    }) { Tr(if (action.busy) "正在提交…" else "更新密码") }
                TextButton(enabled = !action.busy, onClick = { action.error = ""; reset = false }) { Tr("返回重置邮件") }
            }
            else -> {
                val rules = readResult(api, retry) { api.registrationPolicy() }
                LoadResult(rules, "正在检查邮件服务…", { retry++ }) { policy ->
                    if (!policy.emailDelivery) Notice("本站暂未开放自助重置邮件，请联系站务。")
                    else if (sent) Tr("如果该邮箱已注册，请到邮箱查看重置链接。")
                    else {
                        CredentialsField(email, { email = it }, "注册邮箱", KeyboardType.Email, !action.busy, ContentType.EmailAddress)
                        Button(enabled = validEmail(email) && !action.busy, onClick = {
                            action.run { api.requestPasswordReset(email); sent = true }
                        }) { Tr(if (action.busy) "正在发送…" else "发送重置邮件") }
                    }
                }
                TextButton(enabled = !action.busy, onClick = { action.error = ""; reset = true }) { Tr("我已收到重置链接") }
            }
        }
        FormError(action.error)
    }
}
