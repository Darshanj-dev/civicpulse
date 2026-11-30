package com.example.civicplus

// Matches the backend. Everything nullable: the UI shows "unknown" instead of inventing values.

data class AnalyzeRequest(val text: String, val source_type: String = "consented")
data class Token(val start: Int?, val end: Int?, val surface: String?, val label: String?)
data class Entity(val start: Int?, val end: Int?, val surface: String?, val label: String?)
data class Candidate(val label: String?, val probability: Double?)
data class Evidence(val feature: String?, val weight: Double?)
data class Prediction(val label: String?, val confidence: Double?, val top: List<Candidate>?, val evidence: List<Evidence>?)
data class Location(val name: String?, val lat: Double?, val lon: Double?, val precision: String?)
data class DuplicateCandidate(val complaint_id: String?, val score: Double?, val reason: String?)
data class Safety(val hazard: Boolean?, val reason: String?, val advice: String?)
data class HealthResponse(val status: String?, val model: String?)

data class AnalyzeResponse(
    val id: String?,
    val redacted_text: String?,
    val normalized_text: String?,
    val native_script: String?,
    val romanized_text: String? = null,
    val input_script: String? = null,
    val reply: Reply? = null,
    val tokens: List<Token>?,
    val entities: List<Entity>?,
    val department: Prediction?,
    val urgency: Prediction?,
    val location: Location?,
    val duplicate_candidates: List<DuplicateCandidate>?,
    val safety: Safety?,
    val review_required: Boolean?,
    val review_reasons: List<String>?,
    val model_status: String?
)

// ---- Officer dashboard ----
data class ComplaintRow(
    val id: String?,
    val redacted_text: String?,
    val normalized_text: String?,
    val issue: String?,
    val location: String?,
    val lat: Double?,
    val lon: Double?,
    val department: String?,
    val urgency: String?,
    val hazard: Int?,
    val status: String?,
    val created_at: String?,
    val incident_id: String?
)

data class IncidentRow(val id: String?, val created_at: String?, val members: List<ComplaintRow>?)

data class Analytics(
    val total: Int?,
    val open: Int?,
    val hazards: Int?,
    val unknown_location: Int?,
    val incidents: Int?,
    val by_department: Map<String, Int>?,
    val by_location: Map<String, Int>?,
    val by_status: Map<String, Int>?
)

data class MetricRow(val model: String?, val task: String?, val split: String?, val macro_f1: Double?, val accuracy: Double?, val n: Int?)

data class EventRow(
    val id: Int?,
    val complaint_id: String?,
    val incident_id: String?,
    val actor: String?,
    val action: String?,
    val before_json: String?,
    val after_json: String?,
    val reason: String?,
    val ts: String?
)

data class ReviewReq(val actor: String, val reason: String, val department: String? = null, val urgency: String? = null, val status: String? = null)
data class MergeReq(val complaint_ids: List<String>, val actor: String, val reason: String)
data class SplitReq(val complaint_id: String, val actor: String, val reason: String)

data class Reply(val language: String?, val text: String?, val note: String?)
