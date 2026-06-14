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
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import javax.inject.Inject

enum class Outcome { NONE, ACCEPT, WARNING, ERROR }

data class ScanUiState(
    val inverter: String = "INV1",
    val string: String = "STR1",
    val position: Int = 1,
    val lastSerial: String? = null,
    val lastOutcome: Outcome = Outcome.NONE,
    val lastMessage: String? = null,
    val scansToday: Int = 0,
)

@HiltViewModel
class ScanViewModel @Inject constructor(
    savedStateHandle: SavedStateHandle,
    private val repository: ScanRepository,
    private val scannerManager: ScannerManager,
) : ViewModel() {

    private val plantId: String = savedStateHandle["plantId"] ?: ""

    var ui by mutableStateOf(ScanUiState())
        private set

    val pending: StateFlow<Int> =
        repository.pendingCount().stateIn(viewModelScope, SharingStarted.Eagerly, 0)

    val recent: StateFlow<List<ScanEntity>> =
        repository.recent(plantId).stateIn(viewModelScope, SharingStarted.Eagerly, emptyList())

    init {
        // Subscribe to the unified scanner stream (DataWedge/Honeywell/HID/camera).
        scannerManager.start()
        viewModelScope.launch {
            scannerManager.events.collect { onScan(it.rawData) }
        }
    }

    fun onScan(serial: String) {
        if (serial.isBlank()) return
        viewModelScope.launch {
            val result = repository.capture(
                plantId = plantId,
                inverterCode = ui.inverter,
                stringCode = ui.string,
                positionIndex = ui.position,
                serial = serial,
                entryMethod = "bluetooth",
            )
            val outcome = when {
                result.blocked -> Outcome.ERROR
                result.anomalies.isNotEmpty() || result.warnings.isNotEmpty() -> Outcome.WARNING
                else -> Outcome.ACCEPT
            }
            val message = (result.anomalies + result.warnings).firstOrNull()?.type?.name
            ui = ui.copy(
                lastSerial = serial,
                lastOutcome = outcome,
                lastMessage = message,
                scansToday = ui.scansToday + 1,
                // Auto-advance the walk pointer on a non-blocked scan (row-walk).
                position = if (outcome == Outcome.ERROR) ui.position else ui.position + 1,
            )
        }
    }

    fun setLocation(inverter: String, string: String, position: Int) {
        ui = ui.copy(inverter = inverter, string = string, position = position)
    }

    fun syncNow(context: Context) = SyncWorker.enqueueNow(context, plantId)

    override fun onCleared() {
        scannerManager.stop()
        super.onCleared()
    }
}
