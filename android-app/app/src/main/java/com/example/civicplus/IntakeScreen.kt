package com.example.civicplus

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

val EXAMPLES = listOf(
    "Silk Board pothole" to "Silk Board hatra huge pothole, 3 days aaytu",
    "Paraphrase" to "big pothole near silk board junction since 3 days",
    "Other junction" to "huge pothole near Hebbal 3 days aaytu",
    "Live wire" to "live wire hanging near Majestic bus stand",
    "Wire repaired" to "wire repaired yesterday near Majestic",
    "Water illa" to "Jayanagar alli water supply illa 2 dina inda",
    "ಕನ್ನಡ ಗುಂಡಿ" to "ಸಿಲ್ಕ್ ಬೋರ್ಡ್ ಹತ್ರ ದೊಡ್ಡ ಗುಂಡಿ ಇದೆ, ಮೂರು ದಿನ ಆಯ್ತು",
    "ಕನ್ನಡ ತಂತಿ" to "ಮೆಜೆಸ್ಟಿಕ್ ಹತ್ರ ಕರೆಂಟ್ ತಂತಿ ಬಿದ್ದಿದೆ",
    "ಕನ್ನಡ ನೀರು" to "ಜಯನಗರದಲ್ಲಿ ನೀರು ಬರ್ತಿಲ್ಲ ೨ ದಿನದಿಂದ",
)

fun tokenColor(label: String?): Color = when (label) {
    "KN", "MIXED" -> CP.Amber
    "EN", "LOCATION", "NAME" -> CP.Text
    else -> CP.Muted
}

fun entityColor(label: String?): Color = when (label) {
    "ISSUE", "HAZARD" -> CP.Amber
    "LOCATION", "LANDMARK", "DURATION" -> CP.Text
    else -> CP.Muted
}

fun pct(p: Double?) = if (p == null) "n/a" else "${(p * 100).toInt()}%"

@Composable
fun IntakeScreen(vm: IntakeViewModel) {
    val context = LocalContext.current
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            val content = runCatching {
                context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
            }.getOrNull()
            if (content != null) vm.importCsv(content) else vm.reportImportError()
        }
    }
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        GlassCard {
            Text("Report a civic issue", fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = CP.Text)
            Text("Type in ಕನ್ನಡ, Kanglish or English. Analysis updates as you type.", fontSize = 12.sp, color = CP.Muted)
            Spacer(Modifier.height(12.dp))
            OutlinedTextField(
                value = vm.text,
                onValueChange = vm::onTextChange,
                placeholder = { Text("e.g. Silk Board hatra huge pothole, 3 days aaytu", color = CP.Muted) },
                modifier = Modifier.fillMaxWidth().heightIn(min = 110.dp),
                shape = RoundedCornerShape(14.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = CP.Bg1,
                    unfocusedBorderColor = CP.GlassBorder,
                    focusedTextColor = CP.Text,
                    unfocusedTextColor = CP.Text,
                    cursorColor = CP.Bg1,
                    focusedContainerColor = Color.White,
                    unfocusedContainerColor = CP.Soft
                )
            )
            Spacer(Modifier.height(10.dp))
            Text("Try a demo", fontSize = 11.sp, color = CP.Muted)
            Spacer(Modifier.height(6.dp))
            WrapRow(spacing = 8.dp) {
                EXAMPLES.forEach { (label, txt) -> Pill(label) { vm.onTextChange(txt) } }
            }
            Spacer(Modifier.height(14.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Button(
                    onClick = vm::save,
                    enabled = vm.text.isNotBlank() && !vm.saving,
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = CP.Amber, contentColor = CP.Bg1,
                        disabledContainerColor = Color(0xFFEDEDED), disabledContentColor = CP.Muted
                    )
                ) { Text(if (vm.saving) "Saving…" else "Submit complaint", fontWeight = FontWeight.Bold) }
                Spacer(Modifier.width(10.dp))
                Pill(if (vm.importing) "Importing…" else "Import CSV") {
                    if (!vm.importing) picker.launch("*/*")
                }
            }
            vm.saveMessage?.let {
                Spacer(Modifier.height(6.dp))
                Text(it, fontSize = 12.sp, color = CP.Muted)
            }
            Spacer(Modifier.height(4.dp))
            Text("Got a tracking code like CP-1A2B3C4D? Check its status in the Track tab.", fontSize = 11.sp, color = CP.Muted)
        }
        vm.savedRef?.let { ReferenceCard(it) }
        vm.savedReply?.let { rp -> rp.text?.let { ReplyCard("Reply to send the citizen", it, rp.language) } }
        when (val s = vm.state) {
            IntakeState.Idle -> GlassCard {
                Text("Start typing or tap a demo. Tags, details, route, urgency and location appear here live.", color = CP.Muted)
            }
            IntakeState.Loading -> GlassCard {
                Text("Analyzing…", color = CP.Muted)
                Spacer(Modifier.height(8.dp))
                LinearProgressIndicator(Modifier.fillMaxWidth(), color = CP.Amber, trackColor = Color(0xFFEDEDED))
            }
            is IntakeState.Error -> AlertCard("Can't analyze", listOf(s.message), solid = false)
            is IntakeState.Result -> ResultView(s.data, s.note)
        }
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun AlertCard(title: String, lines: List<String>, solid: Boolean) {
    val shape = RoundedCornerShape(18.dp)
    Column(
        Modifier.fillMaxWidth().clip(shape)
            .background(if (solid) CP.Amber else Color.White)
            .border(if (solid) 2.dp else 1.dp, if (solid) CP.Bg1 else CP.GlassBorder, shape)
            .padding(16.dp)
    ) {
        Text(title, fontWeight = FontWeight.Bold, color = CP.Bg1, fontSize = 16.sp)
        lines.forEach { Text(it, color = CP.Bg1, fontSize = 13.sp, modifier = Modifier.padding(top = 4.dp)) }
    }
}

