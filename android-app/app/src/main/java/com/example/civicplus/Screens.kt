package com.example.civicplus

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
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

val URGENCY_RANK = mapOf("CRITICAL" to 0, "HIGH" to 1, "MEDIUM" to 2, "LOW" to 3, "UNKNOWN" to 4)
val DEPTS = listOf("ROADS", "WASTE", "WATER", "DRAINAGE", "STREETLIGHT", "ELECTRICITY", "PUBLIC_HEALTH", "OTHER_REVIEW")
val URGS = listOf("LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN")
val STATUS_LIST = listOf("new", "assigned", "in_progress", "resolved", "reopened")

// ---------------------------------------------------------------- shared pieces
@Composable
fun ScreenColumn(content: @Composable ColumnScope.() -> Unit) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
        content = content
    )
}

@Composable
fun StatusLine(vm: DashboardViewModel) {
    vm.error?.let { AlertCard("Problem", listOf(it), solid = false) }
    vm.message?.let { Text(it, color = CP.AmberText, fontSize = 13.sp, fontWeight = FontWeight.Medium) }
}

@Composable
fun RefreshRow(title: String, subtitle: String, vm: DashboardViewModel) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(title, fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = CP.Text)
            Text(subtitle, fontSize = 12.sp, color = CP.Muted)
        }
        Pill(if (vm.loading) "Loading…" else "Refresh") { vm.refresh() }
    }
}

@Composable
fun StatTile(label: String, value: Int?, highlight: Boolean, modifier: Modifier) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier.clip(shape).background(if (highlight) CP.Amber else CP.Soft)
            .border(1.dp, if (highlight) CP.Amber else CP.GlassBorder, shape).padding(14.dp)
    ) {
        Text(value?.toString() ?: "–", fontSize = 26.sp, fontWeight = FontWeight.Bold, color = CP.Bg1)
        Text(label, fontSize = 12.sp, color = if (highlight) CP.Bg1 else CP.Muted)
    }
}

@Composable
fun CountBars(title: String, data: Map<String, Int>?) {
    GlassCard {
        SectionTitle(title)
        Spacer(Modifier.height(8.dp))
        val entries = data.orEmpty().entries.toList()
        if (entries.isEmpty()) Text("No data yet", color = CP.Muted)
        val max = (entries.maxOfOrNull { it.value } ?: 1).coerceAtLeast(1)
        entries.take(8).forEach { (k, v) ->
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 3.dp)) {
                Text(k, fontSize = 13.sp, color = CP.Text, modifier = Modifier.width(120.dp), maxLines = 1, overflow = TextOverflow.Ellipsis)
                Box(Modifier.weight(1f)) { Bar(v.toFloat() / max, CP.Amber) }
                Spacer(Modifier.width(8.dp))
                Text("$v", fontSize = 13.sp, color = CP.Text, fontWeight = FontWeight.SemiBold)
            }
        }
    }
}

// ---------------------------------------------------------------- Command center
@Composable
fun CommandScreen(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    val a = vm.analytics
    ScreenColumn {
        RefreshRow("Command center", "Live counts from the backend", vm)
        StatusLine(vm)
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            StatTile("Open reports", a?.open, false, Modifier.weight(1f))
            StatTile("Active hazards", a?.hazards, (a?.hazards ?: 0) > 0, Modifier.weight(1f))
        }
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            StatTile("Unknown location", a?.unknown_location, false, Modifier.weight(1f))
            StatTile("Incidents", a?.incidents, false, Modifier.weight(1f))
        }
        CountBars("Officer workload by department", a?.by_department)
        CountBars("Reports by area", a?.by_location)
        CountBars("Status", a?.by_status)
        Text("Counts show reporting activity, not true prevalence. Quiet areas are not necessarily fine.", fontSize = 12.sp, color = CP.Muted)
        Spacer(Modifier.height(24.dp))
    }
}

