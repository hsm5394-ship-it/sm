#!/bin/bash
# Turn rendered frames into a 1080x1920 MP4: temporal de-flicker, upscale, soft bloom, vignette, film grain.
#   finish.sh FRAMES_DIR OUT.mp4
set -euo pipefail
ffmpeg -v error -y -framerate 24 -i "$1/%04d.png" -filter_complex "
[0:v]format=gbrp16le,format=yuv444p10le,atadenoise=0a=0.02:0b=0.03:1a=0.02:1b=0.03:2a=0.02:2b=0.03:s=5,
scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0,format=gbrp10le,split[a][b];
[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=26[glow];
[a][glow]blend=all_mode=screen:all_opacity=0.35,vignette=PI/12,format=yuv420p10le,noise=c0s=5:c0f=t,format=yuv420p[v]" \
 -map "[v]" -c:v libx264 -preset slow -crf 16 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$2"
