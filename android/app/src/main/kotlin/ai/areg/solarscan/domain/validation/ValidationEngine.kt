package ai.areg.solarscan.domain.validation

/**
 * On-device scan validation (PRD §7.1, rules V-01..V-07). Mirrors the backend's
 * authoritative engine so the field app gives instant feedback fully offline against
 * the cached plant config. Pure Kotlin — no Android/DB dependencies — so it is unit
 * tested directly and reused by the ViewModel.
 */
enum class Severity { INFO, WARNING, ERROR }

enum class AnomalyType {
    DUPLICATE_SERIAL, INVALID_FORMAT, WRONG_MANUFACTURER, WRONG_MODEL,
    POSITION_OCCUPIED, OUT_OF_SEQUENCE, MISSING_POSITION, EMPTY_STRING,
    STRING_COUNT_MISMATCH, BATCH_MISMATCH, MANIFEST_MISSING,
}

data class ManufacturerRule(
    val manufacturer: String,
    val model: String,
    val allowedSnRegex: String,
    val sharedPrefixLength: Int? = null,
)

/** Plant configuration cached on the device at login / first sync (§1.1). */
data class PlantConfig(
    val panelManufacturers: List<ManufacturerRule>,
    val hasManifests: Boolean = false,
    val manifestSerials: Set<String> = emptySet(),
)

data class PositionContext(
    val positionIndex: Int,
    val expectedManufacturer: String?,
    val expectedModel: String?,
)

/** Local view of a string's already-placed scans (from Room). */
data class StringState(
    val serialsByIndex: Map<Int, String>,
)

data class DetectedAnomaly(
    val type: AnomalyType,
    val severity: Severity,
    val detail: Map<String, Any?>,
)

data class ValidationResult(
    val manufacturer: String?,
    val model: String?,
    val anomalies: List<DetectedAnomaly>,   // persisted with the scan
    val warnings: List<DetectedAnomaly>,    // transient (e.g. manifest membership)
) {
    /** True when the mobile client should block at capture (any error-severity rule). */
    val blocked: Boolean get() = anomalies.any { it.severity == Severity.ERROR }
}

class ValidationEngine {

    private val regexCache = HashMap<String, Regex?>()

    private fun compile(pattern: String): Regex? =
        regexCache.getOrPut(pattern) {
            runCatching { Regex(pattern) }.getOrNull()
        }

    private fun matchRule(config: PlantConfig, serial: String): ManufacturerRule? =
        config.panelManufacturers.firstOrNull { rule ->
            // Anchored at start, mirroring the backend's re.match (patterns carry their own $).
            compile(rule.allowedSnRegex)?.matchAt(serial, 0) != null
        }

    /**
     * @param plantSerials all active serials already recorded on this device (for V-02).
     */
    fun validate(
        serial: String,
        manufacturerIn: String?,
        modelIn: String?,
        config: PlantConfig,
        position: PositionContext?,
        stringState: StringState?,
        plantSerials: Set<String>,
    ): ValidationResult {
        val anomalies = mutableListOf<DetectedAnomaly>()
        val warnings = mutableListOf<DetectedAnomaly>()
        var manufacturer = manufacturerIn
        var model = modelIn

        // V-01 — serial matches a configured manufacturer regex.
        val matched = matchRule(config, serial)
        if (config.panelManufacturers.isNotEmpty()) {
            if (matched == null) {
                anomalies += DetectedAnomaly(
                    AnomalyType.INVALID_FORMAT, Severity.ERROR,
                    mapOf("rule" to "V-01", "serial" to serial),
                )
            } else {
                manufacturer = manufacturer ?: matched.manufacturer
                model = model ?: matched.model
            }
        }

        // V-02 — serial not already used elsewhere on this device.
        if (serial in plantSerials) {
            anomalies += DetectedAnomaly(
                AnomalyType.DUPLICATE_SERIAL, Severity.ERROR,
                mapOf("rule" to "V-02", "serial" to serial),
            )
        }

        if (position != null) {
            // V-03 — manufacturer/model match the position's expectation.
            position.expectedManufacturer?.let { exp ->
                if (manufacturer != null && manufacturer != exp) {
                    anomalies += DetectedAnomaly(
                        AnomalyType.WRONG_MANUFACTURER, Severity.ERROR,
                        mapOf("rule" to "V-03", "expected" to exp, "got" to manufacturer),
                    )
                }
            }
            position.expectedModel?.let { exp ->
                if (model != null && model != exp) {
                    anomalies += DetectedAnomaly(
                        AnomalyType.WRONG_MODEL, Severity.ERROR,
                        mapOf("rule" to "V-03", "expected" to exp, "got" to model),
                    )
                }
            }

            val placed = stringState?.serialsByIndex ?: emptyMap()
            // V-04 — position is empty.
            if (placed.containsKey(position.positionIndex)) {
                anomalies += DetectedAnomaly(
                    AnomalyType.POSITION_OCCUPIED, Severity.ERROR,
                    mapOf("rule" to "V-04", "position" to position.positionIndex),
                )
            }
            // V-05 — scan is at the expected next position (row-walk heuristic).
            val expectedNext = placed.size + 1
            if (position.positionIndex != expectedNext) {
                anomalies += DetectedAnomaly(
                    AnomalyType.OUT_OF_SEQUENCE, Severity.WARNING,
                    mapOf("rule" to "V-05", "expected" to expectedNext, "got" to position.positionIndex),
                )
            }
            // V-07 — batch prefix matches other panels in this string.
            matched?.sharedPrefixLength?.let { len ->
                if (serial.length >= len) {
                    val prefix = serial.substring(0, len)
                    val conflicts = placed.values.count { it.length >= len && it.substring(0, len) != prefix }
                    if (conflicts > 0) {
                        anomalies += DetectedAnomaly(
                            AnomalyType.BATCH_MISMATCH, Severity.WARNING,
                            mapOf("rule" to "V-07", "prefix" to prefix, "conflicts" to conflicts),
                        )
                    }
                }
            }
        }

        // V-06 — serial appears on a shipment manifest (transient warning).
        if (config.hasManifests && serial !in config.manifestSerials) {
            warnings += DetectedAnomaly(
                AnomalyType.MANIFEST_MISSING, Severity.WARNING,
                mapOf("rule" to "V-06", "serial" to serial),
            )
        }

        return ValidationResult(manufacturer, model, anomalies, warnings)
    }
}
