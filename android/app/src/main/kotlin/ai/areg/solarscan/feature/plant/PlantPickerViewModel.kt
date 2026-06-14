package ai.areg.solarscan.feature.plant

import ai.areg.solarscan.data.remote.ApiService
import ai.areg.solarscan.data.remote.PlantDto
import ai.areg.solarscan.data.repository.ScanRepository
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class PlantPickerViewModel @Inject constructor(
    private val api: ApiService,
    private val repository: ScanRepository,
) : ViewModel() {

    var plants by mutableStateOf<List<PlantDto>>(emptyList())
    var loading by mutableStateOf(true)
    var error by mutableStateOf<String?>(null)

    init {
        load()
    }

    fun load() {
        viewModelScope.launch {
            loading = true
            error = null
            try {
                plants = api.plants()
            } catch (e: Exception) {
                error = e.message ?: "Could not load plants"
            } finally {
                loading = false
            }
        }
    }

    /** Cache the plant config locally (enables offline validation) before scanning. */
    fun select(plantId: String, onDone: () -> Unit) {
        viewModelScope.launch {
            runCatching { repository.cachePlantConfig(plantId) }
            onDone()
        }
    }
}
