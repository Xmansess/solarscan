package ai.areg.solarscan

import ai.areg.solarscan.feature.auth.LoginScreen
import ai.areg.solarscan.feature.plant.PlantPickerScreen
import ai.areg.solarscan.feature.scan.ScanScreen
import ai.areg.solarscan.ui.theme.SolarScanTheme
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { SolarScanTheme { AppRoot() } }
    }
}

@Composable
fun AppRoot() {
    val nav = rememberNavController()
    NavHost(navController = nav, startDestination = "login") {
        composable("login") {
            LoginScreen(onLoggedIn = {
                nav.navigate("plants") { popUpTo("login") { inclusive = true } }
            })
        }
        composable("plants") {
            PlantPickerScreen(onPlantSelected = { id -> nav.navigate("scan/$id") })
        }
        composable("scan/{plantId}") { entry ->
            ScanScreen(plantId = entry.arguments?.getString("plantId").orEmpty())
        }
    }
}
