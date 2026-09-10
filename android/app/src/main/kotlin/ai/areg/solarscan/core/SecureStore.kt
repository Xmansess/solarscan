package ai.areg.solarscan.core

import android.content.Context
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import dagger.hilt.android.qualifiers.ApplicationContext
import javax.inject.Inject
import javax.inject.Singleton

/**
 * AES-256 encrypted storage for the access token, offline PIN hash, and the SQLCipher
 * passphrase (PRD §2 — EncryptedSharedPreferences for tokens/small secrets).
 */
@Singleton
class SecureStore @Inject constructor(@ApplicationContext context: Context) {

    private val prefs = EncryptedSharedPreferences.create(
        context,
        "solarscan_secure",
        MasterKey.Builder(context).setKeyScheme(MasterKey.KeyScheme.AES256_GCM).build(),
        EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
        EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
    )

    var token: String?
        get() = prefs.getString("token", null)
        set(value) = prefs.edit().putString("token", value).apply()

    var lastEmail: String?
        get() = prefs.getString("email", null)
        set(value) = prefs.edit().putString("email", value).apply()

    /** Cached plant list JSON so the picker works with no server / no internet. */
    var cachedPlantsJson: String?
        get() = prefs.getString("cached_plants", null)
        set(value) = prefs.edit().putString("cached_plants", value).apply()

    /** Stable random passphrase for the SQLCipher database, generated once. */
    fun databasePassphrase(): ByteArray {
        val existing = prefs.getString("db_passphrase", null)
        if (existing != null) return existing.toByteArray()
        val generated = java.util.UUID.randomUUID().toString() + java.util.UUID.randomUUID().toString()
        prefs.edit().putString("db_passphrase", generated).apply()
        return generated.toByteArray()
    }
}
