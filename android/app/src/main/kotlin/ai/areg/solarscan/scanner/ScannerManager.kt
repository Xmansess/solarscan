package ai.areg.solarscan.scanner

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.os.Build
import android.os.SystemClock
import androidx.core.content.ContextCompat
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.asSharedFlow
import javax.inject.Inject
import javax.inject.Singleton

enum class ScannerSource { DATAWEDGE, HONEYWELL, HID, CAMERA, MANUAL, NONE }

data class ScanEvent(
    val rawData: String,
    val symbology: String?,
    val source: ScannerSource,
    val timestamp: Long = SystemClock.elapsedRealtime(),
)

/**
 * Unified scanner input. Auto-detects the integration at startup (PRD §6.5) and emits
 * a single [ScanEvent] stream that the scan screen subscribes to — no focus stealing for
 * intent-based scanners. HID, camera (ML Kit) and manual entry feed the same stream via
 * [emit]. The DataWedge profile must be configured to broadcast to [DATAWEDGE_ACTION].
 */
@Singleton
class ScannerManager @Inject constructor(
    @ApplicationContext private val context: Context,
) {
    private val _events = MutableSharedFlow<ScanEvent>(replay = 0, extraBufferCapacity = 128)
    val events: SharedFlow<ScanEvent> = _events.asSharedFlow()

    var activeSource: ScannerSource = ScannerSource.NONE
        private set

    private var receiver: BroadcastReceiver? = null

    fun detectSource(): ScannerSource {
        val pm = context.packageManager
        return when {
            isInstalled(pm, "com.symbol.datawedge") -> ScannerSource.DATAWEDGE
            Build.MANUFACTURER.contains("Honeywell", ignoreCase = true) ||
                isInstalled(pm, "com.honeywell.decode") -> ScannerSource.HONEYWELL
            else -> ScannerSource.HID
        }
    }

    fun start() {
        activeSource = detectSource()
        when (activeSource) {
            ScannerSource.DATAWEDGE ->
                registerReceiver(DATAWEDGE_ACTION) { it.getStringExtra(DATAWEDGE_DATA) to it.getStringExtra(DATAWEDGE_LABEL) }
            ScannerSource.HONEYWELL ->
                registerReceiver(HONEYWELL_ACTION) { it.getStringExtra(HONEYWELL_DATA) to it.getStringExtra(HONEYWELL_SYMBOLOGY) }
            else -> Unit // HID is captured by a focusable hidden field in the scan screen.
        }
    }

    fun stop() {
        receiver?.let { runCatching { context.unregisterReceiver(it) } }
        receiver = null
    }

    /** Feed a scan from HID capture, the ML Kit camera, or manual entry. */
    fun emit(rawData: String, source: ScannerSource, symbology: String? = null) {
        if (rawData.isNotBlank()) _events.tryEmit(ScanEvent(rawData.trim(), symbology, source))
    }

    private fun registerReceiver(action: String, extract: (Intent) -> Pair<String?, String?>) {
        stop()
        val r = object : BroadcastReceiver() {
            override fun onReceive(c: Context?, intent: Intent?) {
                intent ?: return
                val (data, sym) = extract(intent)
                if (!data.isNullOrBlank()) {
                    _events.tryEmit(ScanEvent(data.trim(), sym, activeSource))
                }
            }
        }
        ContextCompat.registerReceiver(
            context, r, IntentFilter(action), ContextCompat.RECEIVER_EXPORTED,
        )
        receiver = r
    }

    private fun isInstalled(pm: PackageManager, pkg: String): Boolean =
        runCatching { pm.getPackageInfo(pkg, 0); true }.getOrDefault(false)

    companion object {
        // DataWedge profile must target this action with the standard extras.
        const val DATAWEDGE_ACTION = "ai.areg.solarscan.SCAN"
        const val DATAWEDGE_DATA = "com.symbol.datawedge.data_string"
        const val DATAWEDGE_LABEL = "com.symbol.datawedge.label_type"
        const val HONEYWELL_ACTION = "com.honeywell.intent.action.SCANNER_DATA"
        const val HONEYWELL_DATA = "data"
        const val HONEYWELL_SYMBOLOGY = "codeId"
    }
}
