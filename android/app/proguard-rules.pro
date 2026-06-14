# Moshi / Retrofit
-keep class com.squareup.moshi.** { *; }
-keep @com.squareup.moshi.JsonClass class * { *; }
-keepclassmembers class * { @com.squareup.moshi.Json <fields>; }
-keep,allowobfuscation,allowshrinking interface retrofit2.Call
-keep,allowobfuscation,allowshrinking class kotlin.coroutines.Continuation

# Room
-keep class * extends androidx.room.RoomDatabase { <init>(); }

# SQLCipher
-keep class net.zetetic.** { *; }

# Keep DTO/model classes (serialized)
-keep class ai.areg.solarscan.data.remote.dto.** { *; }