// ---------------------------------------------------------------- Triage queue
@Composable
fun TriageScreen(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    var filter by remember { mutableStateOf("ALL") }
    var expanded by remember { mutableStateOf<String?>(null) }
    val rows = vm.complaints
        .filter {
            filter == "ALL" || (filter == "OPEN" && it.status != "resolved") ||
                (filter == "HAZARD" && it.hazard == 1) || it.department == filter
        }
        .sortedWith(compareBy<ComplaintRow>({ if (it.hazard == 1 && it.status != "resolved") 0 else 1 }, { URGENCY_RANK[it.urgency] ?: 5 }))
    ScreenColumn {
        RefreshRow("Triage queue", "Hazards first, then urgency · ${rows.size} shown", vm)
        StatusLine(vm)
        OutlinedTextField(
            value = vm.actor,
            onValueChange = { vm.actor = it },
            label = { Text("Officer name (logged on every change)") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth()
        )
        WrapRow(spacing = 6.dp) {
            (listOf("ALL", "OPEN", "HAZARD") + DEPTS).forEach { f -> Pill(f, selected = filter == f) { filter = f } }
        }
        if (rows.isEmpty()) GlassCard { Text("No complaints yet. Submit some from the Intake tab.", color = CP.Muted) }
        rows.forEach { c ->
            ComplaintCard(c, expanded == c.id, { expanded = if (expanded == c.id) null else c.id }, vm)
        }
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun ComplaintCard(c: ComplaintRow, open: Boolean, onToggle: () -> Unit, vm: DashboardViewModel) {
    val hazard = c.hazard == 1 && c.status != "resolved"
    GlassCard(accent = if (hazard) CP.Bg1 else null, tint = if (hazard) CP.Amber else Color.White) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(c.id ?: "?", fontWeight = FontWeight.Bold, color = CP.Text, modifier = Modifier.weight(1f))
            if (hazard) Text("⚠ HAZARD", fontWeight = FontWeight.Bold, color = CP.Bg1, fontSize = 12.sp)
        }
        Text(c.redacted_text ?: "", color = CP.Text, modifier = Modifier.padding(vertical = 6.dp))
        WrapRow(spacing = 6.dp) {
            Pill(c.department ?: "no department", color = CP.Amber)
            Pill(c.urgency ?: "no urgency")
            Pill(c.status ?: "new")
            Pill("📍 " + (c.location ?: "unknown"))
            c.incident_id?.let { Pill("in $it", color = CP.Amber) }
        }
        Spacer(Modifier.height(8.dp))
        Text(
            if (open) "Hide officer actions ▲" else "Officer actions ▼",
            color = CP.AmberText, fontWeight = FontWeight.SemiBold, fontSize = 13.sp,
            modifier = Modifier.clickable(onClick = onToggle)
        )
        val id = c.id
        if (open && id != null) {
            Spacer(Modifier.height(8.dp))
            SectionTitle("Status")
            Spacer(Modifier.height(4.dp))
            WrapRow(spacing = 6.dp) { STATUS_LIST.forEach { s -> Pill(s, selected = c.status == s) { vm.review(id, status = s) } } }
            Spacer(Modifier.height(8.dp))
            SectionTitle("Correct department")
            Spacer(Modifier.height(4.dp))
            WrapRow(spacing = 6.dp) { DEPTS.forEach { d -> Pill(d, selected = c.department == d) { vm.review(id, department = d) } } }
            Spacer(Modifier.height(8.dp))
            SectionTitle("Correct urgency")
            Spacer(Modifier.height(4.dp))
            WrapRow(spacing = 6.dp) { URGS.forEach { u -> Pill(u, selected = c.urgency == u) { vm.review(id, urgency = u) } } }
        }
    }
}

// ---------------------------------------------------------------- Incident map
@Composable
fun MapScreen(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    val located = vm.complaints.filter { it.lat != null && it.lon != null }
    val unknown = vm.complaints.filter { it.lat == null }
    val groups = located.groupBy { it.location ?: "?" }
    ScreenColumn {
        RefreshRow("Incident map", "${located.size} approximate pins · ${unknown.size} unknown location", vm)
        StatusLine(vm)
        GlassCard {
            SectionTitle("Bengaluru · approximate landmark centres")
            Spacer(Modifier.height(8.dp))
            Canvas(Modifier.fillMaxWidth().height(320.dp).clip(RoundedCornerShape(12.dp)).background(CP.Soft)) {
                val minLat = 12.82; val maxLat = 13.10; val minLon = 77.45; val maxLon = 77.80
                for (i in 1..3) {
                    val x = size.width * i / 4f
                    val y = size.height * i / 4f
                    drawLine(Color(0xFFE0E0E0), Offset(x, 0f), Offset(x, size.height))
                    drawLine(Color(0xFFE0E0E0), Offset(0f, y), Offset(size.width, y))
                }
                groups.values.forEach { g ->
                    val p = g.first()
                    val x = ((p.lon!! - minLon) / (maxLon - minLon)).toFloat() * size.width
                    val y = (1f - ((p.lat!! - minLat) / (maxLat - minLat)).toFloat()) * size.height
                    val r = (12f + 6f * g.size).coerceAtMost(48f)
                    val hz = g.any { it.hazard == 1 && it.status != "resolved" }
                    drawCircle(CP.Amber.copy(alpha = 0.35f), radius = r * 1.6f, center = Offset(x, y))
                    drawCircle(if (hz) CP.Bg1 else CP.Amber, radius = r * 0.6f, center = Offset(x, y))
                }
            }
            Spacer(Modifier.height(8.dp))
            groups.forEach { (name, g) -> Text("📍 $name · ${g.size} report(s)", fontSize = 13.sp, color = CP.Text) }
            Spacer(Modifier.height(4.dp))
            Text("Black dot = active hazard. Bigger circle = more reports. Hotspots show reporting activity, not true prevalence.", fontSize = 12.sp, color = CP.Muted)
        }
        GlassCard {
            SectionTitle("Unknown-location queue")
            Spacer(Modifier.height(8.dp))
            if (unknown.isEmpty()) Text("Empty", color = CP.Muted)
            unknown.forEach { Text("${it.id}: ${it.redacted_text}", fontSize = 13.sp, color = CP.Text, modifier = Modifier.padding(vertical = 3.dp)) }
            Text("Never guessed onto the map. An officer must confirm the place.", fontSize = 12.sp, color = CP.Muted)
        }
        Spacer(Modifier.height(24.dp))
    }
}

// ---------------------------------------------------------------- Incident fusion
@Composable
fun IncidentScreen(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    val loose = vm.complaints.filter { it.incident_id == null && it.id != null }
    ScreenColumn {
        RefreshRow("Incident fusion", "Merge reports of the same physical issue. Officer confirms every merge.", vm)
        StatusLine(vm)
        GlassCard {
            SectionTitle("Select reports to merge (${vm.selected.size} selected)")
            Spacer(Modifier.height(8.dp))
            if (loose.isEmpty()) Text("No unmerged reports.", color = CP.Muted)
            loose.forEach { c ->
                val id = c.id!!
                val sel = id in vm.selected
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp))
                        .background(if (sel) CP.Amber.copy(alpha = 0.25f) else Color.Transparent)
                        .clickable { vm.toggle(id) }.padding(8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(if (sel) "☑" else "☐", fontSize = 18.sp, color = CP.Text)
                    Spacer(Modifier.width(8.dp))
                    Column(Modifier.weight(1f)) {
                        Text("$id · ${c.location ?: "unknown"} · ${c.issue ?: "?"}", fontWeight = FontWeight.SemiBold, fontSize = 13.sp, color = CP.Text)
                        Text(c.redacted_text ?: "", fontSize = 12.sp, color = CP.Muted, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            Button(
                onClick = { vm.merge() },
                enabled = vm.selected.size >= 2,
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = CP.Amber, contentColor = CP.Bg1,
                    disabledContainerColor = Color(0xFFEDEDED), disabledContentColor = CP.Muted
                )
            ) { Text("Merge into one incident", fontWeight = FontWeight.Bold) }
        }
        SectionTitle("Incidents (${vm.incidents.size})")
        if (vm.incidents.isEmpty()) GlassCard { Text("No incidents yet.", color = CP.Muted) }
        vm.incidents.filter { it.id != null }.forEach { inc ->
            val iid = inc.id!!
            GlassCard(accent = CP.Amber) {
                Text("$iid · ${inc.members.orEmpty().size} linked reports", fontWeight = FontWeight.Bold, color = CP.Text)
                inc.members.orEmpty().forEach { m ->
                    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 4.dp)) {
                        Column(Modifier.weight(1f)) {
                            Text(m.id ?: "?", fontWeight = FontWeight.SemiBold, fontSize = 13.sp, color = CP.Text)
                            Text(m.redacted_text ?: "", fontSize = 12.sp, color = CP.Muted, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        }
                        m.id?.let { mid -> Pill("Split / undo") { vm.split(iid, mid) } }
                    }
                }
            }
        }
        GlassCard {
            SectionTitle("Audit trail")
            Spacer(Modifier.height(8.dp))
            if (vm.events.isEmpty()) Text("No officer actions yet.", color = CP.Muted)
            vm.events.take(20).forEach { e ->
                Text(
                    "${e.ts?.take(19)?.replace('T', ' ') ?: ""} · ${e.actor ?: ""} · ${e.action ?: ""} ${e.complaint_id ?: ""} ${e.incident_id ?: ""}",
                    fontSize = 12.sp, color = CP.Text
                )
                Text("Reason: ${e.reason ?: ""}" + (e.after_json?.let { " → $it" } ?: ""), fontSize = 11.sp, color = CP.Muted)
                Spacer(Modifier.height(4.dp))
            }
        }
        Spacer(Modifier.height(24.dp))
    }
}

// ---------------------------------------------------------------- NLP lab
@Composable
fun NlpLabScreen(vm: DashboardViewModel) {
    LaunchedEffect(Unit) { vm.refresh() }
    ScreenColumn {
        RefreshRow("NLP lab", "Real metrics from training runs only", vm)
        StatusLine(vm)
        GlassCard {
            SectionTitle("Classical vs transformer")
            Spacer(Modifier.height(8.dp))
            if (vm.metrics.isEmpty()) Text("No metrics yet. Label data, run train.py, then refresh.", color = CP.Muted)
            vm.metrics.forEach { m ->
                Row(Modifier.padding(top = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("${m.model} · ${m.task} · ${m.split}", fontSize = 13.sp, color = CP.Text, modifier = Modifier.weight(1f))
                    Text("F1 ${"%.2f".format(m.macro_f1 ?: 0.0)}", fontWeight = FontWeight.Bold, color = CP.AmberText)
                    Spacer(Modifier.width(8.dp))
                    Text("n=${m.n ?: 0}", fontSize = 12.sp, color = CP.Muted)
                }
                Spacer(Modifier.height(4.dp))
                Bar((m.macro_f1 ?: 0.0).toFloat(), CP.Amber)
            }
            Spacer(Modifier.height(8.dp))
            Text("Transformer (mBERT) rows appear once the Colab run saves models/metrics_transformer.json.", fontSize = 12.sp, color = CP.Muted)
        }
        GlassCard {
            SectionTitle("Failure gallery")
            Spacer(Modifier.height(8.dp))
            Text("Add the five real misclassifications from the held-out test set after evaluation. No invented examples.", color = CP.Muted)
        }
        Spacer(Modifier.height(24.dp))
    }
}
