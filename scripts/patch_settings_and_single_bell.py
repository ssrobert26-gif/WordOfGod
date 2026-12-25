from pathlib import Path
import array
import wave

ROOT = Path("WordOfGod")

settings = r'''package com.ssr.wordofgod

import android.Manifest
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat

@Composable
fun SettingsScreen() {
    val ctx = LocalContext.current
    val p = remember { Prefs(ctx) }
    var language by remember { mutableStateOf(p.language) }
    var gender by remember { mutableStateOf(p.voiceGender) }
    var sequential by remember { mutableStateOf(p.sequential) }
    var repeat by remember { mutableStateOf(p.repeatVerse) }
    var announceTime by remember { mutableStateOf(p.announceTime) }
    var timeLanguage by remember { mutableStateOf(p.timeLanguage) }
    var snooze by remember { mutableIntStateOf(p.snoozeMin) }
    var musicVol by remember { mutableFloatStateOf(p.musicVolume.toFloat()) }
    var intro by remember { mutableFloatStateOf(p.introSec.toFloat()) }
    var outro by remember { mutableFloatStateOf(p.outroSec.toFloat()) }
    var musicOn by remember { mutableStateOf(p.musicUri.isNotEmpty()) }

    val pickMusic = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching { ctx.contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            p.musicUri = uri.toString()
            musicOn = true
        }
    }
    val notifPerm = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}

    @Composable fun Section(title: String) {
        Spacer(Modifier.height(12.dp))
        Text(title, color = Gold, fontSize = 18.sp)
    }
    @Composable fun ChoiceRow(content: @Composable RowScope.() -> Unit) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically, content = content)
    }
    @Composable fun ToggleRow(title: String, checked: Boolean, onChecked: (Boolean) -> Unit) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Text(title, color = Color.White, modifier = Modifier.weight(1f))
            Switch(checked, onChecked)
        }
    }

    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 18.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp)
    ) {
        Text("Settings", color = Gold, fontSize = 27.sp)

        Section("Verse language")
        ChoiceRow {
            FilterChip(language == "en", { language = "en"; p.language = "en" }, { Text("English") })
            FilterChip(language == "ta", { language = "ta"; p.language = "ta" }, { Text("தமிழ் – BSI") })
        }
        if (language == "ta") {
            Text("தமிழ் வசனங்கள்: ${VerseRepo.loadExact(ctx, "ta").size}", color = Color(0xFFCCD3E0), fontSize = 13.sp)
        }

        Section("Time announcement")
        ToggleRow("Announce the time", announceTime) { announceTime = it; p.announceTime = it }
        ChoiceRow {
            FilterChip(timeLanguage == "ta", { timeLanguage = "ta"; p.timeLanguage = "ta" }, { Text("தமிழ்") })
            FilterChip(timeLanguage == "en", { timeLanguage = "en"; p.timeLanguage = "en" }, { Text("English") })
        }

        Section("Voice")
        ChoiceRow {
            FilterChip(gender == "female", { gender = "female"; p.voiceGender = "female" }, { Text("Female") })
            FilterChip(gender == "male", { gender = "male"; p.voiceGender = "male" }, { Text("Male") })
        }

        Section("Verse playback")
        ChoiceRow {
            FilterChip(!sequential, { sequential = false; p.sequential = false }, { Text("Random") })
            FilterChip(sequential, { sequential = true; p.sequential = true }, { Text("In order") })
        }
        ToggleRow("Repeat each verse", repeat) { repeat = it; p.repeatVerse = it }

        Section("Snooze")
        ChoiceRow {
            listOf(5, 10, 15).forEach { m ->
                FilterChip(snooze == m, { snooze = m; p.snoozeMin = m }, { Text("$m min") })
            }
        }

        Section("Sound")
        Text(if (musicOn) "Custom audio selected" else "Default single church bell", color = Color.White, fontSize = 14.sp)
        ChoiceRow {
            Button(onClick = { pickMusic.launch(arrayOf("audio/*")) }) { Text("Choose audio") }
            if (musicOn) OutlinedButton(onClick = { p.musicUri = ""; musicOn = false }) { Text("Use bell", color = Gold) }
        }
        Text("Volume ${musicVol.toInt()}%", color = Color.White, fontSize = 13.sp)
        Slider(musicVol, { musicVol = it; p.musicVolume = it.toInt() }, valueRange = 0f..100f)
        Text("Before verse: ${intro.toInt()} sec", color = Color.White, fontSize = 13.sp)
        Slider(intro, { intro = it; p.introSec = it.toInt() }, valueRange = 0f..30f)
        Text("After verse: ${outro.toInt()} sec", color = Color.White, fontSize = 13.sp)
        Slider(outro, { outro = it; p.outroSec = it.toInt() }, valueRange = 0f..30f)
        Button(onClick = {
            ContextCompat.startForegroundService(ctx, Intent(ctx, AlarmService::class.java).putExtra("id", -1))
        }, modifier = Modifier.fillMaxWidth()) { Text("Preview sound and verse") }

        Section("Alarm permissions")
        if (Build.VERSION.SDK_INT >= 33) {
            OutlinedButton(onClick = { notifPerm.launch(Manifest.permission.POST_NOTIFICATIONS) }, modifier = Modifier.fillMaxWidth()) {
                Text("Allow notifications", color = Gold)
            }
        }
        OutlinedButton(onClick = {
            ctx.startActivity(Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:${ctx.packageName}")))
        }, modifier = Modifier.fillMaxWidth()) { Text("Battery settings", color = Gold) }
        if (Build.VERSION.SDK_INT >= 34) {
            OutlinedButton(onClick = {
                ctx.startActivity(Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, Uri.parse("package:${ctx.packageName}")))
            }, modifier = Modifier.fillMaxWidth()) { Text("Full-screen alarm permission", color = Gold) }
        }

        Section("Contact")
        Text("SSR Digital Solutions", color = Color.White)
        Text(
            "ssrdigitalsolutions2026@gmail.com", color = Gold, fontSize = 15.sp,
            modifier = Modifier.clickable {
                val mail = Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:ssrdigitalsolutions2026@gmail.com"))
                runCatching { ctx.startActivity(mail) }
            }
        )
        Spacer(Modifier.height(24.dp))
    }
}
'''

