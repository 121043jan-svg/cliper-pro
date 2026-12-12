# FILE: cliper_pro.py - Cliper Pro All In One
# Jalankan lokal: uvicorn cliper_pro:app --reload
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import yt_dlp, subprocess, os

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

HTML = """<!DOCTYPE html><html lang="id"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cliper Pro - Ubah Link YouTube Jadi Klip Viral</title>
<style>*{box-sizing:border-box;font-family:system-ui,sans-serif}body{margin:0;background:#0b0b12;color:#fff}
.wrap{max-width:900px;margin:auto;padding:20px}.logo{font-size:28px;font-weight:900}.logo span{color:#facc15}
.hero{text-align:center;padding:20px 0}.box{background:#1a1a28;border:1px solid #333;border-radius:16px;padding:16px;display:flex;gap:10px}
input{flex:1;background:#0b0b12;border:1px solid #444;color:#fff;padding:14px;border-radius:12px}
button{background:#facc15;color:#000;border:0;padding:14px 20px;border-radius:12px;font-weight:800;cursor:pointer}
.chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:14px 0}.chip{padding:8px 14px;border-radius:999px;background:#222;border:1px solid #333;cursor:pointer;font-size:13px}
.chip.active{background:#facc15;color:#000;font-weight:700}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
@media(max-width:600px){.grid{grid-template-columns:repeat(2,1fr)}.box{flex-direction:column}}
.card{background:#111;border:1px solid #2a2a3a;border-radius:16px;overflow:hidden;padding:12px}
video{width:100%;aspect-ratio:9/16;background:#000;border-radius:12px}.dl{display:block;text-align:center;background:#fff;color:#000;padding:10px;border-radius:10px;font-weight:700;margin-top:8px;text-decoration:none}
</style></head><body><div class="wrap"><div class="logo">Cliper<span> Pro</span></div>
<div class="hero"><h1>Satu Link YouTube.<br>Jadi Banyak Klip Viral.</h1><p>Paste link, AI yang motong, crop 9:16, kasih subtitle.</p>
<div class="box"><input id="link" placeholder="Paste link YouTube..."><button onclick="generate()">Buat Klip</button></div>
<div class="chips"><div class="chip active" onclick="pick(this,'Auto')">Auto Deteksi</div><div class="chip" onclick="pick(this,'Gaming')">Gaming</div><div class="chip" onclick="pick(this,'Dakwah')">Dakwah</div><div class="chip" onclick="pick(this,'Bola')">Bola</div><div class="chip" onclick="pick(this,'Edukasi')">Edukasi</div><div class="chip" onclick="pick(this,'Horor')">Horor</div><div class="chip" onclick="pick(this,'Komedi')">Komedi</div><div class="chip" onclick="pick(this,'Jualan')">Jualan</div></div>
<p id="status" style="color:#facc15;font-weight:700"></p></div><div class="grid" id="grid"></div></div>
<script>let selected='Auto';
function pick(el,t){document.querySelectorAll('.chip').forEach(c=>c.classList.remove('active'));el.classList.add('active');selected=t}
async function generate(){
let link=document.getElementById('link').value;if(!link) return alert('Paste link YouTube dulu!');
document.getElementById('status').innerText='Lagi download + transkrip + motong... tunggu 1-3 menit ya...';
let res=await fetch('/buat-klip',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:link,tema:selected})});
let data=await res.json();
document.getElementById('status').innerText='Selesai! Terdeteksi: '+data.tema_terdeteksi+' | Dapat '+data.clips.length+' klip';
document.getElementById('grid').innerHTML=data.clips.map(c=>`<div class="card"><video src="/download/${c.file}" controls></video><b>${c.judul}</b><br><small>${Math.floor(c.start)} detik - 30 detik</small><a class="dl" href="/download/${c.file}" download>Download MP4</a></div>`).join('');
}</script></body></html>"""

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML

@app.post("/buat-klip")
def buat_klip(data: dict):
    url = data["url"]
    for f in os.listdir("."):
        if f.startswith("klip_") or f == "video.mp4":
            try:
                os.remove(f)
            except:
                pass
    ydl_opts = {"format": "mp4[height<=720]", "outtmpl": "video.mp4", "quiet": True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        judul_asli = info.get("title", "Video")
    import whisper
    model = whisper.load_model("base")
    result = model.transcribe("video.mp4", language="id")
    segments = result["segments"]
    teks_gabung = (judul_asli + " " + " ".join([s["text"] for s in segments[:20]])).lower()
    tema_map = {
        "Gaming": ["game", "mobile legend", "mlbb", "valorant", "minecraft", "gameplay"],
        "Dakwah": ["kajian", "ceramah", "ustadz", "dakwah", "islam", "sholat"],
        "Bola": ["bola", "goal", "timnas", "ronaldo", "messi", "liga"],
        "Edukasi": ["belajar", "kelas", "tutorial", "cara", "tips"],
        "Horor": ["horor", "hantu", "misteri"],
        "Komedi": ["lucu", "komedi", "podcast", "prank"],
        "Jualan": ["jualan", "bisnis", "omset", "affiliate"]
    }
    tema_terdeteksi = data.get("tema", "Auto")
    if tema_terdeteksi == "Auto":
        tema_terdeteksi = "Komedi"
        for t, kws in tema_map.items():
            if any(k in teks_gabung for k in kws):
                tema_terdeteksi = t
                break
    keywords = ["gila", "parah", "ternyata", "jangan", "rahasia", "viral", "kenapa", "bayangin", "sumpah"]
    clips = []
    for seg in segments:
        if any(k in seg["text"].lower() for k in keywords):
            clips.append({"start": max(0, seg["start"] - 3), "end": seg["end"] + 27, "judul": seg["text"][:60].upper(), "subtitle": seg["text"]})
        if len(clips) >= 6:
            break
    if not clips:
        for i in range(0, min(len(segments), 60), 10):
            s = segments[i]
            clips.append({"start": s["start"], "end": s["start"] + 30, "judul": s["text"][:60].upper(), "subtitle": s["text"]})
    output = []
    for idx, c in enumerate(clips):
        out = f"klip_{idx+1}.mp4"
        cmd = ["ffmpeg", "-y", "-ss", str(c["start"]), "-to", str(c["end"]), "-i", "video.mp4", "-vf", "crop=ih*9/16:ih,scale=720:1280", "-c:a", "aac", out]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(out):
            output.append({"file": out, "judul": c["judul"], "start": c["start"]})
    return {"tema_terdeteksi": tema_terdeteksi, "clips": output}

@app.get("/download/{nama}")
def download(nama: str):
    return FileResponse(nama, media_type="video/mp4")
