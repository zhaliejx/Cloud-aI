package org.aivink.cloudphone

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private val Ink = Color(0xFF0B1015)
private val Panel = Color(0xFF141D25)
private val PanelRaised = Color(0xFF1A2731)
private val Ice = Color(0xFFB8E7FF)
private val Muted = Color(0xFF8B9AA6)
private val Good = Color(0xFF83D6AE)
private val Warning = Color(0xFFFFC878)
private val Bad = Color(0xFFFF8E8E)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val preferences = getSharedPreferences("cloudphone", MODE_PRIVATE)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                background = Ink,
                surface = Panel,
                primary = Ice,
                onPrimary = Ink,
                onBackground = Color(0xFFF1F6F9),
                onSurface = Color(0xFFF1F6F9)
            )) {
                CloudPhoneScreen(
                    initialEndpoint = preferences.getString("endpoint", "") ?: "",
                    onSaveEndpoint = { endpoint ->
                        preferences.edit().putString("endpoint", endpoint).apply()
                    }
                )
            }
        }
    }
}

@Composable
private fun CloudPhoneScreen(
    initialEndpoint: String,
    onSaveEndpoint: (String) -> Unit
) {
    var endpoint by rememberSaveable { mutableStateOf(initialEndpoint) }
    var status by rememberSaveable { mutableStateOf("Not connected") }
    var detail by rememberSaveable {
        mutableStateOf("Add your CloudPhone server endpoint to check its availability.")
    }
    var checking by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    Surface(modifier = Modifier.fillMaxSize(), color = Ink) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 22.dp, vertical = 28.dp),
            verticalArrangement = Arrangement.spacedBy(20.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Box(
                    modifier = Modifier
                        .size(42.dp)
                        .background(PanelRaised, RoundedCornerShape(13.dp)),
                    contentAlignment = Alignment.Center
                ) {
                    Text("C", color = Ice, fontSize = 23.sp, fontWeight = FontWeight.Bold)
                }
                Column {
                    Text("CLOUDPHONE", color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.sp)
                    Text("Your Android. In the cloud.", color = Muted, fontSize = 12.sp)
                }
            }

            Spacer(Modifier.height(8.dp))

            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Your cloud device", color = Color.White, fontSize = 29.sp, fontWeight = FontWeight.SemiBold)
                Text(
                    "Connect to your private Android environment hosted on your server.",
                    color = Muted,
                    fontSize = 14.sp,
                    lineHeight = 21.sp
                )
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = Panel)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("SERVER", color = Muted, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp)
                        Spacer(Modifier.weight(1f))
                        StatusPill(status = status)
                    }

                    OutlinedTextField(
                        value = endpoint,
                        onValueChange = { endpoint = it },
                        modifier = Modifier.fillMaxWidth(),
                        label = { Text("Server URL") },
                        placeholder = { Text("https://cloudphone.example.com") },
                        singleLine = true,
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
                        shape = RoundedCornerShape(13.dp),
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = Ice,
                            unfocusedBorderColor = Color(0xFF34434E),
                            focusedLabelColor = Ice,
                            unfocusedLabelColor = Muted,
                            cursorColor = Ice
                        )
                    )

                    Button(
                        onClick = {
                            val normalized = endpoint.trim().trimEnd('/')
                            onSaveEndpoint(normalized)
                            checking = true
                            status = "Checking"
                            detail = "Checking the server health endpoint…"
                            scope.launch {
                                val result = withContext(Dispatchers.IO) { checkHealth(normalized) }
                                status = result.first
                                detail = result.second
                                checking = false
                            }
                        },
                        enabled = !checking && endpoint.isNotBlank(),
                        modifier = Modifier.fillMaxWidth().height(50.dp),
                        shape = RoundedCornerShape(13.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Ice,
                            contentColor = Ink,
                            disabledContainerColor = Color(0xFF34434E),
                            disabledContentColor = Muted
                        )
                    ) {
                        if (checking) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(18.dp),
                                color = Ink,
                                strokeWidth = 2.dp
                            )
                        } else {
                            Text("Check server", fontWeight = FontWeight.SemiBold)
                        }
                    }

                    Text(detail, color = Muted, fontSize = 12.sp, lineHeight = 18.sp)
                }
            }

            Card(
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(22.dp),
                colors = CardDefaults.cardColors(containerColor = Panel)
            ) {
                Column(
                    modifier = Modifier.padding(18.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("DEVICE SESSION", color = Muted, fontSize = 11.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp)
                    Text("Not started", color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                    Text(
                        "Interactive screen streaming and touch control will appear here when the CloudPhone session service is connected.",
                        color = Muted,
                        fontSize = 13.sp,
                        lineHeight = 19.sp
                    )
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .background(PanelRaised, RoundedCornerShape(12.dp))
                            .padding(12.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Box(Modifier.size(7.dp).background(Warning, CircleShape))
                        Spacer(Modifier.size(9.dp))
                        Text("Session transport not configured", color = Warning, fontSize = 12.sp)
                    }
                }
            }

            Spacer(Modifier.weight(1f))
            Text(
                "CLOUDPHONE  •  PRIVATE BY DESIGN",
                modifier = Modifier.fillMaxWidth(),
                color = Color(0xFF61717D),
                fontSize = 10.sp,
                letterSpacing = 1.2.sp
            )
        }
    }
}

@Composable
private fun StatusPill(status: String) {
    val color = when (status) {
        "Online" -> Good
        "Checking" -> Ice
        "Error" -> Bad
        else -> Muted
    }
    Row(
        modifier = Modifier
            .background(color.copy(alpha = 0.12f), RoundedCornerShape(30.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp)
    ) {
        Box(Modifier.size(6.dp).background(color, CircleShape))
        Text(status, color = color, fontSize = 11.sp, fontWeight = FontWeight.Medium)
    }
}

private fun checkHealth(endpoint: String): Pair<String, String> {
    if (!endpoint.startsWith("https://", ignoreCase = true)) {
        return "Error" to "Use an HTTPS URL. Plain HTTP is disabled for security."
    }
    return try {
        val connection = (URL("$endpoint/health").openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 8_000
            readTimeout = 8_000
            instanceFollowRedirects = false
        }
        try {
            val code = connection.responseCode
            val body = (if (code in 200..299) connection.inputStream else connection.errorStream)
                ?.bufferedReader()
                ?.use { it.readText().take(2_048) }
                .orEmpty()
            if (code !in 200..299) {
                "Error" to "Server returned HTTP $code from /health."
            } else {
                val service = runCatching { JSONObject(body).optString("service", "CloudPhone server") }
                    .getOrDefault("CloudPhone server")
                "Online" to "$service responded successfully. This confirms server reachability only; it does not start an Android session."
            }
        } finally {
            connection.disconnect()
        }
    } catch (error: Exception) {
        "Error" to (error.message ?: "Unable to reach the server. Check the URL and tunnel status.")
    }
}
