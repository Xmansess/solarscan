package ai.areg.solarscan.data.repository

import ai.areg.solarscan.data.local.PlantConfigDao
import ai.areg.solarscan.data.local.PlantConfigEntity
import ai.areg.solarscan.data.local.ScanDao
import ai.areg.solarscan.data.local.ScanEntity
import ai.areg.solarscan.data.remote.ApiService
import ai.areg.solarscan.data.remote.BulkScanRequest
import ai.areg.solarscan.data.remote.ManufacturerDto
import ai.areg.solarscan.data.remote.PositionRefDto
import ai.areg.solarscan.data.remote.ScanDto
import ai.areg.solarscan.domain.validation.ManufacturerRule
import ai.areg.solarscan.domain.validation.PlantConfig
import ai.areg.solarscan.domain.validation.PositionContext
import ai.areg.solarscan.domain.validation.StringState
import ai.areg.solarscan.domain.validation.ValidationEngine
import ai.areg.solarscan.domain.validation.ValidationResult
import com.squareup.moshi.JsonClass
import com.squareup.moshi.Moshi
import com.squareup.moshi.Types
import kotlinx.coroutines.flow.Flow
import java.time.Instant
import java.time.ZoneOffset
import java.time.format.DateTimeFormatter
import java.util.UUID
import javax.inject.Inject
import javax.inject.Singleton

@JsonClass(generateAdapter = true)
data class CachedConfig(
    val manufacturers: List<ManufacturerDto>,
    val manifestSerials: List<String> = emptyList(),
)

@JsonClass(generateAdapter = true)
data class StoredAnomaly(val type: String, val severity: String, val rule: String?)

data class SyncOutcome(val pushed: Int, val accepted: Int)

/**
 * The heart of the offline-first contract (§1.1): a scan is validated against cached
 * config and written to Room *before* any network involvement. Sync is a separate,
 * explicit/background step that drains the queue in batches.
 */
@Singleton
class ScanRepository @Inject constructor(
    private val scanDao: ScanDao,
    private val configDao: PlantConfigDao,
    private val api: ApiService,
    private val engine: ValidationEngine,
    moshi: Moshi,
) {
    private val configAdapter = moshi.adapter(CachedConfig::class.java)
    private val anomalyAdapter =
        moshi.adapter<List<StoredAnomaly>>(Types.newParameterizedType(List::class.java, StoredAnomaly::class.java))

    /** Download + cache the plant config so validation runs offline (call at login / first sync). */
    suspend fun cachePlantConfig(plantId: String) {
        val spec = api.specification(plantId)
        val cached = CachedConfig(manufacturers = spec.panel_manufacturers)
        configDao.upsert(
            PlantConfigEntity(plantId, configAdapter.toJson(cached), System.currentTimeMillis()),
        )
    }

    private suspend fun loadConfig(plantId: String): PlantConfig {
        val row = configDao.get(plantId) ?: return PlantConfig(emptyList())
        val cached = configAdapter.fromJson(row.configJson) ?: return PlantConfig(emptyList())
        return PlantConfig(
            panelManufacturers = cached.manufacturers.map {
                ManufacturerRule(
                    it.manufacturer, it.model, it.allowed_sn_regex,
                    it.batch_prefix_rules?.get("shared_prefix_length"),
                )
            },
            hasManifests = cached.manifestSerials.isNotEmpty(),
            manifestSerials = cached.manifestSerials.toSet(),
        )
    }

    /** Capture a scan: validate locally, then persist to Room. Never touches the network. */
    suspend fun capture(
        plantId: String,
        inverterCode: String?,
        stringCode: String?,
        positionIndex: Int?,
        serial: String,
        entryMethod: String,
        gpsLat: Double? = null,
        gpsLon: Double? = null,
        gpsAccuracyM: Double? = null,
        deviceId: String? = null,
        appVersion: String? = null,
    ): ValidationResult {
        val cfg = loadConfig(plantId)
        val plantSerials = scanDao.serialsForPlant(plantId).toSet()
        val stringState = if (inverterCode != null && stringCode != null) {
            StringState(
                scanDao.scansForString(plantId, inverterCode, stringCode)
                    .mapNotNull { e -> e.positionIndex?.let { it to e.serial } }
                    .toMap(),
            )
        } else {
            null
        }
        val position = positionIndex?.let { PositionContext(it, null, null) }

        val result = engine.validate(serial, null, null, cfg, position, stringState, plantSerials)
        val stored = (result.anomalies + result.warnings).map {
            StoredAnomaly(it.type.name, it.severity.name, it.detail["rule"] as? String)
        }

        scanDao.insert(
            ScanEntity(
                clientId = UUID.randomUUID().toString(),
                plantId = plantId,
                inverterCode = inverterCode,
                stringCode = stringCode,
                positionIndex = positionIndex,
                serial = serial,
                manufacturer = result.manufacturer,
                model = result.model,
                status = "installed",
                entryMethod = entryMethod,
                scannedAt = isoNow(),
                gpsLat = gpsLat,
                gpsLon = gpsLon,
                gpsAccuracyM = gpsAccuracyM,
                deviceId = deviceId,
                appVersion = appVersion,
                blocked = result.blocked,
                anomaliesJson = anomalyAdapter.toJson(stored),
                synced = false,
            ),
        )
        return result
    }

    /** Drain the offline queue in a batch. Called by WorkManager and the manual Sync button. */
    suspend fun syncPending(plantId: String): SyncOutcome {
        val pending = scanDao.pending(500).filter { it.plantId == plantId }
        if (pending.isEmpty()) return SyncOutcome(0, 0)
        val resp = api.bulkScans(plantId, BulkScanRequest(pending.map { it.toDto() }))
        scanDao.markSynced(pending.map { it.clientId })
        return SyncOutcome(pending.size, resp.accepted)
    }

    fun pendingCount(): Flow<Int> = scanDao.pendingCount()

    fun recent(plantId: String): Flow<List<ScanEntity>> = scanDao.recent(plantId, 50)

    /** Live list of the given string's scans (for the string table). */
    fun stringScans(plantId: String, inv: String, str: String): Flow<List<ScanEntity>> =
        scanDao.stringScans(plantId, inv, str)

    /** Remove the scan at a position (so the slot becomes empty again). */
    suspend fun clearPosition(plantId: String, inv: String, str: String, position: Int) {
        scanDao.deleteAt(plantId, inv, str, position)
    }

    /** Replace whatever is at a position with a freshly validated scan. */
    suspend fun editPosition(
        plantId: String, inv: String, str: String, position: Int, serial: String,
    ): ValidationResult {
        scanDao.deleteAt(plantId, inv, str, position)
        return capture(plantId, inv, str, position, serial, "manual")
    }

    /** All scans for a plant (for on-device export). */
    suspend fun allScans(plantId: String): List<ScanEntity> = scanDao.allScans(plantId)

    private fun ScanEntity.toDto() = ScanDto(
        client_id = clientId,
        position_ref = if (inverterCode != null && stringCode != null && positionIndex != null) {
            PositionRefDto(inverterCode, stringCode, positionIndex)
        } else {
            null
        },
        serial = serial,
        manufacturer = manufacturer,
        model = model,
        status = status,
        entry_method = entryMethod,
        scanned_at = scannedAt,
        gps_lat = gpsLat,
        gps_lon = gpsLon,
        gps_accuracy_m = gpsAccuracyM,
        device_id = deviceId,
        app_version = appVersion,
    )

    private fun isoNow(): String =
        DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss'Z'")
            .withZone(ZoneOffset.UTC)
            .format(Instant.now())
}
