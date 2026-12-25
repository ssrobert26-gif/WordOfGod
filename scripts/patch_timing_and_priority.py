from pathlib import Path

path = Path("WordOfGod/app/src/main/java/com/ssr/wordofgod/AlarmService.kt")
s = path.read_text(encoding="utf-8")


def replace(old, new):
    global s
    if s.count(old) != 1:
        raise SystemExit(f"Expected exactly one match for: {old!r} (found {s.count(old)})")
    s = s.replace(old, new)


# A user alarm takes over from the hourly chime (id -1); otherwise the first sequence is kept.
replace("    private var running = false\n",
        "    private var running = false\n    private var session = 0\n")
replace("        if (running) return START_NOT_STICKY\n",
        """        if (running) {
            val incoming = intent?.getIntExtra("id", -1) ?: -1
            if (alarm?.id != -1 || incoming == -1) return START_NOT_STICKY
            handler.removeCallbacksAndMessages(null)
            releaseAudio()
            wakeLock?.let { if (it.isHeld) it.release() }
        }
""")

# Ignore late speech-engine callbacks that belong to a replaced sequence.
replace("        tts = TextToSpeech(this) { status -> handler.post { onTtsInit(status) } }",
        """        val current = ++session
        tts = TextToSpeech(this) { status -> handler.post { if (current == session) onTtsInit(status) } }""")
replace("        t.setOnUtteranceProgressListener(",
        "        val current = session\n        t.setOnUtteranceProgressListener(")
old_done = 'if (utteranceId == "time_intro") speakVerseAfterTime() else onSpoken()'
if s.count(old_done) != 2:
    raise SystemExit("Expected two speech completion callbacks")
s = s.replace(old_done,
              'if (current == session) { if (utteranceId == "time_intro") speakVerseAfterTime() else onSpoken() }')

# "Before verse" slider: pause between the bell/time announcement and the verse.
replace("        if (prefs.announceTime) speakTime() else speak()\n",
        "        if (prefs.announceTime) speakTime() else handler.postDelayed({ speak() }, prefs.introSec * 1000L)\n")
replace("""        configureVoice(t, if (v.lang == "ta") Locale("ta", "IN") else Locale.US)
        speak()
""", """        handler.postDelayed({
            configureVoice(t, if (v.lang == "ta") Locale("ta", "IN") else Locale.US)
            speak()
        }, prefs.introSec * 1000L)
""")

# "After verse" slider: wait before the alarm closes.
replace("val outro = if (player != null) prefs.outroSec * 1000L else 1000L",
        "val outro = maxOf(prefs.outroSec * 1000L, 1000L)")

path.write_text(s, encoding="utf-8")
print("Verse timing sliders restored; user alarms now take priority over the hourly chime.")
