set -e; mkdir -p /clips; cd /clips; F="ffmpeg -y -v error"
for i in 0 1 2 3; do $F -f lavfi -i "testsrc2=s=1920x1080:r=30" -ss $((i * 2)) -t 6 -vf "noise=alls=3:allf=t,format=yuv420p" -c:v libx264 -preset veryfast -crf 23 -g 30 clip$i.mp4 & done; wait
$F -f lavfi -i "testsrc2=s=3840x2160:r=30" -t 5 -vf "format=yuv420p10le" -c:v libx265 -preset ultrafast -crf 26 -x265-params "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc" -color_primaries bt2020 -color_trc arib-std-b67 -colorspace bt2020nc -tag:v hvc1 hdr4k.mp4
$F -f lavfi -i "sine=440:d=61" -af "tremolo=f=2" -c:a aac song.m4a; ls -l | awk '{print $5,$9}'
