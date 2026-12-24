from pathlib import Path
root = Path('WordOfGod/app/src/main')
base = root / 'java/com/ssr/wordofgod'
p = base / 'ClockScreen.kt'
s = p.read_text()
s = s.replace('    val verse = remember { VerseRepo.daily(ctx, p) }', '    val verse = remember { VerseRepo.daily(ctx, p) }\n    val announcer = remember { ClockTapAnnouncer(ctx) }\n    DisposableEffect(announcer) { onDispose { announcer.release() } }')
s = s.replace('        AnalogClockFace(now)', '        AnalogClockFace(now, onClick = { announcer.announce() })')
s = s.replace('private fun AnalogClockFace(now: Date) {', 'private fun AnalogClockFace(now: Date, onClick: () -> Unit) {')
s = s.replace('Canvas(Modifier.fillMaxWidth().aspectRatio(1f).padding(8.dp)) {', 'Canvas(Modifier.fillMaxWidth().aspectRatio(1f).padding(8.dp).clickable { onClick() }) {')
p.write_text(s)
(base / 'ClockTapAnnouncer.kt').write_text(r'''package com.ssr.wordofgod
import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.speech.tts.TextToSpeech
import java.util.Calendar
import java.util.Locale
class ClockTapAnnouncer(context: Context) {
    private val app = context.applicationContext
    private val prefs = Prefs(app)
    private var ttsReady = false
    private var speakAfterBell = false
    private var player: MediaPlayer? = null
    private var tts: TextToSpeech? = null
    init {
        tts = TextToSpeech(app) { status ->
            if (status == TextToSpeech.SUCCESS) {
                val locale = if (prefs.timeLanguage == "en") Locale.US else Locale("ta", "IN")
                val result = tts?.setLanguage(locale) ?: TextToSpeech.LANG_MISSING_DATA
                if (result < TextToSpeech.LANG_AVAILABLE && locale.language == "ta") tts?.setLanguage(Locale.US)
                tts?.setSpeechRate(0.9f)
                ttsReady = true
                if (speakAfterBell) speakTime()
            }
        }
    }
    fun announce() {
        player?.release()
        val bell = MediaPlayer.create(app, R.raw.church_bell)
        if (bell == null) { if (ttsReady) speakTime() else speakAfterBell = true; return }
        player = bell
        bell.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ASSISTANCE_SONIFICATION).setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build())
        bell.setOnCompletionListener {
            it.release(); if (player === it) player = null
            if (ttsReady) speakTime() else speakAfterBell = true
        }
        bell.setOnErrorListener { mp, _, _ ->
            mp.release(); if (player === mp) player = null
            if (ttsReady) speakTime() else speakAfterBell = true
            true
        }
        bell.start()
    }
    private fun speakTime() {
        speakAfterBell = false
        val text = if (prefs.timeLanguage == "en") englishTime() else tamilTime()
        val locale = if (prefs.timeLanguage == "en") Locale.US else Locale("ta", "IN")
        val result = tts?.setLanguage(locale) ?: return
        if (result < TextToSpeech.LANG_AVAILABLE && locale.language == "ta") tts?.setLanguage(Locale.US)
        tts?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "clock_time")
    }
    private fun englishTime(): String {
        val c = Calendar.getInstance()
        val h = c.get(Calendar.HOUR).let { if (it == 0) 12 else it }
        val m = c.get(Calendar.MINUTE)
        val period = if (c.get(Calendar.AM_PM) == Calendar.AM) "AM" else "PM"
        val time = when { m == 0 -> "$h"; m < 10 -> "$h oh $m"; else -> "$h $m" }
        return "$time $period"
    }
    private fun tamilNumber(n: Int): String {
        val ones = listOf("பூஜ்ஜியம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஐந்து", "ஆறு", "ஏழு", "எட்டு", "ஒன்பது", "பத்து", "பதினொன்று", "பன்னிரண்டு", "பதின்மூன்று", "பதினான்கு", "பதினைந்து", "பதினாறு", "பதினேழு", "பதினெட்டு", "பத்தொன்பது")
        val tens = mapOf(20 to "இருபது", 30 to "முப்பது", 40 to "நாற்பது", 50 to "ஐம்பது")
        if (n in 0..19) return ones[n]
        val base = (n / 10) * 10; val rem = n % 10
        val prefix = when (base) { 20 -> "இருபத்தி"; 30 -> "முப்பத்தி"; 40 -> "நாற்பத்தி"; else -> "ஐம்பத்தி" }
        return if (rem == 0) tens[base] ?: "" else "$prefix \${ones[rem]}"
    }
    private fun tamilTime(): String {
        val c = Calendar.getInstance(); val h24 = c.get(Calendar.HOUR_OF_DAY)
        val h12 = (h24 % 12).let { if (it == 0) 12 else it }
        val period = when (h24) { in 4..11 -> "காலை"; in 12..15 -> "பிற்பகல்"; in 16..18 -> "மாலை"; else -> "இரவு" }
        val hour = if (h12 == 1) "ஒரு" else tamilNumber(h12)
        val minute = c.get(Calendar.MINUTE)
        val minutePart = if (minute == 0) "" else " \${tamilNumber(minute)} நிமிடம்"
        return "$period $hour மணி$minutePart"
    }
    fun release() {
        player?.release(); player = null
        tts?.stop(); tts?.shutdown(); tts = null
    }
}
''')
(base / 'HourlyChime.kt').write_text(r'''package com.ssr.wordofgod
import android.app.AlarmManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.media.MediaPlayer
import java.util.Calendar
object HourlyChime {
    private const val REQUEST_CODE = 7319
    fun schedule(context: Context) {
        val ctx = context.applicationContext
        val next = Calendar.getInstance().apply {
            set(Calendar.MINUTE, 0); set(Calendar.SECOND, 0); set(Calendar.MILLISECOND, 0)
            add(Calendar.HOUR_OF_DAY, 1)
        }
        val pi = PendingIntent.getBroadcast(ctx, REQUEST_CODE, Intent(ctx, HourlyChimeReceiver::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val show = PendingIntent.getActivity(ctx, REQUEST_CODE + 1, Intent(ctx, MainActivity::class.java), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val manager = ctx.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        manager.setAlarmClock(AlarmManager.AlarmClockInfo(next.timeInMillis, show), pi)
    }
}
class HourlyChimeReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        HourlyChime.schedule(context)
        val pending = goAsync()
        try {
            val player = MediaPlayer.create(context.applicationContext, R.raw.church_bell)
            if (player == null) { pending.finish(); return }
            player.setOnCompletionListener { it.release(); pending.finish() }
            player.setOnErrorListener { mp, _, _ -> mp.release(); pending.finish(); true }
            player.start()
        } catch (_: Exception) { pending.finish() }
    }
}
''')
p = base / 'MainActivity.kt'; s = p.read_text().replace('        Scheduler.rescheduleAll(this)', '        Scheduler.rescheduleAll(this)\n        HourlyChime.schedule(this)'); p.write_text(s)
p = base / 'Receivers.kt'; s = p.read_text().replace('        Scheduler.rescheduleAll(ctx)', '        Scheduler.rescheduleAll(ctx)\n        HourlyChime.schedule(ctx)'); p.write_text(s)
p = root / 'AndroidManifest.xml'; s = p.read_text().replace('        <receiver android:name=".AlarmReceiver" android:exported="false" />', '        <receiver android:name=".AlarmReceiver" android:exported="false" />\n        <receiver android:name=".HourlyChimeReceiver" android:exported="false" />'); p.write_text(s)
print('Applied clock-tap and hourly-chime patches.')
