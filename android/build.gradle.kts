// Top-level build file. Plugin versions are kept compatible:
// Kotlin 1.9.24 ↔ Compose compiler 1.5.14 ↔ KSP 1.9.24-1.0.20.
plugins {
    id("com.android.application") version "8.5.2" apply false
    id("org.jetbrains.kotlin.android") version "1.9.24" apply false
    id("com.google.dagger.hilt.android") version "2.51.1" apply false
    id("com.google.devtools.ksp") version "1.9.24-1.0.20" apply false
}
