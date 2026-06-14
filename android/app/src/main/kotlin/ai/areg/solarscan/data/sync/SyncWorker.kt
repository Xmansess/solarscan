package ai.areg.solarscan.data.sync

import ai.areg.solarscan.data.repository.ScanRepository
import android.content.Context
import androidx.hilt.work.HiltWorker
import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import dagger.assisted.Assisted
import dagger.assisted.AssistedInject
import java.time.Duration

/**
 * Reliable background sync — survives app restarts and process death (PRD §6.4). The
 * 30 s cadence in §1.1 is driven by the foreground scanner service loop; WorkManager's
 * periodic floor is 15 min, so it handles the durable retry/backoff safety net.
 */
@HiltWorker
class SyncWorker @AssistedInject constructor(
    @Assisted appContext: Context,
    @Assisted params: WorkerParameters,
    private val repository: ScanRepository,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        val plantId = inputData.getString(KEY_PLANT_ID) ?: return Result.failure()
        return try {
            repository.syncPending(plantId)
            Result.success()
        } catch (e: Exception) {
            Result.retry()
        }
    }

    companion object {
        const val KEY_PLANT_ID = "plant_id"
        private const val PERIODIC = "sync-periodic"
        private const val ONESHOT = "sync-now"

        private val constraints = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        fun enqueuePeriodic(context: Context, plantId: String) {
            val request = PeriodicWorkRequestBuilder<SyncWorker>(Duration.ofMinutes(15))
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, Duration.ofSeconds(30))
                .setInputData(workDataOf(KEY_PLANT_ID to plantId))
                .build()
            WorkManager.getInstance(context)
                .enqueueUniquePeriodicWork(PERIODIC, ExistingPeriodicWorkPolicy.UPDATE, request)
        }

        fun enqueueNow(context: Context, plantId: String) {
            val request = OneTimeWorkRequestBuilder<SyncWorker>()
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, Duration.ofSeconds(15))
                .setInputData(workDataOf(KEY_PLANT_ID to plantId))
                .build()
            WorkManager.getInstance(context)
                .enqueueUniqueWork(ONESHOT, ExistingWorkPolicy.REPLACE, request)
        }
    }
}