@Composable
fun ResultView(r: AnalyzeResponse, note: String?) {
    val safety = r.safety
    if (safety != null && safety.hazard == true) {
        AlertCard("⚠ Possible active hazard", listOfNotNull(safety.reason, safety.advice), solid = true)
    }
    note?.let { AlertCard("Prediction unavailable", listOf(it), solid = false) }
    val reasons = r.review_reasons.orEmpty()
    if (r.review_required == true && reasons.isNotEmpty()) {
        GlassCard {
            SectionTitle("Needs human review")
            Spacer(Modifier.height(8.dp))
            WrapRow(spacing = 6.dp) { reasons.forEach { Pill(it, color = CP.Amber) } }
        }
    }
    GlassCard {
        SectionTitle("Language tags")
        Spacer(Modifier.height(10.dp))
        val tokens = r.tokens.orEmpty().filter { t -> t.surface?.any { it.isLetterOrDigit() } == true }
        WrapRow(spacing = 6.dp) { tokens.forEach { TokenChip(it) } }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            listOf("KN" to CP.Amber, "MIXED" to CP.Amber, "EN" to CP.Text, "LOCATION" to CP.Text).forEach { (l, c) ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(8.dp).clip(RoundedCornerShape(50)).background(c))
                    Spacer(Modifier.width(4.dp))
                    Text(l, fontSize = 10.sp, color = CP.Muted)
                }
            }
        }
    }
    GlassCard {
        SectionTitle("Views")
        Spacer(Modifier.height(8.dp))
        Text("Normalized", fontSize = 11.sp, color = CP.Muted)
        Text(r.normalized_text ?: "—", color = CP.Text)
        Spacer(Modifier.height(8.dp))
        if (r.input_script == "kannada") {
            Text("Kannada script detected · read as", fontSize = 11.sp, color = CP.Muted)
            Text(r.romanized_text ?: "—", color = CP.Text)
            Spacer(Modifier.height(8.dp))
        }
        Text("Kannada script", fontSize = 11.sp, color = CP.Muted)
        Text(r.native_script ?: "—", fontSize = 16.sp, color = CP.AmberText)
    }
    GlassCard {
        SectionTitle("Extracted details")
        Spacer(Modifier.height(10.dp))
        val ents = r.entities.orEmpty()
        if (ents.isEmpty()) Text("Nothing extracted", color = CP.Muted)
        WrapRow(spacing = 6.dp) {
            ents.forEach { e -> Pill("${e.label?.lowercase()}: ${e.surface}", color = entityColor(e.label)) }
        }
    }
    GlassCard {
        SectionTitle("Routing")
        Spacer(Modifier.height(10.dp))
        PredictionBlock("Department", r.department, CP.Amber)
        Spacer(Modifier.height(16.dp))
        PredictionBlock("Urgency", r.urgency, if (r.urgency?.label == "CRITICAL") CP.Amber else CP.Bg1)
    }
    r.reply?.let { rp -> rp.text?.let { ReplyCard("Draft reply to citizen", it, rp.language) } }
    GlassCard {
        SectionTitle("Location")
        Spacer(Modifier.height(10.dp))
        val l = r.location
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("📍 " + (l?.name ?: "Unknown location"), fontWeight = FontWeight.SemiBold, color = CP.Text, modifier = Modifier.weight(1f))
            Pill(l?.precision ?: "unknown", color = if (l?.lat != null) CP.Text else CP.Amber)
        }
        Spacer(Modifier.height(6.dp))
        if (l?.lat != null && l.lon != null) {
            Text("~%.4f, %.4f · landmark centre, not the exact site".format(l.lat, l.lon), fontSize = 12.sp, color = CP.Muted)
        } else {
            Text("Not pinned on the map. Sent to the unknown-location queue.", fontSize = 12.sp, color = CP.Muted)
        }
    }
    GlassCard {
        SectionTitle("Possible duplicates")
        Spacer(Modifier.height(8.dp))
        val dupes = r.duplicate_candidates.orEmpty()
        if (dupes.isEmpty()) Text("No matching incident nearby", color = CP.Muted)
        dupes.forEach { d ->
            Text("${d.complaint_id} · score ${"%.2f".format(d.score ?: 0.0)}", fontWeight = FontWeight.SemiBold, color = CP.AmberText)
            Text(d.reason ?: "", fontSize = 12.sp, color = CP.Muted)
            Spacer(Modifier.height(6.dp))
        }
    }
}

