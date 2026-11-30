package com.example.civicplus

import android.content.Context
import android.content.SharedPreferences
import com.google.gson.Gson
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.PATCH
import retrofit2.http.POST
import retrofit2.http.Path
import java.util.concurrent.TimeUnit

interface CivicApi {
    @POST("complaints/analyze") suspend fun analyze(@Body req: AnalyzeRequest): AnalyzeResponse
    @POST("complaints") suspend fun save(@Body req: AnalyzeRequest): AnalyzeResponse
    @GET("health") suspend fun health(): HealthResponse

    @GET("complaints/{id}") suspend fun complaint(@Path("id") id: String): ComplaintRow
    @GET("complaints/{id}/timeline") suspend fun timeline(@Path("id") id: String): List<EventRow>

    @GET("dashboard/complaints") suspend fun dashboardComplaints(): List<ComplaintRow>
    @GET("incidents") suspend fun incidents(): List<IncidentRow>
    @GET("analytics") suspend fun analytics(): Analytics
    @GET("dashboard/metrics") suspend fun metrics(): List<MetricRow>
    @GET("dashboard/events") suspend fun events(): List<EventRow>
    @GET("dashboard/eval") suspend fun evalReport(): EvalReport
    @PATCH("complaints/{id}/review") suspend fun review(@Path("id") id: String, @Body req: ReviewReq): ComplaintRow
    @POST("incidents/merge") suspend fun merge(@Body req: MergeReq): IncidentRow
    @POST("incidents/{id}/split") suspend fun split(@Path("id") id: String, @Body req: SplitReq): Map<String, Any?>
}

object ApiClient {
    const val DEFAULT_URL = "http://10.0.2.2:8000/"

    val gson = Gson()
    private var prefs: SharedPreferences? = null

    private val http = OkHttpClient.Builder()
        .connectTimeout(5, TimeUnit.SECONDS)
        .readTimeout(30, TimeUnit.SECONDS)
        .build()

    var baseUrl: String = DEFAULT_URL
        private set

    @Volatile
    var api: CivicApi = build(DEFAULT_URL)
        private set

    fun init(context: Context) {
        prefs = context.getSharedPreferences("civicpulse", Context.MODE_PRIVATE)
        setBaseUrl(prefs?.getString("base_url", DEFAULT_URL) ?: DEFAULT_URL, save = false)
    }

    fun setBaseUrl(raw: String, save: Boolean = true): Boolean {
        var url = raw.trim()
        if (url.isEmpty()) return false
        if (!url.startsWith("http://") && !url.startsWith("https://")) url = "http://$url"
        if (!url.endsWith("/")) url += "/"
        return try {
            api = build(url)
            baseUrl = url
            if (save) prefs?.edit()?.putString("base_url", url)?.apply()
            true
        } catch (e: IllegalArgumentException) {
            false
        }
    }

    private fun build(url: String): CivicApi = Retrofit.Builder()
        .baseUrl(url)
        .client(http)
        .addConverterFactory(GsonConverterFactory.create(gson))
        .build()
        .create(CivicApi::class.java)
}
