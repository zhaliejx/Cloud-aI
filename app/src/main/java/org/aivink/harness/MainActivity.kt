package org.aivink.harness

import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.security.KeyStore
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

private val Bg = Color(0xFF0B0E11)
private val Panel = Color(0xFF151A20)
private val Raised = Color(0xFF202832)
private val Accent = Color(0xFFB9E5FA)
private val Muted = Color(0xFF8996A2)
private val Good = Color(0xFF8DD6B1)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("harness", MODE_PRIVATE)
        val workspace = File(filesDir, "workspace").apply { mkdirs() }
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                background = Bg, surface = Panel, primary = Accent,
                onPrimary = Bg, onBackground = Color(0xFFF3F6F8), onSurface = Color(0xFFF3F6F8)
            )) {
                HarnessApp(
                    workspace,
                    prefs.getString("base", "https://api.openai.com/v1") ?: "",
                    prefs.getString("model", "") ?: "",
                    SecretBox.decrypt(prefs.getString("key", "") ?: ""),
                    { base, model, key -> prefs.edit().putString("base", base).putString("model", model).putString("key", SecretBox.encrypt(key)).apply() },
                    { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) }
                )
            }
        }
    }
}

private enum class Page(val title: String) { CHAT("Chat"), TERMINAL("Terminal"), FILES("Files"), DEVICE("Device"), SETTINGS("Settings") }

