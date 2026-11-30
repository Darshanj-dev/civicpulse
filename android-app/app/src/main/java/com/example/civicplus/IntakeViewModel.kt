package com.example.civicplus

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import retrofit2.HttpException
import java.io.IOException

sealed interface IntakeState {
    data object Idle : IntakeState
    data object Loading : IntakeState
    data class Result(val data: AnalyzeResponse, val note: String? = null) : IntakeState
    data class Error(val message: String) : IntakeState
}

sealed interface Backend {
    data object Checking : Backend
    data object Offline : Backend
    data class Online(val modelReady: Boolean) : Backend
}

class IntakeViewModel : ViewModel() {
    var text by mutableStateOf("")
        private set
    var state by mutableStateOf<IntakeState>(IntakeState.Idle)
        private set
    var backend by mutableStateOf<Backend>(Backend.Checking)
        private set
    var saving by mutableStateOf(false)
        private set
    var importing by mutableStateOf(false)
        private set
    var saveMessage by mutableStateOf<String?>(null)
        private set
    var savedRef by mutableStateOf<String?>(null)
        private set
    var savedReply by mutableStateOf<Reply?>(null)
        private set

    private var job: Job? = null

    init {
        // Live backend status in the header, refreshed every 10 s. Never crashes the app.
        viewModelScope.launch {
            while (true) {
                backend = try {
                    Backend.Online(modelReady = ApiClient.api.health().model != null)
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    Backend.Offline
                }
                delay(10_000)
            }
        }
    }

    fun onTextChange(newText: String) {
        text = newText
        saveMessage = null
        job?.cancel()
        if (newText.isBlank()) {
            state = IntakeState.Idle
            return
        }
        job = viewModelScope.launch {
            delay(600)
            state = IntakeState.Loading
            val result = analyze(newText)
            currentCoroutineContext().ensureActive()
            state = result
        }
    }

    fun save() {
        if (text.isBlank() || saving) return
        viewModelScope.launch {
            saving = true
            savedRef = null
            savedReply = null
            saveMessage = try {
                val r = ApiClient.api.save(AnalyzeRequest(text))
                savedRef = r.id
                savedReply = r.reply
                val dupes = r.duplicate_candidates.orEmpty().size
                "Saved as ${r.id}" + if (dupes > 0) " · $dupes possible duplicate(s)" else ""
            } catch (e: CancellationException) {
                throw e
            } catch (e: HttpException) {
                "Save failed (HTTP ${e.code()})"
            } catch (e: IOException) {
                "Backend not reachable"
            } catch (e: Exception) {
                "Save failed: ${e.javaClass.simpleName}"
            }
            saving = false
        }
    }

    fun reportImportError() {
        saveMessage = "Couldn't read that file"
    }

    /** Bulk import: one complaint per CSV row (uses a 'text' column if present, else the first column). */
    fun importCsv(content: String) {
        if (importing) return
        val texts = csvTexts(content)
        if (texts.isEmpty()) {
            saveMessage = "No complaint text found in that file"
            return
        }
        viewModelScope.launch {
            importing = true
            var ok = 0
            for ((i, t) in texts.withIndex()) {
                saveMessage = "Importing ${i + 1} of ${texts.size}…"
                try {
                    ApiClient.api.save(AnalyzeRequest(t))
                    ok++
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    // counted as failed below
                }
            }
            saveMessage = "Imported $ok of ${texts.size} complaints" +
                if (ok < texts.size) " (${texts.size - ok} failed)" else ""
            importing = false
        }
    }

    private suspend fun analyze(t: String): IntakeState = try {
        IntakeState.Result(ApiClient.api.analyze(AnalyzeRequest(t)))
    } catch (e: CancellationException) {
        throw e
    } catch (e: HttpException) {
        val body = e.response()?.errorBody()?.string()
        val parsed = runCatching { ApiClient.gson.fromJson(body, AnalyzeResponse::class.java) }.getOrNull()
        if (parsed?.safety != null) {
            IntakeState.Result(parsed, "Department/urgency model not trained yet. Safety, tags and location still work.")
        } else {
            IntakeState.Error("Server error ${e.code()}: ${body?.take(200) ?: "no details"}")
        }
    } catch (e: IOException) {
        IntakeState.Error("Backend not reachable. Check Settings → server address.")
    } catch (e: Exception) {
        IntakeState.Error("Unexpected error: ${e.javaClass.simpleName}")
    }
}

/** Minimal CSV parser: handles quoted cells, commas and "" inside quotes. */
fun parseCsv(content: String): List<List<String>> {
    val rows = mutableListOf<List<String>>()
    var row = mutableListOf<String>()
    val cell = StringBuilder()
    var inQuotes = false
    var i = 0
    while (i < content.length) {
        val ch = content[i]
        if (inQuotes) {
            if (ch == '"') {
                if (i + 1 < content.length && content[i + 1] == '"') {
                    cell.append('"')
                    i++
                } else {
                    inQuotes = false
                }
            } else {
                cell.append(ch)
            }
        } else {
            when (ch) {
                '"' -> inQuotes = true
                ',' -> {
                    row.add(cell.toString())
                    cell.clear()
                }
                '\n' -> {
                    row.add(cell.toString())
                    cell.clear()
                    rows.add(row)
                    row = mutableListOf()
                }
                '\r' -> {}
                else -> cell.append(ch)
            }
        }
        i++
    }
    if (cell.isNotEmpty() || row.isNotEmpty()) {
        row.add(cell.toString())
        rows.add(row)
    }
    return rows
}

fun csvTexts(content: String, limit: Int = 500): List<String> {
    val rows = parseCsv(content.removePrefix("\uFEFF")).filter { r -> r.any { it.isNotBlank() } }
    if (rows.isEmpty()) return emptyList()
    val header = rows.first().map { it.trim().lowercase() }
    val col = header.indexOfFirst { it == "text" || it == "complaint" || it == "description" }
    val body = if (col >= 0) rows.drop(1) else rows
    val idx = if (col >= 0) col else 0
    return body.mapNotNull { r -> r.getOrNull(idx)?.trim()?.takeIf { it.isNotEmpty() && it.length <= 2000 } }.take(limit)
}
