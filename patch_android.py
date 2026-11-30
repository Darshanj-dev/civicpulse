import re, sys
from pathlib import Path
D = Path.home() / "AndroidStudioProjects/CivicPlus/app/src/main/java/com/example/civicplus"

def patch(name, pairs, marker):
    p = D / name; s = p.read_text(encoding="utf-8")
    if marker in s:
        print(f"{name}: already done"); return
    for old, new in pairs:
        if old not in s:
            sys.exit(f"{name}: could not find:\n{old}\nNothing changed in {name}.")
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8"); print(f"{name}: patched")

patch("Models.kt", [("    val native_script: String?,\n",
    "    val native_script: String?,\n    val romanized_text: String? = null,\n    val input_script: String? = null,\n")], "romanized_text")
patch("IntakeViewModel.kt", [
    ("    var saveMessage by mutableStateOf<String?>(null)\n        private set\n",
     "    var saveMessage by mutableStateOf<String?>(null)\n        private set\n    var savedRef by mutableStateOf<String?>(null)\n        private set\n"),
    ("            saving = true\n", "            saving = true\n            savedRef = null\n"),
    ("                val r = ApiClient.api.save(AnalyzeRequest(text))\n",
     "                val r = ApiClient.api.save(AnalyzeRequest(text))\n                savedRef = r.id\n"),
], "savedRef")
patch("IntakeScreen.kt", [
    ('    "Water illa" to "Jayanagar alli water supply illa 2 dina inda",\n',
     '    "Water illa" to "Jayanagar alli water supply illa 2 dina inda",\n'
     '    "ಕನ್ನಡ ಗುಂಡಿ" to "ಸಿಲ್ಕ್ ಬೋರ್ಡ್ ಹತ್ರ ದೊಡ್ಡ ಗುಂಡಿ ಇದೆ, ಮೂರು ದಿನ ಆಯ್ತು",\n'
     '    "ಕನ್ನಡ ತಂತಿ" to "ಮೆಜೆಸ್ಟಿಕ್ ಹತ್ರ ಕರೆಂಟ್ ತಂತಿ ಬಿದ್ದಿದೆ",\n'
     '    "ಕನ್ನಡ ನೀರು" to "ಜಯನಗರದಲ್ಲಿ ನೀರು ಬರ್ತಿಲ್ಲ ೨ ದಿನದಿಂದ",\n'),
    ('"Kannada, English or both. Analysis updates as you type."',
     '"Type in ಕನ್ನಡ, Kanglish or English. Analysis updates as you type."'),
    ('            Text("Got a reference like CP-1A2B3C4D? Check its status in the Track tab.", fontSize = 11.sp, color = CP.Muted)\n        }\n',
     '            Text("Got a tracking code like CP-1A2B3C4D? Check its status in the Track tab.", fontSize = 11.sp, color = CP.Muted)\n        }\n'
     '        vm.savedRef?.let { ReferenceCard(it) }\n'),
    ('        Text("Kannada script", fontSize = 11.sp, color = CP.Muted)\n',
     '        if (r.input_script == "kannada") {\n'
     '            Text("Kannada script detected · read as", fontSize = 11.sp, color = CP.Muted)\n'
     '            Text(r.romanized_text ?: "—", color = CP.Text)\n'
     '            Spacer(Modifier.height(8.dp))\n        }\n'
     '        Text("Kannada script", fontSize = 11.sp, color = CP.Muted)\n'),
], "ReferenceCard")
p = D / "Extra.kt"; s = p.read_text(encoding="utf-8")
if "fun TrackScreen()" in s:
    new = re.sub(r"// -+ Citizen reference lookup.*?(?=// -+ Settings)", "", s, count=1, flags=re.S)
    if "fun TrackScreen()" in new: sys.exit("Extra.kt: could not remove old TrackScreen. Nothing changed.")
    p.write_text(new, encoding="utf-8"); print("Extra.kt: old TrackScreen removed")
else:
    print("Extra.kt: already done")
patch("MainActivity.kt", [
    ("    var selected by remember { mutableIntStateOf(1) }\n", ""),
    ("Pill(name, selected = selected == i) { selected = i }", "Pill(name, selected = Nav.tab == i) { Nav.tab = i }"),
    ("when (selected) {", "when (Nav.tab) {"),
], "Nav.tab")
print("Done. Open Android Studio, File > Reload All from Disk, then Run.")
