import yt_dlp
import os
import shutil
from typing import List

# === CONFIGURARE ===
playlist_url = "https://www.youtube.com/playlist?list=PLiVLdIV18yeUzWUjxxfIv2lw4qRoGx6Di"
# modifică aici folderul unde vrei să salvezi
save_folder = r"C:\Users\Public\Music\PlaylistYouTube"

# Creează folderul dacă nu există
os.makedirs(save_folder, exist_ok=True)

# Colectăm statistici simple despre descărcări/conversie
stats = {
    "items_started": 0,
    "items_finished": 0,
    "converted_mp3": 0,
    "errors": 0,
}

# Detectăm ffmpeg (necesar pentru conversia în MP3)
ffmpeg_location = None  # directorul care conține ffmpeg.exe
_candidate_bins = [
    shutil.which("ffmpeg"),
    r"C:\\ffmpeg\\bin\\ffmpeg.exe",
    r"C:\\Program Files\\ffmpeg\\bin\\ffmpeg.exe",
    r"C:\\Program Files (x86)\\ffmpeg\\bin\\ffmpeg.exe",
]
for _path in _candidate_bins:
    if _path and os.path.isfile(_path):
        ffmpeg_location = os.path.dirname(_path)
        break
if not ffmpeg_location:
    print("⚠️ ffmpeg nu a fost găsit în PATH. Conversia în MP3 poate eșua.")
    print("   Soluții rapide: instalați ffmpeg sau setați manual 'ffmpeg_location'. Vezi instrucțiunile de mai jos.")


def hook(d: dict):
    status = d.get("status")
    if status == "downloading":
        # numărăm doar când începe un item nou
        # yt-dlp trimite multe actualizări; folosim current_info pentru unicitate
        pass
    elif status == "finished":
        # Finalul descărcării unui fișier sursă (înainte de post-procesare)
        stats["items_finished"] += 1
    elif status == "error":
        stats["errors"] += 1

    # Evenimente de post-procesare (extragere MP3)
    pp = d.get("postprocessor")
    if pp == "FFmpegExtractAudio" and status == "finished":
        stats["converted_mp3"] += 1


# Setări pentru yt-dlp
ydl_opts = {
    'format': 'bestaudio/best',
    'outtmpl': os.path.join(save_folder, '%(title)s.%(ext)s'),
    'ignoreerrors': True,
    'verbose': True,  # log detaliat în consolă
    'progress_hooks': [hook],
    # Dacă am detectat ffmpeg, indicăm explicit locația
    **({'ffmpeg_location': ffmpeg_location} if ffmpeg_location else {}),
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
}

# Descărcare playlist
try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        # get info pentru a ști câte elemente sunt în playlist (opțional)
        # Nu oprim dacă nu e playlist; yt-dlp gestionează oricum.
        try:
            info = ydl.extract_info(playlist_url, download=False)
            if info and info.get('_type') == 'playlist':
                entries: List[dict] = info.get('entries') or []
                stats["items_started"] = len(entries)
            else:
                print(
                    "ℹ️ URL-ul nu pare a fi un playlist sau API-ul nu a returnat tip 'playlist'. Vom încerca descărcarea directă.")
        except yt_dlp.utils.DownloadError as de:
            # Diagnostic prietenos pentru cazurile comune: privat, șters, restricții, cookies necesare
            stats["errors"] += 1
            msg = str(de)
            print(f"\n❌ Nu pot accesa playlist-ul: {msg}")
            low = msg.lower()
            if "private" in low:
                print(
                    "➡ Playlist privat. Adaugă cookies din browser (ex.: 'cookiesfrombrowser': ('edge',) sau 'cookiefile').")
            elif "does not exist" in low or "not exist" in low or "404" in low:
                print(
                    "➡ Playlist șters sau ID/URL greșit. Verifică linkul în browser (neautentificat).")
            elif "sign in" in low or "login" in low or "age" in low:
                print(
                    "➡ Restricționat (autentificare/age). Folosește cookies din browser.")
            else:
                print(
                    "➡ Poate fi temporar (YouTube/ rețea). Încearcă din nou sau actualizează yt-dlp.")
            # nu oprim complet; lăsăm ydl.download să încerce, poate e URL de video
        except Exception as e:
            # Alte erori minore la prefetch
            print(f"ℹ️ Nu am putut pre-încărca info despre playlist: {e}")

        result = ydl.download([playlist_url])
except Exception as e:
    stats["errors"] += 1
    print(f"\n❌ Eroare neprevăzută: {e}")

print("\n===== REZUMAT =====")
if stats["items_started"]:
    print(f"Elemente în playlist: {stats['items_started']}")
print(f"Descărcări finalizate: {stats['items_finished']}")
print(f"Convertite în MP3: {stats['converted_mp3']}")
print(f"Erori raportate: {stats['errors']}")
print("===================\n")

if stats["errors"] == 0:
    print("✅ Descărcare finalizată! Fișierele MP3 sunt în:", save_folder)
else:
    print("⚠️ Au existat unele erori. Verifică logul de mai sus și asigură-te că ffmpeg este instalat și în PATH.")
