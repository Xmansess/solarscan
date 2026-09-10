package ai.areg.solarscan.data.local

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Index
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

/**
 * Local scan record AND offline upload queue (PRD §1.1, §6.4). Every scan is written
 * here first — the network is never on the critical path. `synced` flips true after the
 * scan is pushed to the backend; `clientId` is the idempotency key.
 */
@Entity(
    tableName = "scans",
    indices = [Index("clientId", unique = true), Index("plantId"), Index("serial")],
)
data class ScanEntity(
    @PrimaryKey val clientId: String,
    val plantId: String,
    val inverterCode: String?,
    val stringCode: String?,
    val positionIndex: Int?,
    val serial: String,
    val manufacturer: String?,
    val model: String?,
    val status: String,
    val entryMethod: String,
    val scannedAt: String,
    val gpsLat: Double?,
    val gpsLon: Double?,
    val gpsAccuracyM: Double?,
    val deviceId: String?,
    val appVersion: String?,
    val blocked: Boolean,
    val anomaliesJson: String,
    val synced: Boolean = false,
)

/** Cached plant config (specs, regex rules, manifest serials) for offline validation. */
@Entity(tableName = "plant_config")
data class PlantConfigEntity(
    @PrimaryKey val plantId: String,
    val configJson: String,
    val cachedAt: Long,
)

@Dao
interface ScanDao {
    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun insert(scan: ScanEntity): Long

    @Query("SELECT * FROM scans WHERE synced = 0 ORDER BY scannedAt LIMIT :limit")
    suspend fun pending(limit: Int): List<ScanEntity>

    @Query("UPDATE scans SET synced = 1 WHERE clientId IN (:ids)")
    suspend fun markSynced(ids: List<String>)

    @Query("SELECT COUNT(*) FROM scans WHERE synced = 0")
    fun pendingCount(): Flow<Int>

    @Query("SELECT serial FROM scans WHERE plantId = :plantId")
    suspend fun serialsForPlant(plantId: String): List<String>

    @Query("SELECT * FROM scans WHERE plantId = :plantId AND inverterCode = :inv AND stringCode = :str")
    suspend fun scansForString(plantId: String, inv: String, str: String): List<ScanEntity>

    @Query("SELECT * FROM scans WHERE plantId = :plantId ORDER BY scannedAt DESC LIMIT :limit")
    fun recent(plantId: String, limit: Int): Flow<List<ScanEntity>>

    @Query(
        "SELECT * FROM scans WHERE plantId = :plantId AND inverterCode = :inv " +
            "AND stringCode = :str ORDER BY positionIndex",
    )
    fun stringScans(plantId: String, inv: String, str: String): Flow<List<ScanEntity>>

    @Query(
        "DELETE FROM scans WHERE plantId = :plantId AND inverterCode = :inv " +
            "AND stringCode = :str AND positionIndex = :pos",
    )
    suspend fun deleteAt(plantId: String, inv: String, str: String, pos: Int)

    @Query("SELECT * FROM scans WHERE plantId = :plantId ORDER BY inverterCode, stringCode, positionIndex")
    suspend fun allScans(plantId: String): List<ScanEntity>
}

@Dao
interface PlantConfigDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(config: PlantConfigEntity)

    @Query("SELECT * FROM plant_config WHERE plantId = :plantId")
    suspend fun get(plantId: String): PlantConfigEntity?
}

@Database(
    entities = [ScanEntity::class, PlantConfigEntity::class],
    version = 1,
    exportSchema = false,
)
abstract class SolarScanDatabase : RoomDatabase() {
    abstract fun scanDao(): ScanDao
    abstract fun configDao(): PlantConfigDao
}
