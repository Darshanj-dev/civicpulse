package com.example.civicplus

import android.content.Context
import android.content.Intent
import android.graphics.Paint
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private const val MIN_LAT = 12.82
private const val MAX_LAT = 13.10
private const val MIN_LON = 77.45
private const val MAX_LON = 77.80

data class Pin(val name: String, val lat: Double, val lon: Double, val count: Int, val hazard: Boolean)

private fun project(lat: Double, lon: Double, w: Float, h: Float) = Offset(
    ((lon - MIN_LON) / (MAX_LON - MIN_LON)).toFloat() * w,
    (1f - ((lat - MIN_LAT) / (MAX_LAT - MIN_LAT)).toFloat()) * h
)

fun openInMaps(c: Context, lat: Double, lon: Double, label: String) {
    val geo = Uri.parse("geo:$lat,$lon?q=$lat,$lon(${Uri.encode(label)})")
    try {
        c.startActivity(Intent(Intent.ACTION_VIEW, geo))
    } catch (e: Exception) {
        try {
            c.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://www.google.com/maps/search/?api=1&query=$lat,$lon")))
        } catch (e2: Exception) {
            Toast.makeText(c, "No maps app found", Toast.LENGTH_SHORT).show()
        }
    }
}

@Composable
fun CityMap(pins: List<Pin>, selected: String?, height: Dp, onTap: (String) -> Unit = {}) {
    Canvas(
        Modifier.fillMaxWidth().height(height).clip(RoundedCornerShape(12.dp)).background(CP.Soft)
            .pointerInput(pins) {
                detectTapGestures { pos ->
                    val w = size.width.toFloat()
                    val h = size.height.toFloat()
                    val hit = pins.minByOrNull { (project(it.lat, it.lon, w, h) - pos).getDistance() }
                    if (hit != null && (project(hit.lat, hit.lon, w, h) - pos).getDistance() < 90f) onTap(hit.name)
                }
            }
    ) {
        for (i in 1..3) {
            drawLine(Color(0xFFE0E0E0), Offset(size.width * i / 4f, 0f), Offset(size.width * i / 4f, size.height))
            drawLine(Color(0xFFE0E0E0), Offset(0f, size.height * i / 4f), Offset(size.width, size.height * i / 4f))
        }
        val paint = Paint().apply { textSize = 30f; color = 0xFF111111.toInt(); isAntiAlias = true; isFakeBoldText = true }
        pins.forEach { p ->
            val o = project(p.lat, p.lon, size.width, size.height)
            val r = (12f + 6f * p.count).coerceAtMost(48f)
            val sel = p.name == selected
            drawCircle(CP.Amber.copy(alpha = if (sel) 0.65f else 0.3f), radius = r * 1.6f, center = o)
            drawCircle(if (p.hazard) CP.Bg1 else CP.Amber, radius = r * 0.6f, center = o)
            if (sel) drawCircle(CP.Bg1, radius = r * 1.6f, center = o, style = Stroke(width = 4f))
            val right = o.x < size.width * 0.65f
            paint.textAlign = if (right) Paint.Align.LEFT else Paint.Align.RIGHT
            drawContext.canvas.nativeCanvas.drawText(p.name, if (right) o.x + r else o.x - r, o.y - r * 0.7f, paint)
        }
    }
}

