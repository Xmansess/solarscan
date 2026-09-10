package ai.areg.solarscan.feature.scan

import ai.areg.solarscan.data.local.ScanEntity

/**
 * On-device CSV generation (PRD §1.1 — exports work with no internet). UTF-8 + CRLF, to
 * match the backend. Tracker/manufacturer aren't captured on-device, so the authoritative
 * XLSX/round-trip exports remain server-side; this is the offline field deliverable.
 */
object OnDeviceExporter {
    private const val CRLF = "\r\n"

    fun flatCsv(scans: List<ScanEntity>): String {
        val sb = StringBuilder()
        sb.append("Inverter,String,Position,Serial Number,Status,Scanned At,Synced").append(CRLF)
        for (s in scans) {
            sb.append(esc(s.inverterCode)).append(',')
                .append(esc(s.stringCode)).append(',')
                .append(s.positionIndex?.toString() ?: "").append(',')
                .append(esc(s.serial)).append(',')
                .append(s.status).append(',')
                .append(s.scannedAt).append(',')
                .append(if (s.synced) "yes" else "no")
                .append(CRLF)
        }
        return sb.toString()
    }

    fun blockCsv(scans: List<ScanEntity>): String {
        val groups = LinkedHashMap<Pair<String, String>, MutableList<ScanEntity>>()
        for (s in scans) {
            val inv = s.inverterCode ?: continue
            val str = s.stringCode ?: continue
            groups.getOrPut(inv to str) { mutableListOf() }.add(s)
        }
        val sb = StringBuilder()
        for ((key, list) in groups) {
            val (inv, str) = key
            sb.append("$inv/$str,").append(CRLF)
            sb.append(",PV ModuleSN").append(CRLF)
            val byPos = list.filter { it.positionIndex != null }
                .associate { it.positionIndex!! to it.serial }
            val max = byPos.keys.maxOrNull() ?: 0
            for (i in 1..max) {
                sb.append(i).append(',').append(byPos[i] ?: "").append(CRLF)
            }
        }
        return sb.toString()
    }

    private fun esc(value: String?): String {
        val v = value ?: ""
        return if (v.contains(',') || v.contains('"') || v.contains('\n')) {
            "\"${v.replace("\"", "\"\"")}\""
        } else {
            v
        }
    }
}
