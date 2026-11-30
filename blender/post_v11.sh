#!/bin/bash
# Legt Titel, Höhen und Preistafel über die gerenderten Szenen, hängt eine Schlusstafel an und setzt alles zusammen.
# Aufruf: post_v11.sh <Ordner mit v11_A.mp4 …> <Titelordner> <Ausgabe.mp4>
set -e
SRC="$1"; TT="$2"; OUTF="$3"; WD=$(dirname "$OUTF")/post_tmp; mkdir -p "$WD"
dur() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"; }
enc="-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -r 30 -movflags +faststart"
: > "$WD/list.txt"
for S in A B C D E F G H I J K; do
  IN="$SRC/v11_$S.mp4"; D=$(dur "$IN"); T="$TT/titel_$S.png"
  case $S in
    J) FI=0.3; FO=4.3 ;;                                  # Beschriftung nur bei stehender Kamera
    K) FI=3.6; FO=999 ;;                                  # Preistafel bleibt bis zum Schluss
    *) FI=0.4; FO=$(python3 -c "print(max(1.2, $D - 1.0))") ;;
  esac
  PRE=""; POST=""
  [ "$S" = "A" ] && PRE=",fade=t=in:st=0:d=0.8"
  [ "$S" = "K" ] && POST=",fade=t=out:st=$(python3 -c "print($D - 0.6)"):d=0.6"
  ffmpeg -y -v error -i "$IN" -loop 1 -framerate 30 -i "$T" -filter_complex \
    "[1:v]format=rgba,fade=t=in:st=$FI:d=0.6:alpha=1,fade=t=out:st=$FO:d=0.6:alpha=1[t];[0:v]format=yuv420p$PRE[b];[b][t]overlay=0:0:shortest=1$POST,format=yuv420p[v]" \
    -map "[v]" $enc "$WD/s_$S.tmp.mp4" && mv "$WD/s_$S.tmp.mp4" "$WD/s_$S.mp4"
  echo "file 's_$S.mp4'" >> "$WD/list.txt"; echo "Szene $S fertig ($D s)"
done
# Schlusstafel 3 s
ffmpeg -y -v error -f lavfi -i "color=c=0x060608:s=2560x1440:r=30:d=3" -loop 1 -framerate 30 -i "$TT/titel_ende.png" -filter_complex \
  "[1:v]format=rgba,fade=t=in:st=0.2:d=0.7:alpha=1[t];[0:v][t]overlay=0:0:shortest=1,fade=t=out:st=2.4:d=0.6,format=yuv420p[v]" -map "[v]" $enc "$WD/s_Z.tmp.mp4" && mv "$WD/s_Z.tmp.mp4" "$WD/s_Z.mp4"
echo "file 's_Z.mp4'" >> "$WD/list.txt"
ffmpeg -y -v error -f concat -safe 0 -i "$WD/list.txt" -c copy -movflags +faststart "$OUTF.tmp.mp4" && mv "$OUTF.tmp.mp4" "$OUTF"
echo "fertig: $OUTF ($(dur "$OUTF") s)"
