package com.example.civicplus

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

// Palette: WHITE background, BLACK text, YELLOW accents. (Old names kept so other files compile.)
object CP {
    val Page = Color(0xFFFFFFFF)         // white page
    val Bg1 = Color(0xFF111111)          // black ink (button text, logo pin)
    val Bg2 = Color(0xFF111111)
    val Amber = Color(0xFFFFC800)        // yellow for fills (buttons, chips, bars)
    val AmberText = Color(0xFF7A5C00)    // dark mustard: readable "yellow" text on white
    val Orange = Color(0xFFFFB300)
    val Teal = Color(0xFF111111)
    val Blue = Color(0xFF111111)
    val Violet = Color(0xFFFFC800)
    val Hazard = Color(0xFFFFC800)       // hazard = solid yellow card with black text
    val Text = Color(0xFF111111)         // black
    val Muted = Color(0xFF6B6B6B)        // grey
    val GlassBorder = Color(0xFFE6E6E6)  // light grey border
    val Soft = Color(0xFFF5F5F5)         // light grey fill
}

/** Yellow text is unreadable on white, so use dark mustard for text. */
fun readable(c: Color): Color = if (c == CP.Amber) CP.AmberText else c

@Composable
fun GlassBackground(content: @Composable BoxScope.() -> Unit) {
    Box(Modifier.fillMaxSize().background(CP.Page)) { content() }
}

/** Flat white card with a light border and soft shadow. */
@Composable
fun GlassCard(
    modifier: Modifier = Modifier,
    accent: Color? = null,
    tint: Color = Color.White,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(18.dp)
    val bg = if (tint == Color.White) Color.White else tint.copy(alpha = 0.16f)
    Column(
        modifier
            .fillMaxWidth()
            .shadow(2.dp, shape, clip = false)
            .clip(shape)
            .background(Color.White)
            .background(bg)
            .border(1.dp, accent ?: CP.GlassBorder, shape)
            .padding(16.dp),
        content = content
    )
}

@Composable
fun Pill(text: String, color: Color = CP.Text, selected: Boolean = false, onClick: () -> Unit = {}) {
    val shape = RoundedCornerShape(50)
    val bg = when {
        selected -> CP.Amber
        color == CP.Amber -> CP.Amber.copy(alpha = 0.18f)
        else -> CP.Soft
    }
    Text(
        text,
        Modifier
            .clip(shape)
            .background(bg)
            .border(1.dp, if (selected) CP.Amber else CP.GlassBorder, shape)
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
        color = if (selected) CP.Bg1 else readable(color),
        fontWeight = FontWeight.Medium,
        fontSize = 13.sp
    )
}

@Composable
fun SectionTitle(t: String) {
    Text(t.uppercase(), style = MaterialTheme.typography.labelMedium, color = CP.Muted, letterSpacing = 1.2.sp)
}

@Composable
fun Bar(progress: Float, color: Color) {
    Box(Modifier.fillMaxWidth().height(6.dp).clip(RoundedCornerShape(3.dp)).background(Color(0xFFEDEDED))) {
        Box(Modifier.fillMaxWidth(progress.coerceIn(0f, 1f)).fillMaxHeight().background(color))
    }
}

/** Wraps children onto new lines when they don't fit (replacement for FlowRow). */
@Composable
fun WrapRow(modifier: Modifier = Modifier, spacing: Dp = 8.dp, content: @Composable () -> Unit) {
    Layout(content = content, modifier = modifier) { measurables, constraints ->
        val gap = spacing.roundToPx()
        val maxW = if (constraints.hasBoundedWidth) constraints.maxWidth else Int.MAX_VALUE
        val placeables = measurables.map { it.measure(constraints.copy(minWidth = 0, minHeight = 0)) }
        val positions = ArrayList<IntOffset>(placeables.size)
        var x = 0
        var y = 0
        var rowH = 0
        var widest = 0
        placeables.forEach { p ->
            if (x > 0 && x + p.width > maxW) {
                x = 0
                y += rowH + gap
                rowH = 0
            }
            positions.add(IntOffset(x, y))
            x += p.width + gap
            rowH = maxOf(rowH, p.height)
            widest = maxOf(widest, x - gap)
        }
        val width = if (constraints.hasBoundedWidth) constraints.maxWidth else widest
        val height = if (placeables.isEmpty()) 0 else y + rowH
        layout(width, height) { placeables.forEachIndexed { i, p -> p.place(positions[i]) } }
    }
}

/** CivicPulse logo: yellow tile, black location pin, yellow pulse line. */
@Composable
fun CivicLogo(size: Dp = 40.dp) {
    Canvas(Modifier.size(size)) {
        val s = this.size.minDimension
        drawRoundRect(color = CP.Amber, cornerRadius = CornerRadius(s * 0.28f))
        val cx = s / 2f
        val cy = s * 0.43f
        val r = s * 0.21f
        val pin = Path().apply {
            moveTo(cx, s * 0.84f)
            cubicTo(cx - r * 0.45f, cy + r * 1.35f, cx - r, cy + r * 0.7f, cx - r, cy)
            arcTo(Rect(cx - r, cy - r, cx + r, cy + r), 180f, 180f, false)
            cubicTo(cx + r, cy + r * 0.7f, cx + r * 0.45f, cy + r * 1.35f, cx, s * 0.84f)
            close()
        }
        drawPath(pin, CP.Bg1)
        val pulse = Path().apply {
            moveTo(cx - r * 0.72f, cy)
            lineTo(cx - r * 0.32f, cy)
            lineTo(cx - r * 0.12f, cy - r * 0.48f)
            lineTo(cx + r * 0.14f, cy + r * 0.42f)
            lineTo(cx + r * 0.32f, cy)
            lineTo(cx + r * 0.72f, cy)
        }
        drawPath(pulse, CP.Amber, style = Stroke(width = s * 0.05f, cap = StrokeCap.Round, join = StrokeJoin.Round))
    }
}

@Composable
fun StatusPill(b: Backend) {
    val (color, label) = when (b) {
        Backend.Checking -> CP.Muted to "Checking…"
        Backend.Offline -> Color(0xFFBDBDBD) to "Backend offline"
        is Backend.Online -> if (b.modelReady) CP.Amber to "Model ready" else CP.Bg1 to "Safety only"
    }
    val shape = RoundedCornerShape(50)
    Row(
        Modifier.clip(shape).background(CP.Soft).border(1.dp, CP.GlassBorder, shape).padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(Modifier.size(8.dp).clip(shape).background(color))
        Spacer(Modifier.width(6.dp))
        Text(label, fontSize = 11.sp, color = CP.Text)
    }
}

@Composable
fun AppHeader(b: Backend) {
    Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp), verticalAlignment = Alignment.CenterVertically) {
        CivicLogo(42.dp)
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text("CivicPulse", fontSize = 20.sp, fontWeight = FontWeight.Bold, color = CP.Text)
            Text("Civic complaint intelligence · Bengaluru", fontSize = 11.sp, color = CP.Muted)
        }
        StatusPill(b)
    }
}
