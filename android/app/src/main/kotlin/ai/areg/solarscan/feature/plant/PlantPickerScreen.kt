package ai.areg.solarscan.feature.plant

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel

@Composable
fun PlantPickerScreen(
    onPlantSelected: (String) -> Unit,
    vm: PlantPickerViewModel = hiltViewModel(),
) {
    Column(modifier = Modifier.fillMaxSize().padding(16.dp)) {
        Text("Select plant", style = MaterialTheme.typography.headlineSmall)
        when {
            vm.loading -> CircularProgressIndicator(modifier = Modifier.padding(top = 24.dp))
            vm.error != null -> Text(
                vm.error!!,
                color = MaterialTheme.colorScheme.error,
                modifier = Modifier.padding(top = 16.dp),
            )
            else -> LazyColumn(modifier = Modifier.padding(top = 12.dp)) {
                items(vm.plants) { p ->
                    Card(
                        modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                        onClick = { vm.select(p.id) { onPlantSelected(p.id) } },
                    ) {
                        Column(modifier = Modifier.padding(16.dp)) {
                            Text(p.name, style = MaterialTheme.typography.titleMedium)
                            Text(p.code, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }
        }
    }
}
