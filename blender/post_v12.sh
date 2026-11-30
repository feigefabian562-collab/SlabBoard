#!/bin/bash
# V12-Schnitt: Titel und Tafeln über die gerenderten Szenen legen, Platinen-Szene (P) aus KiCad-Bildern bauen,
# jede Szene kurz aus Schwarz ein- und ausblenden, Schlusstafel anhängen, alles ohne Neukodierung zusammensetzen.
# Aufruf: post_v12.sh <Ordner mit v12_A.mp4 …> <Titelordner> <Ordner mit Platinenbildern> <Ausgabe.mp4>
set -e
SRC="$1"; TT="$2"; IMG="$3"; OUTF="$4"; WD=$(dirname "$OUTF")/post_tmp; mkdir -p "$WD"
dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
py() { python3 -c "print($1)"; }
enc="-c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -r 30 -movflags +faststart"
# Einblendzeiten der zweiten Tafel je Szene (Sekunden ab Szenenbeginn)
declare -A FI2=( [B]=1.4 [C]=4.6 [D]=3.2 [E]=3.4 [G]=1.4 [H]=1.4 [J]=5.2 )
: > "$WD/list.txt"
scene() {   # $1 = Szene, $2 = Eingabe
  S="$1"; IN="$2"; D=$(dur "$IN"); T="$TT/titel_$S.png"; T2="$TT/titel_${S}2.png"
  case $S in
    J) FI=0.3; FO=4.4 ;;
    K) FI=3.6; FO=999 ;;
    D) FI=0.5; FO=2.5 ;;
    *) FI=0.5; FO=$(py "max(1.2, $D - 1.1)") ;;
  esac
  FIN=0.3; [ "$S" = "A" ] && FIN=0.9
  FOUT=0.3; [ "$S" = "K" ] && FOUT=0.8
  BASE="[0:v]format=yuv420p,fade=t=in:st=0:d=$FIN,fade=t=out:st=$(py "$D - $FOUT"):d=$FOUT[b]"
  if [ -f "$T2" ] && [ -n "${FI2[$S]}" ]; then
    A2=${FI2[$S]}; O2=$(py "max($A2 + 1.0, $D - 0.9)")
    ffmpeg -y -v error -i "$IN" -loop 1 -framerate 30 -i "$T" -loop 1 -framerate 30 -i "$T2" -filter_complex \
      "$BASE;[1:v]format=rgba,fade=t=in:st=$FI:d=0.6:alpha=1,fade=t=out:st=$FO:d=0.6:alpha=1[t];[2:v]format=rgba,fade=t=in:st=$A2:d=0.6:alpha=1,fade=t=out:st=$O2:d=0.5:alpha=1[u];[b][t]overlay=0:0:shortest=1[bt];[bt][u]overlay=0:0:shortest=1,format=yuv420p[v]" \
      -map "[v]" $enc "$WD/s_$S.tmp.mp4" && mv "$WD/s_$S.tmp.mp4" "$WD/s_$S.mp4"
  else
    ffmpeg -y -v error -i "$IN" -loop 1 -framerate 30 -i "$T" -filter_complex \
      "$BASE;[1:v]format=rgba,fade=t=in:st=$FI:d=0.6:alpha=1,fade=t=out:st=$FO:d=0.6:alpha=1[t];[b][t]overlay=0:0:shortest=1,format=yuv420p[v]" \
      -map "[v]" $enc "$WD/s_$S.tmp.mp4" && mv "$WD/s_$S.tmp.mp4" "$WD/s_$S.mp4"
  fi
  echo "file 's_$S.mp4'" >> "$WD/list.txt"; echo "Szene $S fertig ($D s)"
}
platinen() {   # 3 Bilder je 2,6 s mit langsamer Fahrt, 0,5 s Überblendung, Titel P
  python3 - "$IMG" "$WD" <<'EOF'
import sys
from PIL import Image
src, wd = sys.argv[1], sys.argv[2]
for i, f in enumerate(("hauptplatine_top_schraeg.jpg", "hauptplatine_bottom.jpg", "slabpack_normal_oben.jpg")):
    im = Image.open(f"{src}/{f}").convert("RGB"); c = im.getpixel((8, 8))
    W, H = 3840, 2160; s = min(W / im.width, H / im.height) * 0.94
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    bg = Image.new("RGB", (W, H), c); bg.paste(im, ((W - im.width) // 2, (H - im.height) // 2)); bg.save(f"{wd}/p{i}.png")
EOF
  for i in 0 1 2; do
    ffmpeg -y -v error -loop 1 -framerate 30 -i "$WD/p$i.png" -vf "zoompan=z='1+0.07*on/90':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=2560x1440:fps=30,trim=duration=3.0,format=yuv420p" \
      $enc "$WD/p$i.mp4"
  done
  ffmpeg -y -v error -i "$WD/p0.mp4" -i "$WD/p1.mp4" -i "$WD/p2.mp4" -loop 1 -framerate 30 -i "$TT/titel_P.png" -filter_complex \
    "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=2.5[a];[a][2:v]xfade=transition=fade:duration=0.5:offset=5.0,fade=t=in:st=0:d=0.3,fade=t=out:st=7.7:d=0.3[b];[3:v]format=rgba,fade=t=in:st=0.4:d=0.6:alpha=1,fade=t=out:st=7.0:d=0.6:alpha=1[t];[b][t]overlay=0:0:shortest=1,format=yuv420p[v]" \
    -map "[v]" $enc "$WD/s_P.tmp.mp4" && mv "$WD/s_P.tmp.mp4" "$WD/s_P.mp4"
  echo "file 's_P.mp4'" >> "$WD/list.txt"; echo "Szene P fertig ($(dur "$WD/s_P.mp4") s)"
}
for S in A B C D E; do scene $S "$SRC/v12_$S.mp4"; done
platinen
for S in F G H I J K; do scene $S "$SRC/v12_$S.mp4"; done
# Schlusstafel 4 s
ffmpeg -y -v error -f lavfi -i "color=c=0x060608:s=2560x1440:r=30:d=4" -loop 1 -framerate 30 -i "$TT/titel_ende.png" -filter_complex \
  "[1:v]format=rgba,fade=t=in:st=0.2:d=0.7:alpha=1[t];[0:v][t]overlay=0:0:shortest=1,fade=t=out:st=3.4:d=0.6,format=yuv420p[v]" -map "[v]" $enc "$WD/s_Z.tmp.mp4" && mv "$WD/s_Z.tmp.mp4" "$WD/s_Z.mp4"
echo "file 's_Z.mp4'" >> "$WD/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$WD/list.txt" -c copy -movflags +faststart "$OUTF.tmp.mp4" && mv "$OUTF.tmp.mp4" "$OUTF"
echo "fertig: $OUTF ($(dur "$OUTF") s)"
