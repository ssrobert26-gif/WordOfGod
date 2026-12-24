from pathlib import Path
p = Path('WordOfGod/app/src/main/java/com/ssr/wordofgod/Models.kt')
s = p.read_text(encoding='utf-8')
old = '''    private fun parse(ctx: Context, source: String, lang: String): List<Verse> {
        val arr = JSONArray(source)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            Verse(
                o.getString("book"), o.getString("bookTa"),
                o.getInt("chapter"), o.getInt("verse"),
                o.getString("text"), o.optString("topic", "general"), lang
            )
        }
    }'''
new = '''    private fun parse(ctx: Context, source: String, lang: String): List<Verse> {
        val arr = JSONArray(source)
        return (0 until arr.length()).map { i ->
            val o = arr.getJSONObject(i)
            if (o.has("reference")) {
                val ref = o.getString("reference").trim()
                val match = Regex("^(.+?)\\\\s+(\\\\d+):(\\\\d+)$").matchEntire(ref)
                    ?: throw IllegalArgumentException("தவறான வசனக் குறிப்பு: $ref")
                val bookTa = match.groupValues[1].trim()
                Verse(
                    TamilBookNames.toEnglish(bookTa), bookTa,
                    match.groupValues[2].toInt(), match.groupValues[3].toInt(),
                    o.getString("text"), o.optString("topic", "general"), lang
                )
            } else {
                Verse(
                    o.getString("book"), o.getString("bookTa"),
                    o.getInt("chapter"), o.getInt("verse"),
                    o.getString("text"), o.optString("topic", "general"), lang
                )
            }
        }
    }'''
if old not in s:
    raise SystemExit('Could not locate VerseRepo.parse() to patch safely.')
s = s.replace(old, new)
mapping = '''
/** Converts Tamil Bible book names used in reference/text JSON into canonical English names. */
private object TamilBookNames {
    private val names = mapOf(
        "ஆதியாகமம்" to "Genesis", "யாத்திராகமம்" to "Exodus",
        "லேவியராகமம்" to "Leviticus", "எண்ணாகமம்" to "Numbers",
        "உபாகமம்" to "Deuteronomy", "யோசுவா" to "Joshua",
        "நியாயாதிபதிகள்" to "Judges", "ரூத்" to "Ruth",
        "1 சாமுவேல்" to "1 Samuel", "2 சாமுவேல்" to "2 Samuel",
        "1 இராஜாக்கள்" to "1 Kings", "2 இராஜாக்கள்" to "2 Kings",
        "1 நாளாகமம்" to "1 Chronicles", "2 நாளாகமம்" to "2 Chronicles",
        "எஸ்றா" to "Ezra", "நெகேமியா" to "Nehemiah", "எஸ்தர்" to "Esther",
        "யோபு" to "Job", "சங்கீதம்" to "Psalms", "நீதிமொழிகள்" to "Proverbs",
        "பிரசங்கி" to "Ecclesiastes", "உன்னதப்பாட்டு" to "Song of Solomon",
        "ஏசாயா" to "Isaiah", "எரேமியா" to "Jeremiah", "புலம்பல்" to "Lamentations",
        "எசேக்கியேல்" to "Ezekiel", "தானியேல்" to "Daniel", "ஓசியா" to "Hosea",
        "யோவேல்" to "Joel", "ஆமோஸ்" to "Amos", "ஒபதியா" to "Obadiah",
        "யோனா" to "Jonah", "மீகா" to "Micah", "நாகூம்" to "Nahum",
        "ஆபகூக்" to "Habakkuk", "செப்பனியா" to "Zephaniah", "ஆகாய்" to "Haggai",
        "சகரியா" to "Zechariah", "மல்கியா" to "Malachi",
        "மத்தேயு" to "Matthew", "மாற்கு" to "Mark", "லூக்கா" to "Luke",
        "யோவான்" to "John", "அப்போஸ்தலர்" to "Acts", "ரோமர்" to "Romans",
        "1 கொரிந்தியர்" to "1 Corinthians", "2 கொரிந்தியர்" to "2 Corinthians",
        "கலாத்தியர்" to "Galatians", "எபேசியர்" to "Ephesians",
        "பிலிப்பியர்" to "Philippians", "கொலோசெயர்" to "Colossians",
        "1 தெசலோனிக்கேயர்" to "1 Thessalonians", "2 தெசலோனிக்கேயர்" to "2 Thessalonians",
        "1 தீமோத்தேயு" to "1 Timothy", "2 தீமோத்தேயு" to "2 Timothy",
        "தீத்து" to "Titus", "பிலேமோன்" to "Philemon", "எபிரெயர்" to "Hebrews",
        "யாக்கோபு" to "James", "1 பேதுரு" to "1 Peter", "2 பேதுரு" to "2 Peter",
        "1 யோவான்" to "1 John", "2 யோவான்" to "2 John", "3 யோவான்" to "3 John",
        "யூதா" to "Jude", "வெளிப்படுத்தின விசேஷம்" to "Revelation",
        "வெளிப்படுத்துதல்" to "Revelation"
    )
    fun toEnglish(bookTa: String): String = names[bookTa] ?: bookTa
}

'''
if 'private object TamilBookNames' not in s:
    s = s.replace('object VerseRepo {', mapping + 'object VerseRepo {')
p.write_text(s, encoding='utf-8')
print('Updated Tamil reference/text JSON import support.')
