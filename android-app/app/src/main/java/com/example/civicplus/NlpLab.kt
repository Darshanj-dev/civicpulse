package com.example.civicplus

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import retrofit2.HttpException

@Composable
fun NlpLabFull(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    val r = vm.evalReport
    ScreenColumn {
        RefreshRow("NLP lab", "Classical vs transformer on all six tasks", vm)
        StatusLine(vm)
        if (r?.tasks.isNullOrEmpty()) {
            AlertCard("No evaluation yet", listOf("On the laptop run: .venv/bin/python evaluate.py, then tap Refresh."), solid = false)
        }
        r?.data_note?.let { Text(it, fontSize = 12.sp, color = CP.Muted) }
        r?.tasks.orEmpty().forEach { TaskCard(it) }
        SelectiveCard(r?.selective.orEmpty())
        StressCard(r)
        HazardCompareCard()
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun TaskCard(t: TaskRow) {
    GlassCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(t.task ?: "", fontWeight = FontWeight.Bold, color = CP.Text, modifier = Modifier.weight(1f))
            Text(t.metric ?: "", fontSize = 11.sp, color = CP.Muted)
        }
        Spacer(Modifier.height(8.dp))
        ScoreLine(t.classical_name ?: "classical", t.classical, CP.Amber)
        if (t.baseline_name != null) ScoreLine(t.baseline_name, t.baseline, Color(0xFFBDBDBD))
        ScoreLine(t.transformer_name ?: "transformer", t.transformer, CP.Bg1)
        t.note?.let { Text(it, fontSize = 11.sp, color = CP.Muted, modifier = Modifier.padding(top = 4.dp)) }
        t.n?.let { Text("n = $it", fontSize = 11.sp, color = CP.Muted) }
    }
}

@Composable
fun ScoreLine(name: String, v: Double?, color: Color) {
    Row(Modifier.padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(name, fontSize = 13.sp, color = CP.Text, modifier = Modifier.width(140.dp), maxLines = 1, overflow = TextOverflow.Ellipsis)
        Box(Modifier.weight(1f)) {
            if (v != null) Bar(v.toFloat(), color) else Text("not run", fontSize = 12.sp, color = CP.Muted)
        }
        Spacer(Modifier.width(8.dp))
        Text(v?.let { "%.2f".format(it) } ?: "–", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = CP.Text)
    }
}

@Composable
fun SelectiveCard(points: List<SelPoint>) {
    GlassCard {
        SectionTitle("Selective prediction · department")
        Spacer(Modifier.height(4.dp))
        Text("Answering only confident cases trades coverage for accuracy. The rest go to human review.", fontSize = 12.sp, color = CP.Muted)
        val pts = points.filter { it.coverage != null && it.accuracy != null }
        if (pts.isEmpty()) {
            Text("Run evaluate.py with a labels file to see this.", color = CP.Muted)
        } else {
            Canvas(Modifier.fillMaxWidth().height(170.dp).padding(top = 8.dp)) {
                val w = size.width
                val h = size.height
                val pad = 24f
                drawLine(Color(0xFFDDDDDD), Offset(pad, h - pad), Offset(w, h - pad))
                drawLine(Color(0xFFDDDDDD), Offset(pad, 0f), Offset(pad, h - pad))
                val xy = pts.sortedBy { it.coverage }.map { p ->
                    Offset(pad + (w - pad) * p.coverage!!.toFloat(), (h - pad) * (1f - p.accuracy!!.toFloat()))
                }
                for (i in 0 until xy.size - 1) drawLine(CP.Amber, xy[i], xy[i + 1], strokeWidth = 5f)
                xy.forEach { drawCircle(CP.Bg1, 6f, it) }
            }
            Text("x: share of cases answered · y: accuracy on those", fontSize = 11.sp, color = CP.Muted)
            Spacer(Modifier.height(4.dp))
            pts.forEach { p ->
                Text(
                    "confidence ≥ ${"%.1f".format(p.threshold ?: 0.0)} → answers ${pct(p.coverage)} at ${pct(p.accuracy)} accuracy",
                    fontSize = 12.sp, color = CP.Text
                )
            }
        }
    }
}

