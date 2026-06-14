package ai.areg.solarscan.di

import ai.areg.solarscan.core.SecureStore
import ai.areg.solarscan.data.local.PlantConfigDao
import ai.areg.solarscan.data.local.ScanDao
import ai.areg.solarscan.data.local.SolarScanDatabase
import android.content.Context
import androidx.room.Room
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.qualifiers.ApplicationContext
import dagger.hilt.components.SingletonComponent
import net.zetetic.database.sqlcipher.SupportOpenHelperFactory
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object DatabaseModule {

    @Provides
    @Singleton
    fun database(
        @ApplicationContext context: Context,
        secureStore: SecureStore,
    ): SolarScanDatabase {
        System.loadLibrary("sqlcipher")
        val factory = SupportOpenHelperFactory(secureStore.databasePassphrase())
        return Room.databaseBuilder(context, SolarScanDatabase::class.java, "solarscan.db")
            .openHelperFactory(factory) // AES-256 at rest (SQLCipher)
            .fallbackToDestructiveMigration()
            .build()
    }

    @Provides
    fun scanDao(db: SolarScanDatabase): ScanDao = db.scanDao()

    @Provides
    fun configDao(db: SolarScanDatabase): PlantConfigDao = db.configDao()
}
