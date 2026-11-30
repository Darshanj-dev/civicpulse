package com.example.civicplus

data class TaskRow(
    val task: String?, val metric: String?,
    val classical_name: String?, val classical: Double?,
    val baseline_name: String?, val baseline: Double?,
    val transformer_name: String?, val transformer: Double?,
    val n: Int?, val note: String?
)

data class SelPoint(val threshold: Double?, val coverage: Double?, val accuracy: Double?)

data class FailureRow(val input: String?, val check: String?, val expected: String?, val got: String?, val cause: String?)

data class EvalReport(
    val data_note: String?,
    val tasks: List<TaskRow>?,
    val selective: List<SelPoint>?,
    val failures: List<FailureRow>?,
    val stress_total: Int?,
    val stress_passed: Int?,
    val critical_recall: Double?,
    val false_critical: Int?
)
