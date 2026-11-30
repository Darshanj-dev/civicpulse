package com.example.civicplus

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import retrofit2.HttpException

class DashboardViewModel : ViewModel() {
    var complaints by mutableStateOf<List<ComplaintRow>>(emptyList())
        private set
    var incidents by mutableStateOf<List<IncidentRow>>(emptyList())
        private set
    var analytics by mutableStateOf<Analytics?>(null)
        private set
    var metrics by mutableStateOf<List<MetricRow>>(emptyList())
        private set
    var events by mutableStateOf<List<EventRow>>(emptyList())
        private set
    var evalReport by mutableStateOf<EvalReport?>(null)
        private set
    var selected by mutableStateOf<Set<String>>(emptySet())
        private set
    var error by mutableStateOf<String?>(null)
        private set
    var message by mutableStateOf<String?>(null)
        private set
    var loading by mutableStateOf(false)
        private set
    var actor by mutableStateOf("Officer")

    fun refresh() = launchSafe { reload() }

    private suspend fun reload() {
        complaints = ApiClient.api.dashboardComplaints()
        incidents = ApiClient.api.incidents()
        analytics = ApiClient.api.analytics()
        metrics = ApiClient.api.metrics()
        events = ApiClient.api.events()
        evalReport = try {
            ApiClient.api.evalReport()
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            null
        }
        error = null
    }

    fun toggle(id: String) {
        selected = if (id in selected) selected - id else selected + id
    }

    fun merge() {
        val ids = selected.toList()
        if (ids.size < 2) return
        launchSafe {
            val inc = ApiClient.api.merge(MergeReq(ids, actor.ifBlank { "Officer" }, "Officer confirmed same physical incident"))
            message = "Merged ${ids.size} reports into ${inc.id}"
            selected = emptySet()
            reload()
        }
    }

    fun split(incidentId: String, complaintId: String) = launchSafe {
        ApiClient.api.split(incidentId, SplitReq(complaintId, actor.ifBlank { "Officer" }, "Officer split / undo merge"))
        message = "Removed $complaintId from $incidentId"
        reload()
    }

    fun review(id: String, department: String? = null, urgency: String? = null, status: String? = null) = launchSafe {
        ApiClient.api.review(id, ReviewReq(actor.ifBlank { "Officer" }, "Officer correction in app", department, urgency, status))
        message = "Updated $id"
        reload()
    }

    private fun launchSafe(block: suspend () -> Unit) {
        viewModelScope.launch {
            loading = true
            try {
                block()
            } catch (e: CancellationException) {
                throw e
            } catch (e: HttpException) {
                error = "HTTP ${e.code()}: " + (e.response()?.errorBody()?.string()?.take(160) ?: "")
            } catch (e: Exception) {
                error = "Backend not reachable (${e.javaClass.simpleName})"
            } finally {
                loading = false
            }
        }
    }
}
