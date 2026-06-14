package ai.areg.solarscan.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val Brand = Color(0xFF1F4E79)

// Daylight-readability palette: high contrast, bold (PRD §6.2). Dark scheme for night/indoor.
private val LightColors = lightColorScheme(
    primary = Brand,
    onPrimary = Color.White,
    background = Color.White,
    onBackground = Color(0xFF0F172A),
)

private val DarkColors = darkColorScheme(
    primary = Color(0xFF8FB6DE),
    background = Color(0xFF0B1220),
)

@Composable
fun SolarScanTheme(
    useDarkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit,
) {
    MaterialTheme(
        colorScheme = if (useDarkTheme) DarkColors else LightColors,
        content = content,
    )
}
