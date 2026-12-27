"""New sound on an already rendered picture: python remux.py VIDEO W"""
import sys, os, subprocess
v = os.path.abspath(sys.argv[1])
import chapters as C
mix = C.make_audio(C.timeline()); tmp = v[:-4] + ".new.mp4"
subprocess.run([C.ffmpeg(), "-v", "error", "-y", "-i", v, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", tmp], check=True)
os.replace(tmp, v)
subprocess.run([C.ffmpeg(), "-hide_banner", "-nostats", "-i", v, "-vn", "-af", "ebur128=peak=true:framelog=quiet,silencedetect=n=-45dB:d=1.5", "-f", "null", "-"])
