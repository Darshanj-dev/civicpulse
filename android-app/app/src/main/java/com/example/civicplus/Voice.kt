package com.example.civicplus

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.speech.RecognizerIntent
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Voice input: speak in Kannada (kn-IN) or English (en-IN). Uses the phone's speech service. */
@Composable
fun MicRow(onText: (String) -> Unit) {
    val context = LocalContext.current
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
        if (res.resultCode == Activity.RESULT_OK) {
            val said = res.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
            if (said.isNullOrBlank()) Toast.makeText(context, "Didn't catch that. Try again.", Toast.LENGTH_SHORT).show()
            else onText(said)
        }
    }

    fun listen(code: String) {
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, code)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, code)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            putExtra(RecognizerIntent.EXTRA_PROMPT,
                if (code == "kn-IN") "ನಿಮ್ಮ ದೂರು ಹೇಳಿ… (speak in Kannada)" else "Speak your complaint…")
        }
        try {
            launcher.launch(intent)
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(context, "Voice typing isn't available here. Enable the Google app, or use the keyboard mic.", Toast.LENGTH_LONG).show()
        }
    }

    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(
            onClick = { listen("kn-IN") },
            shape = RoundedCornerShape(12.dp),
            colors = ButtonDefaults.buttonColors(containerColor = CP.Bg1, contentColor = Color.White)
        ) { Text("🎤 ಕನ್ನಡ", fontWeight = FontWeight.Bold) }
        OutlinedButton(onClick = { listen("en-IN") }, shape = RoundedCornerShape(12.dp)) {
            Text("🎤 English", color = CP.Bg1, fontWeight = FontWeight.Bold)
        }
    }
    Spacer(Modifier.height(4.dp))
    Text("Speak in Kannada, English or both. Your words are added to the box. Check them before submitting.", fontSize = 11.sp, color = CP.Muted)
}
