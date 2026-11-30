package com.example.civicplus

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.widget.Toast
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import retrofit2.HttpException

// ---------------------------------------------------------------- app-wide navigation
object Nav {
    var tab by mutableIntStateOf(1)
    var trackRef by mutableStateOf("")
    fun openTrack(id: String) {
        trackRef = id
        tab = 2
    }
}

// ---------------------------------------------------------------- tracking codes saved on this phone
object MyRefs {
    private const val KEY = "my_refs"
    private fun prefs(c: Context) = c.getSharedPreferences("civicpulse_refs", Context.MODE_PRIVATE)
    fun all(c: Context): List<String> =
        prefs(c).getString(KEY, "").orEmpty().split("\n").filter { it.isNotBlank() }
    fun add(c: Context, id: String) {
        val list = (listOf(id) + all(c).filter { it != id }).take(20)
        prefs(c).edit().putString(KEY, list.joinToString("\n")).apply()
    }
    fun clear(c: Context) = prefs(c).edit().remove(KEY).apply()
}

/** "cp 1a2b3c4d", "1A2B3C4D", "CP-1A2B-3C4D" -> "CP-1A2B3C4D". Null if it can't be a code. */
fun cleanRef(raw: String): String? {
    var s = raw.filter { it.isLetterOrDigit() && it.code < 128 }.uppercase()
    if (s.startsWith("CP")) s = s.drop(2)
    s = s.replace('O', '0')
    return if (Regex("[0-9A-F]{8}").matches(s)) "CP-$s" else null
}

fun copyText(c: Context, text: String) {
    val cm = c.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
    cm.setPrimaryClip(ClipData.newPlainText("CivicPulse tracking code", text))
    Toast.makeText(c, "Copied $text", Toast.LENGTH_SHORT).show()
}

fun pasteText(c: Context): String? {
    val cm = c.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
    return cm.primaryClip?.takeIf { it.itemCount > 0 }?.getItemAt(0)?.coerceToText(c)?.toString()
}

fun shareText(c: Context, id: String) {
    val msg = "My CivicPulse complaint tracking code: $id\nನನ್ನ ದೂರಿನ ಟ್ರ್ಯಾಕಿಂಗ್ ಕೋಡ್: $id"
    val send = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, msg) }
    c.startActivity(Intent.createChooser(send, "Share tracking code"))
}