@Composable
private fun HarnessApp(
    workspace: File, initialBase: String, initialModel: String, initialKey: String,
    saveProvider: (String, String, String) -> Unit, onAccessibility: () -> Unit
) {
    var page by rememberSaveable { mutableStateOf(Page.CHAT) }
    var base by rememberSaveable { mutableStateOf(initialBase) }
    var model by rememberSaveable { mutableStateOf(initialModel) }
    var apiKey by rememberSaveable { mutableStateOf(initialKey) }
    var command by rememberSaveable { mutableStateOf("") }
    var terminalOutput by rememberSaveable { mutableStateOf("Workspace: " + workspace.absolutePath + "\nCommands execute as this app's Android UID.") }
    var prompt by rememberSaveable { mutableStateOf("") }
    var answer by rememberSaveable { mutableStateOf("Configure a provider in Settings, then send a message.") }
    var fileName by rememberSaveable { mutableStateOf("notes.txt") }
    var fileText by rememberSaveable { mutableStateOf("") }
    var refreshFiles by remember { mutableIntStateOf(0) }
    var busy by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    Surface(Modifier.fillMaxSize(), color = Bg) {
        Column(Modifier.fillMaxSize().padding(horizontal = 18.dp, vertical = 14.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Box(Modifier.size(34.dp).background(Raised, RoundedCornerShape(10.dp)), contentAlignment = Alignment.Center) {
                    Text("A", color = Accent, fontWeight = FontWeight.Bold, fontSize = 19.sp)
                }
                Column(Modifier.weight(1f)) {
                    Text("AIVINK HARNESS", fontWeight = FontWeight.Bold, letterSpacing = 1.5.sp, fontSize = 14.sp)
                    Text("Local workspace · configurable provider", color = Muted, fontSize = 11.sp)
                }
                Box(Modifier.background(Color(0xFF183126), RoundedCornerShape(20.dp)).padding(horizontal = 9.dp, vertical = 5.dp)) {
                    Text("ON-DEVICE", color = Good, fontSize = 9.sp, fontWeight = FontWeight.Bold)
                }
            }
            Spacer(Modifier.height(16.dp))
            Row(Modifier.fillMaxWidth().background(Panel, RoundedCornerShape(14.dp)).padding(4.dp), horizontalArrangement = Arrangement.spacedBy(2.dp)) {
                Page.entries.forEach { item ->
                    TextButton(
                        onClick = { page = item }, modifier = Modifier.weight(1f),
                        contentPadding = PaddingValues(vertical = 8.dp, horizontal = 1.dp),
                        colors = ButtonDefaults.textButtonColors(contentColor = if (page == item) Accent else Muted)
                    ) { Text(item.title, fontSize = 10.sp, fontWeight = if (page == item) FontWeight.Bold else FontWeight.Normal) }
                }
            }
            Spacer(Modifier.height(14.dp))
            when (page) {
                Page.CHAT -> {
                    Text("Assistant", fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                    Text("Requests go directly from this device to your selected provider.", color = Muted, fontSize = 12.sp)
                    Spacer(Modifier.height(12.dp))
                    Card(Modifier.weight(1f).fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                        LazyColumn(Modifier.fillMaxSize().padding(15.dp)) { item { Text(answer, fontSize = 14.sp, lineHeight = 21.sp) } }
                    }
                    Spacer(Modifier.height(10.dp))
                    OutlinedTextField(prompt, { prompt = it }, Modifier.fillMaxWidth(), placeholder = { Text("Ask your assistant…") }, shape = RoundedCornerShape(14.dp))
                    Spacer(Modifier.height(8.dp))
                    Button(
                        onClick = {
                            val question = prompt.trim()
                            if (question.isNotEmpty()) {
                                busy = true
                                answer = "Sending request…"
                                scope.launch {
                                    answer = withContext(Dispatchers.IO) { ProviderClient.complete(base, model, apiKey, question) }
                                    busy = false
                                }
                            }
                        },
                        enabled = !busy && prompt.isNotBlank() && model.isNotBlank() && apiKey.isNotBlank(),
                        modifier = Modifier.fillMaxWidth().height(48.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Bg)
                    ) { Text(if (busy) "Working…" else "Send", fontWeight = FontWeight.SemiBold) }
                }
                Page.TERMINAL -> {
                    Text("Local terminal", fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                    Text("Runs inside the app's Android sandbox, not on a remote server.", color = Muted, fontSize = 12.sp)
                    Spacer(Modifier.height(12.dp))
                    Card(Modifier.weight(1f).fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Color(0xFF070A0D)), shape = RoundedCornerShape(14.dp)) {
                        LazyColumn(Modifier.fillMaxSize().padding(12.dp)) { item { Text(terminalOutput, color = Color(0xFFD4E0E8), fontSize = 12.sp, lineHeight = 18.sp) } }
                    }
                    Spacer(Modifier.height(10.dp))
                    OutlinedTextField(command, { command = it }, Modifier.fillMaxWidth(), placeholder = { Text("Enter a shell command") }, shape = RoundedCornerShape(12.dp))
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = {
                        val input = command.trim()
                        if (input.isNotEmpty()) {
                            busy = true
                            scope.launch {
                                val output = withContext(Dispatchers.IO) { LocalShell.run(workspace, input) }
                                terminalOutput += "\n\n$ $input\n$output"
                                command = ""
                                busy = false
                            }
                        }
                    }, enabled = !busy && command.isNotBlank(), modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Bg)) {
                        Text(if (busy) "Running…" else "Run locally")
                    }
                }
                Page.FILES -> {
                    Text("Workspace files", fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                    Text(workspace.absolutePath, color = Muted, fontSize = 11.sp)
                    Spacer(Modifier.height(10.dp))
                    OutlinedTextField(fileName, { fileName = it }, Modifier.fillMaxWidth(), label = { Text("File name") }, singleLine = true)
                    OutlinedTextField(fileText, { fileText = it }, Modifier.fillMaxWidth().weight(1f), label = { Text("File contents") })
                    Button(onClick = {
                        val safeName = fileName.substringAfterLast('/').substringAfterLast('\\').trim()
                        if (safeName.isNotBlank() && safeName != "." && safeName != "..") {
                            File(workspace, safeName).writeText(fileText)
                            refreshFiles++
                        }
                    }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Bg)) { Text("Save file") }
                    Spacer(Modifier.height(10.dp))
                    key(refreshFiles) {
                        LazyColumn(Modifier.weight(0.7f).fillMaxWidth().background(Panel, RoundedCornerShape(12.dp)).padding(10.dp)) {
                            items(workspace.listFiles()?.sortedBy { it.name }?.toList().orEmpty()) { file ->
                                Row(Modifier.fillMaxWidth().padding(vertical = 5.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text(file.name, Modifier.weight(1f), fontSize = 13.sp)
                                    Text(if (file.isDirectory) "DIR" else "${file.length()} B", color = Muted, fontSize = 10.sp)
                                    TextButton(onClick = { if (file.isFile) { fileName = file.name; fileText = file.readText().take(100_000) } }) { Text("Open", fontSize = 11.sp) }
                                }
                            }
                        }
                    }
                }
                Page.DEVICE -> {
                    Text("Device interaction", fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                    Text("Skydive-style controls through Android Accessibility. Enable the service explicitly in system settings.", color = Muted, fontSize = 12.sp, lineHeight = 18.sp)
                    Spacer(Modifier.height(14.dp))
                    Button(onClick = onAccessibility, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Bg)) { Text("Open Accessibility settings") }
                    Spacer(Modifier.height(12.dp))
                    Text("Quick actions", color = Muted, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf("Back", "Home", "Recents").forEach { action ->
                            OutlinedButton(onClick = { HarnessAccessibilityService.active?.navigate(action.lowercase()) }, modifier = Modifier.weight(1f)) { Text(action, fontSize = 11.sp) }
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    var deviceText by rememberSaveable { mutableStateOf("") }
                    OutlinedTextField(deviceText, { deviceText = it }, Modifier.fillMaxWidth(), placeholder = { Text("Text to enter into focused field") })
                    Button(onClick = { HarnessAccessibilityService.active?.typeText(deviceText) }, modifier = Modifier.fillMaxWidth()) { Text("Type into focused field") }
                    Spacer(Modifier.height(12.dp))
                    Text("Screen capture and live frame streaming are not implemented yet. Android requires a user-approved MediaProjection session before screen frames can be shared.", color = Muted, fontSize = 12.sp, lineHeight = 18.sp)
                }
                Page.SETTINGS -> {
                    Text("Provider settings", fontSize = 24.sp, fontWeight = FontWeight.SemiBold)
                    Text("OpenAI-compatible Chat Completions endpoints.", color = Muted, fontSize = 12.sp)
                    Spacer(Modifier.height(12.dp))
                    OutlinedTextField(base, { base = it }, Modifier.fillMaxWidth(), label = { Text("Base URL") }, placeholder = { Text("https://api.openai.com/v1") }, singleLine = true, keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri))
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(model, { model = it }, Modifier.fillMaxWidth(), label = { Text("Model ID") }, singleLine = true)
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(apiKey, { apiKey = it }, Modifier.fillMaxWidth(), label = { Text("API key") }, visualTransformation = PasswordVisualTransformation(), singleLine = true)
                    Spacer(Modifier.height(12.dp))
                    Button(onClick = { saveProvider(base.trim().trimEnd('/'), model.trim(), apiKey) }, modifier = Modifier.fillMaxWidth(), colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = Bg)) { Text("Save provider") }
                    Spacer(Modifier.height(18.dp))
                    Text("Runtime status", fontWeight = FontWeight.SemiBold)
                    Text("This build includes the app-scoped Android shell and workspace. A PRoot/Linux distribution and Node.js runtime are not installed yet; they must be added as a separately verified runtime package.", color = Muted, fontSize = 12.sp, lineHeight = 18.sp)
                    Spacer(Modifier.height(10.dp))
                    Text("API keys are encrypted with an Android Keystore AES-GCM key before local storage.", color = Muted, fontSize = 12.sp, lineHeight = 18.sp)
                }
            }
        }
    }
}