@Composable
fun MapScreen(vm: DashboardViewModel) {
    val context = LocalContext.current
    LaunchedEffect(Unit) { vm.refresh() }
    var filter by remember { mutableStateOf("All") }
    var selected by remember { mutableStateOf<String?>(null) }
    val shown = vm.complaints.filter {
        when (filter) {
            "Hazards" -> it.hazard == 1 && it.status != "resolved"
            "Open" -> it.status != "resolved"
            else -> true
        }
    }
    val located = shown.filter { it.lat != null && it.lon != null }
    val unknown = shown.filter { it.lat == null || it.lon == null }
    val groups = located.groupBy { it.location ?: "?" }
    val pins = groups.map { (n, g) ->
        Pin(n, g.first().lat!!, g.first().lon!!, g.size, g.any { it.hazard == 1 && it.status != "resolved" })
    }
    ScreenColumn {
        RefreshRow("Incident map", "${located.size} on the map · ${unknown.size} need a location", vm)
        StatusLine(vm)
        WrapRow(spacing = 8.dp) {
            listOf("All", "Open", "Hazards").forEach { f -> Pill(f, selected = filter == f) { filter = f; selected = null } }
        }
        GlassCard {
            SectionTitle("Tap a pin · Bengaluru")
            Spacer(Modifier.height(8.dp))
            CityMap(pins, selected, 320.dp) { selected = if (selected == it) null else it }
            Spacer(Modifier.height(6.dp))
            Text("Black dot = active hazard. Bigger circle = more reports. Pins are approximate landmark centres.",
                fontSize = 12.sp, color = CP.Muted)
        }
        if (groups.isEmpty()) GlassCard { Text("No located reports for this filter.", color = CP.Muted) }
        groups.entries.sortedByDescending { it.value.size }.forEach { (name, g) ->
            val open = selected == name
            GlassCard(accent = if (open) CP.Amber else null) {
                Row(Modifier.fillMaxWidth().clickable { selected = if (open) null else name }, verticalAlignment = Alignment.CenterVertically) {
                    Text("📍 $name", fontWeight = FontWeight.Bold, color = CP.Text, modifier = Modifier.weight(1f))
                    if (g.any { it.hazard == 1 && it.status != "resolved" }) {
                        Pill("⚠ hazard", color = CP.Amber)
                        Spacer(Modifier.width(6.dp))
                    }
                    Pill("${g.size} report(s)", selected = open)
                }
                if (open) {
                    Spacer(Modifier.height(8.dp))
                    Pill("Open in Google Maps") { openInMaps(context, g.first().lat!!, g.first().lon!!, name) }
                    Spacer(Modifier.height(6.dp))
                    g.forEach { c ->
                        Column(Modifier.fillMaxWidth().clickable { c.id?.let { Nav.openTrack(it) } }.padding(vertical = 6.dp)) {
                            Text("${c.id} · ${c.department ?: "?"} · ${(c.status ?: "new").replace('_', ' ')}",
                                fontWeight = FontWeight.SemiBold, fontSize = 13.sp, color = CP.Text)
                            Text(c.redacted_text ?: "", fontSize = 12.sp, color = CP.Muted, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            Text("Tap to track →", fontSize = 11.sp, color = CP.AmberText)
                        }
                    }
                }
            }
        }
        GlassCard {
            SectionTitle("Needs a location (${unknown.size})")
            Spacer(Modifier.height(8.dp))
            if (unknown.isEmpty()) Text("Empty", color = CP.Muted)
            unknown.forEach { c ->
                Text("${c.id}: ${c.redacted_text}", fontSize = 13.sp, color = CP.Text, maxLines = 2, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.fillMaxWidth().clickable { c.id?.let { Nav.openTrack(it) } }.padding(vertical = 4.dp))
            }
            Text("Never guessed onto the map. An officer must confirm the place.", fontSize = 12.sp, color = CP.Muted)
        }
        Spacer(Modifier.height(24.dp))
    }
}

@Composable
fun TrackLocationCard(c: ComplaintRow) {
    val context = LocalContext.current
    GlassCard {
        SectionTitle("Location · ಸ್ಥಳ")
        Spacer(Modifier.height(8.dp))
        val lat = c.lat
        val lon = c.lon
        if (lat != null && lon != null) {
            val name = c.location ?: "Reported place"
            CityMap(listOf(Pin(name, lat, lon, 1, c.hazard == 1 && c.status != "resolved")), name, 180.dp)
            Spacer(Modifier.height(6.dp))
            Text("📍 $name · approximate landmark centre, not the exact spot", fontSize = 12.sp, color = CP.Muted)
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(
                    onClick = { openInMaps(context, lat, lon, name) },
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = CP.Amber, contentColor = CP.Bg1)
                ) { Text("Open in Google Maps", fontWeight = FontWeight.Bold) }
                Pill("City map") { Nav.tab = 4 }
            }
        } else {
            Text("Location not confirmed yet. An officer will confirm the place before it goes on the map.", color = CP.Text, fontSize = 14.sp)
        }
    }
}
