# Third-party software

The desktop application uses yt-dlp and its dependencies for media extraction,
FFmpeg for merging/conversion, psutil for process control and Tk/Python for its UI.
Aria2 and Node.js are optional runtime tools; release builds include them when present.

`scripts/collect_licenses.py` collects installed Python package license texts and
upstream notices for FFmpeg, Aria2 and Node.js into `licenses/`. The build embeds
that directory and this file in the executable. Source builds must supply license
and source notices for the actual tool binaries they distribute.

FFmpeg builds can have different licensing depending on enabled components.
Builds with libx264/libx265 require GPL terms. Corresponding source and build
instructions must remain available to recipients. See https://ffmpeg.org/legal.html.
The prepared imageio-ffmpeg binary's origin is https://github.com/imageio/imageio-ffmpeg.
Aria2 upstream source is https://github.com/aria2/aria2, and Node.js upstream source
is https://github.com/nodejs/node. yt-dlp is https://github.com/yt-dlp/yt-dlp.
