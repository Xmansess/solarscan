package ai.areg.solarscan.feature.plant

import ai.areg.solarscan.core.SecureStore
import ai.areg.solarscan.data.remote.ApiService
import ai.areg.solarscan.data.remote.PlantDto
import ai.areg.solarscan.data.repository.ScanRepository
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.squareup.moshi.Moshi
import com.squareup.moshi.Types
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class PlantPickerViewModel @Inject constructor(
    private val api: ApiService,
    private val repository: ScanRepository,
    private val secureStore: SecureStore,
    moshi: Moshi,
) : ViewModel() {

    private val plantsAdapter =
        moshi.adapter<List<PlantDto>>(Types.newParameterizedType(List::class.java, PlantDto::class.java))

    var plants by mutableStateOf<List<PlantDto>>(emptyList())
    var loading by mutableStateOf(true)
    var error by mutableStateOf<String?>(null)
    var offline by mutableStateOf(false)

    init {
        load()
    }

    fun load() {
        viewModelScope.launch {
            loading = true
            error = null
            offline = false
            try {
                val list = api.plants()
                plants = list
                secureStore.cachedPlantsJson = plantsAdapter.toJson(list)
            } catch (e: Exception) {
                // Offline / server down -> fall back to the cached list.
                val cached = secureStore.cachedPlantsJson
                    ?.let { runCatching { plantsAdapter.fromJson(it) }.getOrNull() }
                if (!cached.isNullOrEmpty()) {
                    plants = cached
                    offline = true
                    error = "Offline — showing cached plants"
                } else {
                    error = "Offline and no cached plants yet. Connect once to load them."
                }
            } finally {
                loading = false
            }
        }
    }

    /** Cache the plant config when online; offline keeps the previously cached config. */
    fun select(plantId: String, onDone: () -> Unit) {
        viewModelScope.launch {
            runCatching { repository.cachePlantConfig(plantId) }
            onDone()
        }
    }
}
