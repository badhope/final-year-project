package cn.argjiemi.rubbish

import android.content.Context
import androidx.core.content.edit
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec
import org.json.JSONObject

class SecureStore(context: Context) : SessionStore {
    private val prefs = context.getSharedPreferences("account", Context.MODE_PRIVATE)
    private val alias = "rubbish.android.session.v1"
    private val keys = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }

    private fun key(): SecretKey {
        (keys.getKey(alias, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(alias,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
        return generator.generateKey()
    }

    override fun read(): Session? {
        val encoded = prefs.getString("session", null) ?: return null
        return try {
            val (iv, encrypted) = encoded.split('.', limit = 2)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, Base64.decode(iv, Base64.NO_WRAP)))
            Session.from(JSONObject(String(cipher.doFinal(Base64.decode(encrypted, Base64.NO_WRAP)), Charsets.UTF_8)))
        } catch (_: Exception) {
            prefs.edit { remove("session") }
            null
        }
    }

    // The KTX edit extension discards commit()'s result; callers must know if a session failed to persist.
    @android.annotation.SuppressLint("UseKtx")
    override fun write(session: Session?) {
        val edit = prefs.edit()
        if (session == null) {
            edit.remove("session")
        } else {
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.ENCRYPT_MODE, key())
            val encrypted = cipher.doFinal(session.toJson().toString().toByteArray(Charsets.UTF_8))
            edit.putString("session", Base64.encodeToString(cipher.iv, Base64.NO_WRAP) + "." +
                Base64.encodeToString(encrypted, Base64.NO_WRAP))
        }
        check(edit.commit()) { "Unable to persist session" }
    }
}
