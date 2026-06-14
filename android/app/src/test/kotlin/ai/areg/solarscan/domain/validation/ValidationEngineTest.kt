package ai.areg.solarscan.domain.validation

import com.google.common.truth.Truth.assertThat
import org.junit.Test

class ValidationEngineTest {

    private val engine = ValidationEngine()
    private val rule = ManufacturerRule(
        manufacturer = "Jinko",
        model = "Tiger Neo 605W",
        allowedSnRegex = "^4623\\d{2}I\\d{7}$",
        sharedPrefixLength = 6,
    )
    private val config = PlantConfig(panelManufacturers = listOf(rule))

    private fun pos(i: Int, mfr: String? = null, model: String? = null) =
        PositionContext(i, mfr, model)

    private fun types(r: ValidationResult) = r.anomalies.map { it.type }

    @Test fun `valid scan is accepted and derives manufacturer`() {
        val r = engine.validate("462310I3531664", null, null, config, pos(1), StringState(emptyMap()), emptySet())
        assertThat(r.blocked).isFalse()
        assertThat(r.manufacturer).isEqualTo("Jinko")
        assertThat(r.anomalies).isEmpty()
    }

    @Test fun `V-01 invalid format blocks`() {
        val r = engine.validate("BADSERIAL", null, null, config, pos(1), StringState(emptyMap()), emptySet())
        assertThat(r.blocked).isTrue()
        assertThat(types(r)).contains(AnomalyType.INVALID_FORMAT)
    }

    @Test fun `V-02 duplicate serial blocks`() {
        val r = engine.validate(
            "462310I3531664", null, null, config, pos(2), StringState(emptyMap()),
            plantSerials = setOf("462310I3531664"),
        )
        assertThat(types(r)).contains(AnomalyType.DUPLICATE_SERIAL)
    }

    @Test fun `V-03 wrong manufacturer blocks`() {
        val r = engine.validate("462310I3531664", null, null, config, pos(1, "Trina Solar"), StringState(emptyMap()), emptySet())
        assertThat(types(r)).contains(AnomalyType.WRONG_MANUFACTURER)
    }

    @Test fun `V-04 position occupied blocks`() {
        val r = engine.validate("462310I3531999", null, null, config, pos(1), StringState(mapOf(1 to "462310I3531664")), emptySet())
        assertThat(types(r)).contains(AnomalyType.POSITION_OCCUPIED)
    }

    @Test fun `V-05 out of sequence warns but does not block`() {
        val r = engine.validate("462310I3531664", null, null, config, pos(3), StringState(emptyMap()), emptySet())
        assertThat(types(r)).contains(AnomalyType.OUT_OF_SEQUENCE)
        assertThat(r.blocked).isFalse()
    }

    @Test fun `V-07 batch mismatch warns`() {
        val r = engine.validate("462399I3531000", null, null, config, pos(2), StringState(mapOf(1 to "462310I3531664")), emptySet())
        assertThat(types(r)).contains(AnomalyType.BATCH_MISMATCH)
        assertThat(r.blocked).isFalse()
    }

    @Test fun `V-06 manifest-missing is a transient warning`() {
        val cfg = config.copy(hasManifests = true, manifestSerials = setOf("462310I3531664"))
        val r = engine.validate("462399I3531111", null, null, cfg, pos(1), StringState(emptyMap()), emptySet())
        assertThat(r.warnings.map { it.type }).contains(AnomalyType.MANIFEST_MISSING)
        assertThat(r.blocked).isFalse()
    }
}