@Composable
fun TokenChip(t: Token) {
    val c = tokenColor(t.label)
    val shape = RoundedCornerShape(10.dp)
    val bg = if (c == CP.Amber) CP.Amber.copy(alpha = 0.22f) else CP.Soft
    Column(
        Modifier.clip(shape).background(bg).border(1.dp, if (c == CP.Amber) CP.Amber else CP.GlassBorder, shape)
            .padding(horizontal = 8.dp, vertical = 4.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(t.surface ?: "", color = CP.Text, fontWeight = FontWeight.Medium, fontSize = 14.sp)
        Text(t.label ?: "?", color = readable(c), fontSize = 9.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
fun PredictionBlock(title: String, p: Prediction?, color: Color) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(title, color = CP.Muted, modifier = Modifier.weight(1f))
        Text(p?.label ?: "not predicted", fontWeight = FontWeight.Bold, color = if (p?.label == null) CP.Muted else readable(color))
        Spacer(Modifier.width(8.dp))
        Text(pct(p?.confidence), fontSize = 12.sp, color = CP.Muted)
    }
    Spacer(Modifier.height(6.dp))
    Bar((p?.confidence ?: 0.0).toFloat(), color)
    p?.top?.getOrNull(1)?.let { alt ->
        Text("Runner-up: ${alt.label} (${pct(alt.probability)})", fontSize = 12.sp, color = CP.Muted, modifier = Modifier.padding(top = 4.dp))
    }
    val why = p?.evidence.orEmpty().mapNotNull { it.feature }.take(4)
    if (why.isNotEmpty()) Text("Why: " + why.joinToString(" · "), fontSize = 12.sp, color = CP.Muted)
}
