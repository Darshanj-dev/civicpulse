package com.example.civicplus

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.widget.Toast
import androidx.compose.foundation.layout.*
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Stretch goal: reply drafted in the same language mix the citizen used. */
@Composable
fun ReplyCard(title: String, text: String, language: String?) {
    val context = LocalContext.current
    GlassCard {
        SectionTitle(title)
        Spacer(Modifier.height(8.dp))
        Text(text, color = CP.Text, fontSize = 14.sp)
        Spacer(Modifier.height(10.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Pill(
                when (language) { "kn" -> "ಕನ್ನಡ"; "kanglish" -> "Kanglish"; else -> "English" },
                color = CP.Amber
            )
            Spacer(Modifier.width(8.dp))
            Pill("Copy reply") {
                val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("CivicPulse reply", text))
                Toast.makeText(context, "Reply copied", Toast.LENGTH_SHORT).show()
            }
        }
        Spacer(Modifier.height(6.dp))
        Text("Same language mix as the citizen. Draft for an officer to check before sending.", fontSize = 11.sp, color = CP.Muted)
    }
}
