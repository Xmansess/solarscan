package ai.areg.solarscan.data.remote

import com.squareup.moshi.JsonClass
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

@JsonClass(generateAdapter = true)
data class DevLoginRequest(val email: String, val role: String)

@JsonClass(generateAdapter = true)
data class TokenResponse(val access_token: String, val token_type: String = "bearer")

@JsonClass(generateAdapter = true)
data class PositionRefDto(val inverter: String, val string: String, val position: Int)

@JsonClass(generateAdapter = true)
data class ScanDto(
    val client_id: String,
    val position_ref: PositionRefDto?,
    val serial: String,
    val manufacturer: String?,
    val model: String?,
    val status: String,
    val entry_method: String,
    val scanned_at: String,
    val gps_lat: Double?,
    val gps_lon: Double?,
    val gps_accuracy_m: Double?,
    val device_id: String?,
    val app_version: String?,
)

@JsonClass(generateAdapter = true)
data class BulkScanRequest(val scans: List<ScanDto>)

@JsonClass(generateAdapter = true)
data class ScanResultDto(
    val client_id: String?,
    val scan_id: String,
    val accepted: Boolean,
    val idempotent: Boolean,
    val blocked: Boolean,
    val status: String,
)

@JsonClass(generateAdapter = true)
data class BulkScanResponse(
    val results: List<ScanResultDto>,
    val accepted: Int,
    val anomalies_created: Int,
)

@JsonClass(generateAdapter = true)
data class ManufacturerDto(
    val manufacturer: String,
    val model: String,
    val allowed_sn_regex: String,
    val batch_prefix_rules: Map<String, Int>? = null,
)

@JsonClass(generateAdapter = true)
data class SpecDto(
    val version: Int,
    val expected_panels_per_string: Int,
    val expected_strings_per_inverter: Int,
    val expected_inverters: Int,
    val expected_total_panels: Int,
    val panel_manufacturers: List<ManufacturerDto>,
)

@JsonClass(generateAdapter = true)
data class StatsDto(
    val scanned: Int,
    val expected: Int,
    val open_anomalies: Int,
    val open_errors: Int,
)

@JsonClass(generateAdapter = true)
data class PlantDto(val id: String, val name: String, val code: String)

interface ApiService {
    @POST("api/auth/dev-login")
    suspend fun devLogin(@Body body: DevLoginRequest): TokenResponse

    @GET("api/plants")
    suspend fun plants(): List<PlantDto>

    @POST("api/plants/{id}/scans/bulk")
    suspend fun bulkScans(@Path("id") plantId: String, @Body body: BulkScanRequest): BulkScanResponse

    @GET("api/plants/{id}/specification")
    suspend fun specification(@Path("id") plantId: String): SpecDto

    @GET("api/plants/{id}/stats")
    suspend fun stats(@Path("id") plantId: String): StatsDto
}
