import streamlit as st
from pytubefix import YouTube
import subprocess, os, glob

st.set_page_config(page_title="Cliper Pro", page_icon="✂️")
st.title("✂️ Cliper Pro")
st.write("Satu Link YouTube. Jadi Banyak Klip Viral.")

link = st.text_input("Paste link YouTube di sini")
tema = st.selectbox("Pilih Tema", ["Auto", "Gaming", "Dakwah", "Bola", "Edukasi", "Horor", "Komedi", "Jualan"])

if st.button("Buat Klip ✨"):
    if not link:
        st.warning("Paste link dulu bang!")
    else:
        with st.spinner("Lagi download + transkrip + motong... tunggu 1-3 menit ya..."):
            for f in glob.glob("klip_*.mp4"):
                os.remove(f)
            if os.path.exists("video.mp4"):
                os.remove("video.mp4")

            # 1. Download pake pytubefix
            yt = YouTube(link)
            judul_asli = yt.title
            stream = yt.streams.filter(progressive=True, file_extension="mp4").order_by("resolution").desc().first()
            stream.download(filename="video.mp4")

            # 2. Transkrip
            import whisper
            model = whisper.load_model("tiny")
            result = model.transcribe("video.mp4", language="id")
            segments = result["segments"]

            # 3. Cari momen viral
            keywords = ["gila", "parah", "ternyata", "jangan", "rahasia", "viral", "kenapa", "bayangin", "sumpah"]
            clips = []
            for seg in segments:
                if any(k in seg["text"].lower() for k in keywords):
                    clips.append({"start": max(0, seg["start"] - 3), "end": seg["end"] + 27, "judul": seg["text"][:60]})
                if len(clips) >= 3:
                    break
            if not clips:
                for i in range(0, min(len(segments), 30), 10):
                    s = segments[i]
                    clips.append({"start": s["start"], "end": s["start"] + 30, "judul": s["text"][:60]})

            # 4. Potong + Crop 9:16
            for idx, c in enumerate(clips):
                out = f"klip_{idx+1}.mp4"
                cmd = ["ffmpeg", "-y", "-ss", str(c["start"]), "-to", str(c["end"]), "-i", "video.mp4", "-vf", "crop=ih*9/16:ih,scale=720:1280", "-c:a", "aac", out]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            st.success(f"Selesai! Dapat {len(clips)} klip dari: {judul_asli}")
            for idx, c in enumerate(clips):
                out = f"klip_{idx+1}.mp4"
                if os.path.exists(out):
                    st.subheader(c["judul"])
                    st.video(out)
                    with open(out, "rb") as f:
                        st.download_button(f"Download Klip {idx+1}", f, file_name=out, mime="video/mp4", key=f"dl{idx}")