// ---------------------------------------------------------------- shown after Submit
@Composable
fun ReferenceCard(id: String) {
    val context = LocalContext.current
    LaunchedEffect(id) { MyRefs.add(context, id) }
    val shape = RoundedCornerShape(18.dp)
    Column(
        Modifier.fillMaxWidth().clip(shape).background(CP.Amber).border(2.dp, CP.Bg1, shape).padding(16.dp)
    ) {
        Text("✓ Complaint submitted · ದೂರು ಸ್ವೀಕರಿಸಲಾಗಿದೆ", fontWeight = FontWeight.Bold, color = CP.Bg1)
        Spacer(Modifier.height(10.dp))
        Text("Your tracking code · ನಿಮ್ಮ ಟ್ರ್ಯಾಕಿಂಗ್ ಕೋಡ್", fontSize = 12.sp, color = CP.Bg1)
        SelectionContainer {
            Text(
                id, fontSize = 30.sp, fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace,
                color = CP.Bg1, letterSpacing = 2.sp
            )
        }
        Spacer(Modifier.height(10.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(
                onClick = { copyText(context, id) },
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(containerColor = CP.Bg1, contentColor = Color.White)
            ) { Text("Copy", fontWeight = FontWeight.Bold) }
            OutlinedButton(onClick = { shareText(context, id) }, shape = RoundedCornerShape(12.dp)) {
                Text("Share", color = CP.Bg1, fontWeight = FontWeight.Bold)
            }
            OutlinedButton(onClick = { Nav.openTrack(id) }, shape = RoundedCornerShape(12.dp)) {
                Text("Track", color = CP.Bg1, fontWeight = FontWeight.Bold)
            }
        }
        Spacer(Modifier.height(6.dp))
        Text("Saved on this phone. Find it any time in the Track tab.", fontSize = 11.sp, color = CP.Bg1)
    }
}

// ---------------------------------------------------------------- Track tab
private val STEPS = listOf(
    "new" to "Received · ಸ್ವೀಕರಿಸಲಾಗಿದೆ",
    "assigned" to "Assigned · ನಿಯೋಜಿಸಲಾಗಿದೆ",
    "in_progress" to "In progress · ಕೆಲಸ ನಡೆಯುತ್ತಿದೆ",
    "resolved" to "Resolved · ಪರಿಹರಿಸಲಾಗಿದೆ",
)

private fun actionLabel(a: String?) = when (a) {
    "created" -> "Submitted"
    "review" -> "Updated by officer"
    "merge" -> "Linked with similar reports"
    "split" -> "Unlinked from incident"
    "dissolve" -> "Incident closed"
    else -> a ?: ""
}

private fun changes(json: String?): String =
    json?.replace(Regex("[{}\"]"), "")?.replace(":", ": ")?.replace(",", " · ")?.replace('_', ' ').orEmpty()

private fun time(ts: String?) = ts?.take(16)?.replace('T', ' ')?.let { "$it UTC" } ?: ""

@Composable
fun TrackScreen() {
    val context = LocalContext.current
    var ref by remember { mutableStateOf(Nav.trackRef) }
    var row by remember { mutableStateOf<ComplaintRow?>(null) }
    var events by remember { mutableStateOf<List<EventRow>>(emptyList()) }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }
    var mine by remember { mutableStateOf(MyRefs.all(context)) }
    val scope = rememberCoroutineScope()

    fun lookup(raw: String) {
        val q = cleanRef(raw)
        if (q == null) {
            error = "That doesn't look like a tracking code. It looks like CP-1A2B3C4D (8 letters/numbers after CP-)."
            return
        }
        ref = q
        scope.launch {
            loading = true
            error = null
            try {
                row = ApiClient.api.complaint(q)
                events = ApiClient.api.timeline(q)
            } catch (e: CancellationException) {
                throw e
            } catch (e: HttpException) {
                row = null
                events = emptyList()
                error = if (e.code() == 404) "No complaint found with code $q. Check the code and try again." else "Server error ${e.code()}"
            } catch (e: Exception) {
                error = "Backend not reachable. Check Settings → server address."
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(Nav.trackRef) {
        if (Nav.trackRef.isNotBlank()) {
            lookup(Nav.trackRef)
            Nav.trackRef = ""
        }
    }

    ScreenColumn {
        Text("Track a complaint · ದೂರು ಸ್ಥಿತಿ", fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = CP.Text)
        Text("Enter or paste the tracking code you got after submitting.", fontSize = 12.sp, color = CP.Muted)
        GlassCard {
            OutlinedTextField(
                value = ref,
                onValueChange = { ref = it; error = null },
                label = { Text("Tracking code, e.g. CP-1A2B3C4D") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = { lookup(ref) },
                    enabled = ref.isNotBlank() && !loading,
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = CP.Amber, contentColor = CP.Bg1)
                ) { Text(if (loading) "Checking…" else "Check status", fontWeight = FontWeight.Bold) }
                Pill("Paste") {
                    val p = pasteText(context)
                    if (p.isNullOrBlank()) Toast.makeText(context, "Clipboard is empty", Toast.LENGTH_SHORT).show()
                    else { ref = p.trim(); lookup(p) }
                }
            }
        }

        if (mine.isNotEmpty()) {
            GlassCard {
                SectionTitle("My complaints on this phone · ನನ್ನ ದೂರುಗಳು")
                Spacer(Modifier.height(8.dp))
                WrapRow(spacing = 6.dp) {
                    mine.forEach { id -> Pill(id, selected = row?.id == id) { lookup(id) } }
                }
                Spacer(Modifier.height(6.dp))
                Pill("Clear list") { MyRefs.clear(context); mine = emptyList() }
            }
        }

        error?.let { AlertCard("Not found", listOf(it), solid = false) }

        row?.let { c ->
            if (c.hazard == 1 && c.status != "resolved") {
                AlertCard("⚠ Marked as a possible hazard", listOf("Sent for urgent review. In immediate danger call 112 or 1912 (BESCOM)."), solid = true)
            }
            GlassCard {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    SelectionContainer(Modifier.weight(1f)) {
                        Text(c.id ?: "", fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace, fontSize = 20.sp, color = CP.Text)
                    }
                    Pill("Copy") { c.id?.let { copyText(context, it) } }
                    Spacer(Modifier.width(6.dp))
                    Pill("Refresh") { c.id?.let { lookup(it) } }
                }
                Text("Submitted ${time(c.created_at)}", fontSize = 12.sp, color = CP.Muted)
                Spacer(Modifier.height(14.dp))
                StatusSteps(c.status ?: "new")
            }
            GlassCard {
                SectionTitle("Your complaint")
                Spacer(Modifier.height(6.dp))
                Text(c.redacted_text ?: "", color = CP.Text, fontSize = 15.sp)
                Spacer(Modifier.height(10.dp))
                WrapRow(spacing = 6.dp) {
                    Pill(c.department?.replace('_', ' ') ?: "department pending", color = CP.Amber)
                    Pill("urgency: " + (c.urgency ?: "pending"))
                    Pill("📍 " + (c.location ?: "location to be confirmed"))
                }
                c.incident_id?.let {
                    Spacer(Modifier.height(8.dp))
                    Text("Linked with other reports of the same problem ($it).", fontSize = 12.sp, color = CP.Muted)
                }
                Spacer(Modifier.height(6.dp))
                Text("Phone numbers and emails were removed before saving.", fontSize = 11.sp, color = CP.Muted)
            }
            TrackLocationCard(c)
            GlassCard {
                SectionTitle("History")
                Spacer(Modifier.height(10.dp))
                events.forEach { e ->
                    Row {
                        Box(Modifier.padding(top = 5.dp).size(8.dp).clip(CircleShape).background(CP.Amber))
                        Spacer(Modifier.width(10.dp))
                        Column {
                            Text(actionLabel(e.action), fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = CP.Text)
                            Text(time(e.ts), fontSize = 11.sp, color = CP.Muted)
                            val ch = changes(e.after_json)
                            if (ch.isNotBlank()) Text(ch, fontSize = 12.sp, color = CP.AmberText)
                            if (!e.reason.isNullOrBlank() && e.action != "created") Text("Note: ${e.reason}", fontSize = 12.sp, color = CP.Muted)
                        }
                    }
                    Spacer(Modifier.height(10.dp))
                }
                Text("Status updates are prototype events, not official government actions.", fontSize = 11.sp, color = CP.Muted)
            }
        }
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun StatusSteps(status: String) {
    val current = when (status) {
        "reopened" -> 0
        else -> STEPS.indexOfFirst { it.first == status }.coerceAtLeast(0)
    }
    if (status == "reopened") {
        Text("Reopened · ಮತ್ತೆ ತೆರೆಯಲಾಗಿದೆ", fontWeight = FontWeight.Bold, color = CP.AmberText)
        Spacer(Modifier.height(8.dp))
    }
    STEPS.forEachIndexed { i, (_, label) ->
        val done = i <= current
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                Modifier.size(22.dp).clip(CircleShape)
                    .background(if (done) CP.Amber else Color.White)
                    .border(2.dp, if (done) CP.Bg1 else CP.GlassBorder, CircleShape),
                contentAlignment = Alignment.Center
            ) { if (done) Text("✓", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = CP.Bg1) }
            Spacer(Modifier.width(10.dp))
            Text(
                label, fontSize = 14.sp,
                fontWeight = if (i == current) FontWeight.Bold else FontWeight.Normal,
                color = if (done) CP.Text else CP.Muted
            )
        }
        if (i < STEPS.lastIndex) {
            Box(Modifier.padding(start = 10.dp).width(2.dp).height(14.dp).background(if (i < current) CP.Bg1 else CP.GlassBorder))
        }
    }
}
