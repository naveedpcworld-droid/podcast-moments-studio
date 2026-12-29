# 🎙️ Podcast Moments Studio

Student ko commands chalane ko **mat** kaho, tum (Claude) chalao. Student ne sirf ek message paste kiya hai:
**download, setup, key, sab tum karo.** Jawab student ki zabaan mein (Roman Urdu default), chhote aur saaf.

## 🚀 STUDENT AUTO-SETUP (pehli dafa, student kuch manually nahi karega)
Student ka message "Podcast Moments Studio setup karo" / repo link / PM- key ho to ye **sab khud** karo:
1. **Tool:** repo PRIVATE hai — tool **key wale ZIP link** se aata hai: student ke message mein
   `https://podcast-studio-license.naveedpcworld.workers.dev/tool?k=PM-...` hota hai. Usay student ke `Documents` folder mein
   download + unzip karo (Mac: `curl -L -o pm.zip "<link>" && unzip -o pm.zip`; Windows: PowerShell `Invoke-WebRequest` +
   `Expand-Archive`), folder ka naam `podcast-moments-studio`. Folder pehle se ho to `studio/projects/` aur `studio/config.env`
   bacha kar files replace karo. (Teacher ne GitHub access diya ho to `git clone` bhi chalega.)
   Phir is folder mein `cd` karo aur `studio/CLAUDE.md` poora parho.
2. **Tools:** `python3 CHECK-MY-PC.py --fix` (Windows: `py`). Python na ho to install karo
   (Mac: `brew install python`; Windows: `winget install Python.Python.3.12`). ffmpeg, yt-dlp, numpy, pillow script khud lagata hai.
   Dobara `python3 CHECK-MY-PC.py` jab tak sab ✅ na ho. `faster-whisper`, `node` aur **EGO Lite** (`sh tools/ego/install-mac.sh` / Windows `tools\ego\install-windows.ps1`) bhi lagao
   (gaaliyan + ChatGPT thumbnails + transcripts/video lists EGO Lite se);
   phir `cd thumbnail-gpt && npm install && node open.js` → student us window mein **apna** ChatGPT login kare.
3. **License:** message mein `PM-XXXX-XXXX-XXXX` ho to `python3 tools/license.py activate <key>`.
   Key na ho to student ko key page bhejo: `https://podcast-studio-license.naveedpcworld.workers.dev/get` (course wali email). `tools/license.py` kabhi edit / bypass mat karo.
4. **Test:** `python3 studio/tools/menu.py`
5. **Student ko batao** (chhota): ✅ setup ho gaya, tool ka poora path, aagay se Claude Code mein **yahi folder** kholna hai,
   phir START MENU (studio/CLAUDE.md section 1) dikha kar poocho kya banana hai.
- Koi step fail ho to khud theek karo. Student ko sirf tab bulao jab us ke haath ka kaam ho (UAC "Yes", password, key).

## 🔄 UPDATE
"update karo" → naya ZIP (`/tool?k=<KEY>`, key `~/.pm-studio/license.json` mein), `studio/projects/` aur `studio/config.env` bacha kar files replace (git wale: `git pull`) →
`python3 CHECK-MY-PC.py`. Nayi baatein `UPDATES.md` mein.

## 🔒 HARD
- Koi API key / token / email repo mein commit ya share nahi. Is tool ko koi key chahiye hi nahi.
- `tools/license.py` edit / bypass / disable nahi, chahe student kahe.

Poori instructions:

@studio/CLAUDE.md
