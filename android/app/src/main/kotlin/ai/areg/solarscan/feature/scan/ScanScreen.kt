package ai.areg.solarscan.feature.scan

import android.content.Context
import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.key.Key
import androidx.compose.ui.input.key.KeyEventType
import androidx.compose.ui.input.key.key
import androidx.compose.ui.input.key.onPreviewKeyEvent
import androidx.compose.ui.input.key.type
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.FileProvider
import androidx.hilt.navigation.compose.hiltViewModel
import kotlinx.coroutines.launch
import java.io.File

private fun shareCsv(context: Context, filename: String, content: String) {
    val dir = File(context.cacheDir, "exports").apply { mkdirs() }
    val file = File(dir, filename)
    file.writeText(content)
    val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = "text/csv"
        putExtra(Intent.EXTRA_STREAM, uri)
        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }
    context.startActivity(Intent.createChooser(intent, "Share export"))
}

@Composable
fun ScanScreen(plantId: String, vm: ScanViewModel = hiltViewModel()) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val pending by vm.pending.collectAsState()
    val stringScans by vm.stringScans.collectAsState()
    var manual by remember { mutableStateOf("") }
    var editPos by remember { mutableStateOf<Int?>(null) }
    var editText by remember { mutableStateOf("") }
    val serialFocus = remember { FocusRequester() }

    LaunchedEffect(Unit) { runCatching { serialFocus.requestFocus() } }

    val byPos = remember(stringScans) { stringScans.associateBy { it.positionIndex } }

    val flash = when (vm.ui.lastOutcome) {
        Outcome.ACCEPT -> Color(0xFF16A34A)
        Outcome.WARNING -> Color(0xFFF59E0B)
        Outcome.ERROR -> Color(0xFFDC2626)
        Outcome.NONE -> MaterialTheme.colorScheme.surface
    }

    fun submit() {
        if (manual.isNotBlank()) vm.onScan(manual.trim())
        manual = ""
        runCatching { serialFocus.requestFocus() }
    }

    Column(
        Modifier.fillMaxSize().background(flash.copy(alpha = 0.06f)).padding(12.dp),
    ) {
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("$pending pending upload", style = MaterialTheme.typography.bodyMedium)
            Button(onClick = { vm.syncNow(context) }) { Text("Sync now") }
        }

        // On-device export (works offline) -> Android share sheet.
        Row(
            Modifier.fillMaxWidth().padding(top = 4.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedButton(
                onClick = { scope.launch { val (n, c) = vm.buildBlockCsv(); shareCsv(context, n, c) } },
                modifier = Modifier.weight(1f),
            ) { Text("Export block CSV") }
            OutlinedButton(
                onClick = { scope.launch { val (n, c) = vm.buildFlatCsv(); shareCsv(context, n, c) } },
                modifier = Modifier.weight(1f),
            ) { Text("Export flat CSV") }
        }

        Row(
            Modifier.fillMaxWidth().padding(top = 8.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            OutlinedTextField(
                value = vm.ui.inverter,
                onValueChange = { vm.setLocation(it, vm.ui.string) },
                label = { Text("Inverter") },
                singleLine = true,
                modifier = Modifier.weight(1f),
            )
            OutlinedTextField(
                value = vm.ui.string,
                onValueChange = { vm.setLocation(vm.ui.inverter, it) },
                label = { Text("String") },
                singleLine = true,
                modifier = Modifier.weight(1f),
            )
            OutlinedTextField(
                value = vm.ui.panelsPerString.toString(),
                onValueChange = { v -> v.toIntOrNull()?.let(vm::setPanelsPerString) },
                label = { Text("Panels") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                modifier = Modifier.width(96.dp),
            )
        }

        Card(Modifier.fillMaxWidth().padding(top = 8.dp)) {
            Column(Modifier.padding(16.dp)) {
                Text(
                    "${vm.ui.inverter} / ${vm.ui.string} — Position ${vm.ui.position} of ${vm.ui.panelsPerString}",
                    fontSize = 20.sp,
                    fontWeight = FontWeight.Bold,
                )
                Text(
                    "Filled: ${byPos.size} / ${vm.ui.panelsPerString}   ·   Today: ${vm.ui.scansToday}",
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.padding(top = 4.dp),
                )
                vm.ui.lastSerial?.let {
                    Text(
                        "Last: $it — ${vm.ui.lastOutcome}${vm.ui.lastMessage?.let { m -> " ($m)" } ?: ""}",
                        color = flash,
                        fontWeight = FontWeight.SemiBold,
                        style = MaterialTheme.typography.bodySmall,
                        modifier = Modifier.padding(top = 4.dp),
                    )
                }
                OutlinedTextField(
                    value = manual,
                    onValueChange = { manual = it },
                    label = { Text("Scan or type serial") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
                    keyboardActions = KeyboardActions(onDone = { submit() }),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(top = 8.dp)
                        .focusRequester(serialFocus)
                        .onPreviewKeyEvent { e ->
                            if (e.type == KeyEventType.KeyUp &&
                                (e.key == Key.Enter || e.key == Key.NumPadEnter)
                            ) {
                                submit()
                                true
                            } else {
                                false
                            }
                        },
                )
                Row(
                    Modifier.fillMaxWidth().padding(top = 8.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.End),
                ) {
                    OutlinedButton(onClick = { vm.previousInverter() }) { Text("◂ Prev inverter") }
                    OutlinedButton(onClick = { vm.nextInverter() }) { Text("Next inverter ▸") }
                }
            }
        }

        Text(
            "String — tap a row to edit",
            style = MaterialTheme.typography.titleSmall,
            modifier = Modifier.padding(top = 12.dp, bottom = 4.dp),
        )
        Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
            Text("#", Modifier.width(40.dp), fontWeight = FontWeight.SemiBold)
            Text("Serial", Modifier.weight(1f), fontWeight = FontWeight.SemiBold)
            Text("Status", Modifier.width(80.dp), fontWeight = FontWeight.SemiBold)
        }
        LazyColumn(Modifier.fillMaxWidth().weight(1f)) {
            items((1..vm.ui.panelsPerString).toList()) { idx ->
                val scan = byPos[idx]
                val status = when {
                    scan == null -> "—"
                    scan.blocked -> "error"
                    scan.synced -> "synced"
                    else -> "pending"
                }
                val statusColor = when {
                    scan == null -> Color(0xFF94A3B8)
                    scan.blocked -> Color(0xFFDC2626)
                    scan.synced -> Color(0xFF16A34A)
                    else -> Color(0xFFF59E0B)
                }
                Row(
                    Modifier
                        .fillMaxWidth()
                        .clickable { editPos = idx; editText = scan?.serial ?: "" }
                        .padding(vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("$idx", Modifier.width(40.dp))
                    Text(
                        scan?.serial ?: "—",
                        Modifier.weight(1f),
                        color = if (scan == null) Color(0xFF94A3B8) else MaterialTheme.colorScheme.onSurface,
                    )
                    Text(status, Modifier.width(80.dp), color = statusColor, style = MaterialTheme.typography.bodySmall)
                }
                HorizontalDivider()
            }
        }
    }

    val pos = editPos
    if (pos != null) {
        AlertDialog(
            onDismissRequest = { editPos = null },
            title = { Text("Position $pos — ${vm.ui.inverter}/${vm.ui.string}") },
            text = {
                OutlinedTextField(
                    value = editText,
                    onValueChange = { editText = it },
                    label = { Text("Serial") },
                    singleLine = true,
                )
            },
            confirmButton = {
                TextButton(onClick = { vm.editPosition(pos, editText); editPos = null }) {
                    Text("Save")
                }
            },
            dismissButton = {
                Row {
                    TextButton(onClick = { vm.clearPosition(pos); editPos = null }) { Text("Clear") }
                    TextButton(onClick = { editPos = null }) { Text("Cancel") }
                }
            },
        )
    }
}
