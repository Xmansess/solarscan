# SolarScan — Android field app

Native Android (Kotlin + Jetpack Compose + Hilt + Room + WorkManager + Retrofit),
offline-first PV-module serial capture. iOS is out of scope.

> **Build/verification status — read this first.**
> This module was **authored to the PRD spec but not compiled or run** in the
> environment it was generated in (no JDK, Android SDK, emulator, or rugged device +
> Bluetooth scanner were available). The backend, web console, and export round-trip
> were all verified live; the Android app was not. Treat the first
> `./gradlew assembleDebug` in Android Studio as the compile step — expect to resolve a
> few minor imports / dependency-version alignments, and to add a real launcher icon and
> the Gradle wrapper jar (Android Studio provisions both on first open).

## Architecture

MVVM with Hilt DI. `StateFlow`/Compose state in ViewModels, coroutines for async.

```
ai.areg.solarscan/
├── SolarScanApp / MainActivity          # Hilt app + Compose NavHost
├── core/SecureStore                     # EncryptedSharedPreferences (token, PIN, DB key)
├── data/
│   ├── local/Database                   # Room (SQLCipher) — scans queue + cached config
│   ├── remote/ApiService                # Retrofit + Moshi DTOs
│   ├── repository/ScanRepository        # OFFLINE-FIRST: Room-write-then-(optional)-sync
│   └── sync/SyncWorker                  # WorkManager batched upload
├── domain/validation/ValidationEngine   # V-01..V-07 run locally (mirrors backend)
├── scanner/                             # DataWedge / Honeywell / HID auto-detect + FG service
├── feature/{auth,plant,scan}            # Compose screens + ViewModels
└── ui/theme                             # Material 3 (daylight + dark)
```

## Offline-first contract (PRD §1.1) — how it's honoured

- **Every scan writes to Room first** (`ScanRepository.capture`); the network is never on
  the critical path. `SyncWorker` / the **Sync now** button drain the queue later.
- **Validation runs locally** against the cached plant config (`ValidationEngine`), no
  server round-trip. Config is cached via `cachePlantConfig` at plant selection.
- **Idempotent sync** by device-generated `clientId`; the backend dedupes and detects
  cross-device duplicates after sync.

## What's implemented

- Offline-first scan loop, Room (SQLCipher-encrypted) queue + cached config.
- **Local validation engine V-01..V-07** with a JUnit test suite (mirrors the backend).
- Scanner abstraction with **startup auto-detect** (Zebra DataWedge / Honeywell intent /
  HID keyboard-wedge) feeding one `ScanEvent` flow; foreground service for screen-lock
  resilience.
- WorkManager batched sync (idempotent), Retrofit client with bearer-token interceptor.
- Login (dev-login / pluggable OIDC), plant picker, primary scan screen (next-position,
  counters, recent scans, sync pill, flash colour, manual + HID entry, walk-pointer
  auto-advance).
- Encrypted secret storage; 5-locale string scaffold (en, hy, es, pt, ar — RTL enabled).

## What still needs device QA / completion (TODO)

- ML Kit camera capture (CameraX) wired to a FAB; OCR suggestion.
- Biometric / offline PIN unlock (14-day session window) — `SecureStore` is ready.
- Beep/haptic patterns, voice readout (per-language).
- Tracker-walk / free-walk modes UI; exception & hold queues; single-device supervisor view.
- Real AppAuth OIDC flow (only the stub dev-login is wired).
- Per-position expected manufacturer/model caching for full V-03 offline.
- The 30 s foreground sync tick (WorkManager's periodic floor is 15 min — see SyncWorker).

## Build

1. Open the `android/` folder in **Android Studio** (Giraffe+); it provisions the Gradle
   wrapper jar and SDK. JDK 17, Android SDK 34.
2. Set the backend URL — `API_BASE_URL` in `app/build.gradle.kts`
   (`http://10.0.2.2:8000/` reaches a host-run backend from the emulator).
3. **Zebra DataWedge:** configure a profile to broadcast scans to action
   `ai.areg.solarscan.SCAN` with the `com.symbol.datawedge.data_string` extra.
4. Run unit tests: `./gradlew :app:testDebugUnitTest` (runs `ValidationEngineTest`).
5. Release APK: provide the Areg.AI keystore via `-DAREG_KEYSTORE=...` etc., then
   `./gradlew :app:assembleRelease`. Not distributed via Google Play.

## Tested hardware matrix (PRD §6.5)

| Device | OS | Scanner | Integration |
|---|---|---|---|
| Zebra TC22/TC27, ET40 | Android 11–14 | DS3678-ER / DS8178 / DS2278 | DataWedge intents |
| Honeywell CT45 / EDA52 | Android 11–13 | Granit 1991iSR / Xenon 1962 | Honeywell intent API |
| Samsung Galaxy Tab Active5 | Android 14 | Socket S740 / Datalogic Memor 11 | HID keyboard |
| Winmate M700DM9 | Android 12 | HID / camera fallback | HID / ML Kit |