@Composable
fun StressCard(r: EvalReport?) {
    GlassCard {
        SectionTitle("Stress test and failure gallery")
        Spacer(Modifier.height(6.dp))
        if (r == null || r.stress_total == null) {
            Text("No stress-test results yet.", color = CP.Muted)
        } else {
            Text(
                "${r.stress_passed ?: 0} of ${r.stress_total} checks passed · critical recall ${r.critical_recall ?: "–"} · false hazard alarms ${r.false_critical ?: 0}",
                fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = CP.Text
            )
            Spacer(Modifier.height(8.dp))
            val fails = r.failures.orEmpty()
            if (fails.isEmpty()) Text("No failures on the stress set.", color = CP.Muted)
            fails.forEach { f -> FailureItem(f) }
        }
    }
}

@Composable
fun FailureItem(f: FailureRow) {
    val shape = RoundedCornerShape(12.dp)
    Column(
        Modifier.fillMaxWidth().padding(vertical = 4.dp).clip(shape).background(CP.Soft)
            .border(1.dp, CP.GlassBorder, shape).padding(10.dp)
    ) {
        Text(f.cause ?: "", fontWeight = FontWeight.Bold, fontSize = 12.sp, color = CP.AmberText)
        Text("\"${f.input ?: ""}\"", fontSize = 13.sp, color = CP.Text)
        Text("${f.check ?: ""}: expected ${f.expected ?: ""} · got ${f.got ?: ""}", fontSize = 12.sp, color = CP.Muted)
    }
}

suspend fun safetyOf(text: String): Safety? = try {
    ApiClient.api.analyze(AnalyzeRequest(text)).safety
} catch (e: HttpException) {
    val body = e.response()?.errorBody()?.string()
    runCatching { ApiClient.gson.fromJson(body, AnalyzeResponse::class.java).safety }.getOrNull() ?: throw e
}

@Composable
fun HazardCompareCard() {
    val pair = listOf("live wire hanging near Majestic bus stand", "wire repaired yesterday near Majestic")
    var results by remember { mutableStateOf<List<Safety?>?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    GlassCard {
        SectionTitle("Hazard vs repaired")
        Spacer(Modifier.height(4.dp))
        Text("Same words, opposite meaning. The safety rule reads negation and resolution.", fontSize = 12.sp, color = CP.Muted)
        Spacer(Modifier.height(8.dp))
        Pill("Run side by side") {
            scope.launch {
                error = null
                results = try {
                    pair.map { safetyOf(it) }
                } catch (e: CancellationException) {
                    throw e
                } catch (e: Exception) {
                    error = "Backend not reachable"
                    null
                }
            }
        }
        error?.let { Text(it, color = CP.Muted) }
        results?.let { res ->
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                pair.zip(res).forEach { (text, s) ->
                    val hz = s?.hazard == true
                    val shape = RoundedCornerShape(12.dp)
                    Column(
                        Modifier.weight(1f).clip(shape).background(if (hz) CP.Amber else CP.Soft)
                            .border(1.dp, if (hz) CP.Bg1 else CP.GlassBorder, shape).padding(10.dp)
                    ) {
                        Text("\"$text\"", fontSize = 12.sp, color = CP.Bg1)
                        Spacer(Modifier.height(6.dp))
                        Text(if (hz) "⚠ HAZARD · urgent review" else "✓ No active hazard", fontWeight = FontWeight.Bold, fontSize = 13.sp, color = CP.Bg1)
                        s?.reason?.let { Text(it, fontSize = 11.sp, color = CP.Bg1) }
                    }
                }
            }
        }
    }
}
