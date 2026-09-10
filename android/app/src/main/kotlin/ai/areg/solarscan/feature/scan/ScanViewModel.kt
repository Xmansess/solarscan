package ai.areg.solarscan.feature.scan

import ai.areg.solarscan.data.local.ScanEntity
import ai.areg.solarscan.data.repository.ScanRepository
import ai.areg.solarscan.data.sync.SyncWorker
import ai.areg.solarscan.scanner.ScannerManager
import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

enum class Outcome { NONE, ACCEPT, WARNING, ERROR }

data class ScanUiState(
    val inverter: String = "INV1",
    val string: String = "STR1",
    val position: Int = 1,
    val panelsPerString: Int = 26,
    val lastSerial: String? = null,
    val lastOutcome: Outcome = Outcome.NONE,
    val lastMessage: String? = null,
    val scansToday: Int = 0,
)

/** Shift the trailing number of a code, e.g. STR1 -> STR2, INV9 -> INV10, INV2 -> INV1. */
private fun bumpNumber(code: String, delta: Int = 1): String {
    val match = Regex("^(.*?)(\\d+)$").find(code) ?: return code
    val (prefix, num) = match.destructured
    return "$prefix${(num.toInt() + delta).coerceAtLeast(1)}"
}

@OptIn(ExperimentalCoroutinesApi::class)
@HiltViewModel
class ScanViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val repository: ScanRepository,
    private val scannerManager: ScannerManager,
) : ViewModel() {

    private val plantId: String = savedStateHandle["plantId"] ?: ""

    var ui by mutableStateOf(ScanUiState())
        private set

    private val locationFlow = MutableStateFlow(ui.inverter to ui.string)

    val pending: StateFlow<Int> =
        repository.pendingCount().stateIn(viewModelScope, SharingStarted.Eagerly, 0)

    val stringScans: StateFlow<List<ScanEntity>> =
        locationFlow
            .flatMapLatest { (inv, str) -> repository.stringScans(plantId, inv, str) }
            .stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())

    init {
        scannerManager.start()
        viewModelScope.launch {
            scannerManager.events.collect { onScan(it.rawData) }
        }
    }

    fun onScan(serial: String) {
        val value = serial.trim()
        if (value.isBlank()) return

        // Snapshot the target slot, then advance the pointer IMMEDIATELY so every Enter moves
        // on — even while the previous scan is still saving/validating, and regardless of outcome.
        val inv = ui.inverter
        val str = ui.string
        val pos = ui.position
        val next = pos + 1
        ui = if (next > ui.panelsPerString) {
            val nextStr = bumpNumber(str) // string finished -> next string, position 1
            locationFlow.value = inv to nextStr
            ui.copy(string = nextStr, position = 1)
        } else {
            ui.copy(position = next)
        }

        viewModelScope.launch {
            try {
                val result = repository.capture(
                    plantId = plantId,
                    inverterCode = inv,
                    stringCode = str,
                    positionIndex = pos,
                    serial = value,
                    entryMethod = "bluetooth",
                )
                val outcome = when {
                    result.blocked -> Outcome.ERROR
                    result.anomalies.isNotEmpty() || result.warnings.isNotEmpty() -> Outcome.WARNING
                    else -> Outcome.ACCEPT
                }
                ui = ui.copy(
                    lastSerial = value,
                    lastOutcome = outcome,
                    lastMessage = (result.anomalies + result.warnings).firstOrNull()?.type?.name,
                    scansToday = ui.scansToday + 1,
                )
            } catch (e: Exception) {
                ui = ui.copy(lastOutcome = Outcome.ERROR, lastMessage = e.message ?: "scan failed")
            }
        }
    }

    fun setLocation(inverter: String, string: String) {
        ui = ui.copy(inverter = inverter, string = string, position = 1)
        locationFlow.value = inverter to string
    }

    fun setPosition(position: Int) {
        ui = ui.copy(position = position.coerceAtLeast(1))
    }

    fun setPanelsPerString(count: Int) {
        ui = ui.copy(panelsPerString = count.coerceIn(1, 100))
    }

    fun nextInverter() {
        setLocation(bumpNumber(ui.inverter, 1), "STR1")
    }

    fun previousInverter() {
        setLocation(bumpNumber(ui.inverter, -1), "STR1")
    }

    fun editPosition(position: Int, serial: String) {
        if (serial.isBlank()) return
        viewModelScope.launch {
            repository.editPosition(plantId, ui.inverter, ui.string, position, serial.trim())
        }
    }

    fun clearPosition(position: Int) {
        viewModelScope.launch {
            repository.clearPosition(plantId, ui.inverter, ui.string, position)
        }
    }

    /** Build the on-device block CSV (filename, content) for the whole plant. */
    suspend fun buildBlockCsv(): Pair<String, String> =
        "plant_block.csv" to OnDeviceExporter.blockCsv(repository.allScans(plantId))

    /** Build the on-device flat CSV (filename, content) for the whole plant. */
    suspend fun buildFlatCsv(): Pair<String, String> =
        "plant_flat.csv" to OnDeviceExporter.flatCsv(repository.allScans(plantId))

    fun syncNow(context: Context) = SyncWorker.enqueueNow(context, plantId)

    override fun onCleared() {
        scannerManager.stop()
        super.onCleared()
    }
}
