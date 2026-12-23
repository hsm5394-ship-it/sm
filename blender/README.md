# Cafe glass

A 6-second photoreal vertical shot of an iced coffee by a cafe window, made only with code
(Blender's Python module, Cycles). No textures, HDRIs or models are imported.

    python3.13 -m venv venv && venv/bin/pip install bpy==5.2.6
    venv/bin/python cafe_glass.py frames --scale 60 --samples 24
    ./finish.sh frames cafe-glass.mp4

At these settings a frame takes about 50 s on 4 CPU cores. With more time or a faster machine, use
`--scale 100 --samples 128` for native 1080x1920. An interrupted render resumes where it stopped.
