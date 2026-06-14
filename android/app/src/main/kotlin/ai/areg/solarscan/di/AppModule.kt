package ai.areg.solarscan.di

import ai.areg.solarscan.domain.validation.ValidationEngine
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton

@Module
@InstallIn(SingletonComponent::class)
object AppModule {
    @Provides
    @Singleton
    fun validationEngine(): ValidationEngine = ValidationEngine()
}
