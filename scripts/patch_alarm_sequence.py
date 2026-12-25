from pathlib import Path

p = Path("WordOfGod/app/src/main/java/com/ssr/wordofgod/AlarmService.kt")
s = p.read_text()
s = s.replace(
    """        if (running) {
            handler.removeCallbacksAndMessages(null)
            releaseAudio()
        }""",
    """        // A top-of-hour trigger and a user alarm can arrive together.
        // Keep the first sequence; never restart or layer another bell/voice.
        if (running) return START_NOT_STICKY"""
)
s = s.replace(
    "    private var spokenCount = 0\n    private var running = false",
    "    private var spokenCount = 0\n    private var running = false\n    private var bellStrikesRemaining = 0\n    private var bellSequenceDone = false\n    private var speechStarted = false"
)
s = s.replace(
    "        startMusic(a)\n        tts = TextToSpeech(this) { status -> handler.post { onTtsInit(status) } }",
    "        bellSequenceDone = false\n        speechStarted = false\n        startMusic(a)\n        tts = TextToSpeech(this) { status -> handler.post { onTtsInit(status) } }"
)
start = s.index("    private fun startMusic(a: AlarmItem) {")
end = s.index("\n    private fun onTtsInit(status: Int) {", start)
s = s[:start] + r'''    /** One completed bell strike per hour number; no audio loops under speech. */
    private fun startMusic(a: AlarmItem) {
        val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR).let {
            if (it == 0) 12 else it
        }
        bellStrikesRemaining = hour
        playNextBell(a)
    }

    private fun playNextBell(a: AlarmItem) {
        if (bellStrikesRemaining <= 0) {
            onBellSequenceComplete()
            return
        }
        val mp = MediaPlayer.create(applicationContext, R.raw.church_bell)
        if (mp == null) {
            bellStrikesRemaining = 0
            onBellSequenceComplete()
            return
        }
        player = mp
        mp.setAudioAttributes(
            AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build()
        )
        val vol = (a.volume / 100f) * (prefs.musicVolume / 100f)
        mp.setVolume(vol, vol)
        mp.setOnCompletionListener { completed ->
            completed.release()
            if (player === completed) player = null
            bellStrikesRemaining--
            if (bellStrikesRemaining > 0) handler.postDelayed({ playNextBell(a) }, 350L)
            else onBellSequenceComplete()
        }
        mp.setOnErrorListener { failed, _, _ ->
            failed.release()
            if (player === failed) player = null
            bellStrikesRemaining = 0
            onBellSequenceComplete()
            true
        }
        try {
            mp.start()
        } catch (_: Exception) {
            mp.release()
            if (player === mp) player = null
            bellStrikesRemaining = 0
            onBellSequenceComplete()
        }
    }

    private fun onBellSequenceComplete() {
        bellSequenceDone = true
        if (ttsReady) beginSpeechSequence()
    }

    private fun beginSpeechSequence() {
        if (speechStarted || !bellSequenceDone || !ttsReady) return
        speechStarted = true
        if (prefs.announceTime) speakTime() else speak()
    }
''' + s[end:]
s = s.replace(
    '''        ttsReady = true
        val intro = if (player != null) prefs.introSec * 1000L else 500L
        handler.postDelayed({
            if (prefs.announceTime) speakTime() else speak()
        }, intro)''',
    '''        ttsReady = true
        beginSpeechSequence()'''
)
p.write_text(s)

# Route the hourly trigger through the same serialized audio pipeline.
p = Path("WordOfGod/app/src/main/java/com/ssr/wordofgod/HourlyChime.kt")
s = p.read_text().replace("import android.media.MediaPlayer", "import androidx.core.content.ContextCompat")
start = s.index("class HourlyChimeReceiver : BroadcastReceiver() {")
s = s[:start] + '''class HourlyChimeReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        HourlyChime.schedule(context)
        ContextCompat.startForegroundService(
            context,
            Intent(context, AlarmService::class.java).putExtra("id", -1)
        )
    }
}
'''
p.write_text(s)


# Only the dedicated hourly trigger (id == -1) receives the counted bell strikes.
# A user-created alarm keeps its own selected audio and never gets N hourly chimes.
p = Path("WordOfGod/app/src/main/java/com/ssr/wordofgod/AlarmService.kt")
s = p.read_text(encoding="utf-8")
start = s.index("    private fun startMusic(a: AlarmItem) {")
end = s.index("\n    private fun playNextBell(a: AlarmItem) {", start)
new = '''    private fun startMusic(a: AlarmItem) {
        if (a.id != -1) {
            val selected = if (prefs.musicUri.isNotBlank()) {
                try { MediaPlayer.create(this, Uri.parse(prefs.musicUri)) } catch (_: Exception) { null }
            } else null
            val mp = selected ?: MediaPlayer.create(applicationContext, R.raw.church_bell)
            if (mp == null) { onBellSequenceComplete(); return }
            player = mp
            mp.setAudioAttributes(
                AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build()
            )
            val vol = (a.volume / 100f) * (prefs.musicVolume / 100f)
            mp.setVolume(vol, vol)
            mp.setOnCompletionListener { done ->
                done.release()
                if (player === done) player = null
                onBellSequenceComplete()
            }
            mp.setOnErrorListener { failed, _, _ ->
                failed.release()
                if (player === failed) player = null
                onBellSequenceComplete()
                true
            }
            try { mp.start() } catch (_: Exception) {
                mp.release()
                if (player === mp) player = null
                onBellSequenceComplete()
            }
            return
        }
        val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR).let {
            if (it == 0) 12 else it
        }
        bellStrikesRemaining = hour
        playNextBell(a)
    }
'''
s=s[:start]+new+s[end:]
p.write_text(s, encoding="utf-8")
print("Separated hourly counted chime from user-created alarm audio.")
