package com.example.civicplus

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import retrofit2.HttpException

// ---------------------------------------------------------------- Settings (server address)
@Composable
fun SettingsScreen() {
    var url by remember { mutableStateOf(ApiClient.baseUrl) }
    var msg by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()

    ScreenColumn {
        Text("Settings", fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = CP.Text)
        GlassCard {
            SectionTitle("Backend server address")
            Spacer(Modifier.height(6.dp))
            Text("Emulator: http://10.0.2.2:8000", fontSize = 12.sp, color = CP.Muted)
            Text("Real phone: http://<laptop Wi-Fi IP>:8000, phone and laptop on the same Wi-Fi", fontSize = 12.sp, color = CP.Muted)
            Spacer(Modifier.height(10.dp))
            OutlinedTextField(
                value = url,
                onValueChange = { url = it },
                label = { Text("Server URL") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth()
            )
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.CenterVertically) {
                Button(
                    onClick = {
                        if (ApiClient.setBaseUrl(url)) {
                            url = ApiClient.baseUrl
                            msg = "Saved. Testing connection…"
                            scope.launch {
                                msg = try {
                                    val h = ApiClient.api.health()
                                    "Connected ✓ · model: ${h.model ?: "not trained yet"}"
                                } catch (e: CancellationException) {
                                    throw e
                                } catch (e: Exception) {
                                    "Saved, but can't reach ${ApiClient.baseUrl}. Is the server running with --host 0.0.0.0 on the same Wi-Fi?"
                                }
                            }
                        } else {
                            msg = "That doesn't look like a valid address"
                        }
                    },
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = CP.Amber, contentColor = CP.Bg1)
                ) { Text("Save & test", fontWeight = FontWeight.Bold) }
                Spacer(Modifier.width(10.dp))
                Pill("Emulator default") { url = ApiClient.DEFAULT_URL }
            }
            msg?.let {
                Spacer(Modifier.height(8.dp))
                Text(it, fontSize = 13.sp, color = CP.Text)
            }
        }
        GlassCard {
            SectionTitle("About")
            Spacer(Modifier.height(6.dp))
            Text("CivicPulse prototype · Kannada–English civic complaint triage for Bengaluru.", color = CP.Text)
            Text("Decision support only. It does not submit real government tickets or dispatch emergency services. In an emergency call 112.", fontSize = 12.sp, color = CP.Muted)
        }
        Spacer(Modifier.height(24.dp))
    }
}