private object LocalShell {
    fun run(workspace: File, command: String): String = try {
        val process = ProcessBuilder("/system/bin/sh", "-c", command).directory(workspace).redirectErrorStream(true).start()
        val output = process.inputStream.bufferedReader().use { it.readText().take(60_000) }
        val code = process.waitFor()
        (output.ifBlank { "(no output)" } + "\n[exit $code]").take(65_000)
    } catch (e: Exception) { "Execution failed: ${e.message}" }
}

private object ProviderClient {
    fun complete(base: String, model: String, key: String, prompt: String): String {
        if (!base.startsWith("https://", true)) return "Provider URL must use HTTPS."
        return try {
            val body = JSONObject().put("model", model).put("messages", JSONArray().put(JSONObject().put("role", "user").put("content", prompt))).put("stream", false)
            val connection = (URL(base.trimEnd('/') + "/chat/completions").openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"; connectTimeout = 20_000; readTimeout = 120_000; doOutput = true
                setRequestProperty("Authorization", "Bearer $key")
                setRequestProperty("Content-Type", "application/json")
            }
            try {
                connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                val code = connection.responseCode
                val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                val response = stream?.bufferedReader()?.use { it.readText().take(100_000) }.orEmpty()
                if (code !in 200..299) "Provider HTTP $code:\n$response"
                else JSONObject(response).optJSONArray("choices")?.optJSONObject(0)?.optJSONObject("message")?.optString("content") ?: "Provider returned no message."
            } finally { connection.disconnect() }
        } catch (e: Exception) { "Request failed: ${e.message}" }
    }
}

private object SecretBox {
    private const val ALIAS = "aivink-harness-provider-key"
    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true).build())
        return generator.generateKey()
    }
    fun encrypt(value: String): String {
        if (value.isEmpty()) return ""
        val cipher = Cipher.getInstance("AES/GCM/NoPadding"); cipher.init(Cipher.ENCRYPT_MODE, key())
        return Base64.getEncoder().encodeToString(cipher.iv + cipher.doFinal(value.toByteArray(Charsets.UTF_8)))
    }
    fun decrypt(value: String): String = try {
        if (value.isEmpty()) return ""
        val raw = Base64.getDecoder().decode(value)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, raw.copyOfRange(0, 12)))
        String(cipher.doFinal(raw.copyOfRange(12, raw.size)), Charsets.UTF_8)
    } catch (_: Exception) { "" }
}