settings_path = ROOT / "app/src/main/java/com/ssr/wordofgod/SettingsScreen.kt"
settings_path.write_text(settings, encoding="utf-8")

# Make the portrait clock wider and slightly larger while keeping it vertical.
clock_path = ROOT / "app/src/main/java/com/ssr/wordofgod/ClockScreen.kt"
clock = clock_path.read_text(encoding="utf-8")
old_clock = 'Canvas(Modifier.fillMaxWidth(0.78f).aspectRatio(0.72f).padding(8.dp).clickable { onClick() })'
new_clock = 'Canvas(Modifier.fillMaxWidth(0.88f).aspectRatio(0.82f).padding(6.dp).clickable { onClick() })'
if old_clock not in clock and new_clock not in clock:
    raise SystemExit("Expected analog clock size declaration not found")
clock = clock.replace(old_clock, new_clock)
clock_path.write_text(clock, encoding="utf-8")

wav_path = ROOT / "app/src/main/res/raw/church_bell.wav"
with wave.open(str(wav_path), "rb") as src:
    params = src.getparams()
    frames = src.readframes(src.getnframes())

samples = array.array("h")
samples.frombytes(frames)
import sys
if sys.byteorder != "little":
    samples.byteswap()

# The supplied six-second clip contains a second bell attack at about 4.0 seconds.
# Retain only the first strike and its natural decay before the second strike begins, then fade the tail gently.
cut = min(len(samples), int(params.framerate * 1.40))
single = samples[:cut]
fade = min(int(params.framerate * 0.20), len(single))
if fade:
    start = len(single) - fade
    for i in range(fade):
        single[start + i] = int(single[start + i] * (1.0 - i / max(1, fade - 1)))
if sys.byteorder != "little":
    single.byteswap()
with wave.open(str(wav_path), "wb") as dst:
    dst.setparams(params)
    dst.writeframes(single.tobytes())

print(f"Settings simplified; analog clock widened; bell sample set to a medium 1.4-second single strike ({len(single) / params.framerate:.2f}s).")
