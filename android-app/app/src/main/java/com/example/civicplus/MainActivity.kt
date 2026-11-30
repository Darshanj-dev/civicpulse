package com.example.civicplus

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.LocalContentColor
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.viewmodel.compose.viewModel
import com.example.civicplus.ui.theme.CivicPlusTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        ApiClient.init(applicationContext)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.light(android.graphics.Color.TRANSPARENT, android.graphics.Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.light(android.graphics.Color.TRANSPARENT, android.graphics.Color.TRANSPARENT)
        )
        setContent {
            CivicPlusTheme(darkTheme = false, dynamicColor = false) { CivicApp() }
        }
    }
}

val screens = listOf("Command", "Intake", "Track", "Triage", "Map", "Incident", "NLP Lab", "Settings")

@Composable
fun CivicApp() {
    val vm: IntakeViewModel = viewModel()
    val dvm: DashboardViewModel = viewModel()
    var selected by remember { mutableIntStateOf(1) }
    CompositionLocalProvider(LocalContentColor provides CP.Text) {
        GlassBackground {
            Column(Modifier.fillMaxSize().systemBarsPadding().imePadding()) {
                AppHeader(vm.backend)
                Row(
                    Modifier.horizontalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 4.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    screens.forEachIndexed { i, name -> Pill(name, selected = selected == i) { selected = i } }
                }
                Spacer(Modifier.height(8.dp))
                when (selected) {
                    0 -> CommandScreen(dvm)
                    1 -> IntakeScreen(vm)
                    2 -> TrackScreen()
                    3 -> TriageScreen(dvm)
                    4 -> MapScreen(dvm)
                    5 -> IncidentScreen(dvm)
                    6 -> NlpLabFull(dvm)
                    else -> SettingsScreen()
                }
            }
        }
    }
}
