package ai.areg.solarscan.feature.scan

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.hilt.navigation.compose.hiltViewModel

@Composable
fun ScanScreen(plantId: String, vm: ScanViewModel = hiltViewModel()) {
    val context = LocalContext.current
    val pending by vm.pending.collectAsState()
    val recent by vm.recent.collectAsState()
    var manual by remember { mutableStateOf("") }

    // Full-screen flash colour for the most recent scan outcome (PRD §6.2).
    val flash = when (vm.ui.lastOutcome) {
        Outcome.ACCEPT -> Color(0xFF16A34A)
        Outcome.WARNING -> Color(0xFFF59E0B)
        Outcome.ERROR -> Color(0xFFDC2626)
        Outcome.NONE -> MaterialTheme.colorScheme.surface
    }

    Column(
        modifier = Modifier.fillMaxSize().background(flash.copy(alpha = 0.08f)).padding(16.dp),
    ) {
        // Sync status pill: pending-upload count + manual Sync now.
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("$pending pending upload", style = MaterialTheme.typography.bodyMedium)
            Button(onClick = { vm.syncNow(context) }) { Text("Sync now") }
        }

        // Next expected position — the most prominent element.
        Card(modifier = Modifier.fillMaxWidth().padding(vertical = 16.dp)) {
            Column(modifier = Modifier.padding(20.dp)) {
                Text("Next position", style = MaterialTheme.typography.labelMedium)
                Text(
                    "${vm.ui.inverter} / ${vm.ui.string} — Position ${vm.ui.position}",
                    fontSize = 26.sp,
                    fontWeight = FontWeight.Bold,
                )
                Text("Scans today: ${vm.ui.scansToday}", modifier = Modifier.padding(top = 8.dp))
                vm.ui.lastSerial?.let {
                    Text(
                        "Last: $it — ${vm.ui.lastOutcome}${vm.ui.lastMessage?.let { m -> " ($m)" } ?: ""}",
                        color = flash,
                        fontWeight = FontWeight.SemiBold,
                        modifier = Modifier.padding(top = 8.dp),
                    )
                }
            }
        }

        // Manual entry also captures HID keyboard-wedge scanners (submit on Enter/Done).
        OutlinedTextField(
            value = manual,
            onValueChange = { manual = it },
            label = { Text("Serial (scan or type)") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
            keyboardActions = KeyboardActions(onDone = {
                vm.onScan(manual.trim())
                manual = ""
            }),
            modifier = Modifier.fillMaxWidth(),
        )

        Text(
            "Recent scans",
            style = MaterialTheme.typography.titleSmall,
            modifier = Modifier.padding(top = 16.dp),
        )
        LazyColumn(modifier = Modifier.fillMaxWidth()) {
            items(recent) { scan ->
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 6.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text(scan.serial, style = MaterialTheme.typography.bodyMedium)
                    Text(
                        if (scan.synced) "synced" else "pending",
                        style = MaterialTheme.typography.bodySmall,
                        color = if (scan.synced) Color(0xFF16A34A) else Color(0xFFF59E0B),
                    )
                }
            }
        }
    }
}
