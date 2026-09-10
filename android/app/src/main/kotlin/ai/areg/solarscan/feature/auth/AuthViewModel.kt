package ai.areg.solarscan.feature.auth

import ai.areg.solarscan.core.SecureStore
import ai.areg.solarscan.data.remote.ApiService
import ai.areg.solarscan.data.remote.DevLoginRequest
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class AuthViewModel @Inject constructor(
    private val api: ApiService,
    private val secureStore: SecureStore,
) : ViewModel() {

    var email by mutableStateOf(secureStore.lastEmail ?: "admin@example.com")
    var role by mutableStateOf("technician")
    var error by mutableStateOf<String?>(null)
    var busy by mutableStateOf(false)

    fun login(onDone: () -> Unit) {
        viewModelScope.launch {
            busy = true
            error = null
            try {
                val resp = api.devLogin(DevLoginRequest(email, role))
                secureStore.token = resp.access_token
                secureStore.lastEmail = email
                onDone()
            } catch (e: Exception) {
                // Offline / server down: if a previous session is cached, enter anyway
                // and reuse the saved token (PRD §1.1 offline login, 14-day window).
                if (secureStore.token != null) {
                    onDone()
                } else {
                    error = "Can't reach the server, and no saved login. " +
                        "Connect once to sign in, then it works offline."
                }
            } finally {
                busy = false
            }
        }
    }
}
