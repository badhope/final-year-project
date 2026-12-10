package cn.argjiemi.rubbish

import android.os.Build
import android.os.SystemClock
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.credentials.*
import androidx.credentials.exceptions.*
import kotlinx.coroutines.delay
import org.json.JSONObject

private fun credentialMessage(e: Exception) =
    when (e) {
        is GetCredentialCancellationException,
        is CreateCredentialCancellationException -> "已取消。"
        is NoCredentialException -> "设备上没有与这个账号匹配的通行密钥。"
        is GetCredentialException,
        is CreateCredentialException -> "系统凭据提供方未能完成验证。请核对设备锁屏和凭据设置。"
        is IllegalArgumentException -> e.message.orEmpty()
        else -> e.actionMessage()
    }

@Composable
internal fun OtherSignIn(api: JournalApi, identifier: String, onResult: (LoginResult) -> Unit) {
    val ctx = LocalContext.current
    val capabilities =
        readResult(api, "login-choices") {
            api.jsonOperation("capabilities", api.account.value?.uid)
        }
    val ready = (capabilities as? ResultState.Ready)?.value
    val action = rememberFormAction()
    var emailMode by rememberSaveable { mutableStateOf(false) }
    var email by rememberSaveable { mutableStateOf("") }
    var code by remember { mutableStateOf("") }
    var sent by rememberSaveable { mutableStateOf("") }
    var deadline by rememberSaveable { mutableLongStateOf(0) }
    var seconds by remember { mutableIntStateOf(0) }
    LaunchedEffect(deadline) {
        do {
            seconds =
                ((deadline - SystemClock.elapsedRealtime() + 999) / 1000).toInt().coerceAtLeast(0)
            if (seconds > 0) delay(500)
        } while (seconds > 0)
    }
    if (ready?.optBoolean("email_delivery") != false) {
        TextButton({ emailMode = !emailMode }, enabled = !action.busy) {
            Text(if (emailMode) "收起邮箱验证码登录" else "使用邮箱验证码登录")
        }
        if (emailMode) {
            NativeText("注册邮箱", email, !action.busy) { email = it }
            OutlinedButton(
                {
                    action.run {
                        api.publicPost(
                            "auth/email-code/request",
                            JSONObject().put("email", email.trim()),
                        )
                        sent = email.trim()
                        deadline = SystemClock.elapsedRealtime() + 60_000
                    }
                },
                enabled =
                    !action.busy &&
                        seconds == 0 &&
                        android.util.Patterns.EMAIL_ADDRESS.matcher(email.trim()).matches(),
            ) {
                Text(if (seconds > 0) "$seconds 秒后可重发" else "发送登录验证码")
            }
            if (sent == email.trim() && sent.isNotBlank()) {
                NativeText("邮箱验证码", code, !action.busy, number = true) { code = it }
                Button(
                    { action.run { onResult(api.verifyEmailCode(sent, code)) } },
                    enabled = !action.busy && code.matches(Regex("[0-9]{6}")),
                ) {
                    Text("用邮箱验证码登录")
                }
            }
        }
    }
    if (Build.VERSION.SDK_INT >= 28 && ready?.optBoolean("android_passkeys") == true) {
        TextButton(
            {
                action.run(::credentialMessage) {
                    val owner = api.account.value?.uid
                    val name = identifier.trim()
                    val opts =
                        api.publicPost(
                            "auth/webauthn/authenticate/begin",
                            JSONObject().put("username", name),
                        )
                    val response =
                        CredentialManager.create(ctx)
                            .getCredential(
                                ctx,
                                GetCredentialRequest(listOf(GetPublicKeyCredentialOption(opts))),
                            )
                    val credential =
                        response.credential as? PublicKeyCredential
                            ?: throw IllegalArgumentException("没有可用的通行密钥。")
                    onResult(
                        api.finishPasskeyLogin(
                            owner,
                            name,
                            JSONObject(credential.authenticationResponseJson),
                        )
                    )
                }
            },
            enabled = !action.busy && identifier.isNotBlank(),
        ) {
            Text("使用通行密钥登录")
        }
    }
    FormError(action.error)
}

@Composable
internal fun EnrollPasskey(api: JournalApi, owner: Long) {
    val ctx = LocalContext.current
    val action = rememberFormAction()
    var revision by remember { mutableIntStateOf(0) }
    val available =
        readResult(owner, revision) {
            api.jsonOperation("capabilities", owner).optBoolean("android_passkeys")
        }
    var label by rememberSaveable { mutableStateOf("") }
    var pwd by remember { mutableStateOf("") }
    var code by remember { mutableStateOf("") }
    var backup by remember { mutableStateOf(false) }
    var success by remember { mutableStateOf(false) }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("添加通行密钥", style = MaterialTheme.typography.headlineSmall)
        LoadResult(available, "正在核对服务状态…", { revision++ }) { enabled ->
            if (!enabled || Build.VERSION.SDK_INT < 28) Notice("当前站点或设备尚未启用安卓通行密钥。")
            else if (success) Text("通行密钥已登记。")
            else {
                NativeText("设备名称", label, !action.busy) { label = it }
                NativeText("当前密码", pwd, !action.busy, secret = true) { pwd = it }
                Tick("使用两步验证恢复码", backup, !action.busy) {
                    backup = it
                    code = ""
                }
                NativeText(
                    if (backup) "恢复码" else "两步验证码（已启用时必填）",
                    code,
                    !action.busy,
                    secret = true,
                ) {
                    code = it
                }
                Button(
                    {
                        action.run(::credentialMessage) {
                            val opts =
                                api.jsonOperation("auth/webauthn/register/begin", owner, "POST")
                                    .toString()
                            val response =
                                CredentialManager.create(ctx)
                                    .createCredential(ctx, CreatePublicKeyCredentialRequest(opts))
                                    as? CreatePublicKeyCredentialResponse
                                    ?: throw IllegalArgumentException("系统凭据服务未返回登记结果。")
                            val data =
                                JSONObject()
                                    .put(
                                        "credential",
                                        JSONObject(response.registrationResponseJson),
                                    )
                                    .put("name", label.trim().ifBlank { "Android" })
                                    .put("password", pwd)
                                    .apply { setText(if (backup) "backup_code" else "code", code) }
                            api.jsonOperation(
                                "auth/webauthn/register/complete",
                                owner,
                                "POST",
                                data,
                            )
                            pwd = ""
                            code = ""
                            success = true
                        }
                    },
                    enabled = !action.busy && pwd.isNotBlank(),
                ) {
                    Text("验证并登记")
                }
            }
        }
        FormError(action.error)
    }
}
