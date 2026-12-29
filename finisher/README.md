# finisher

Takes an unhinted TrueType font, hints it with ttfautohint's library (hinting range 8 to 48) and writes the `.ttf` and the `.woff2`.

The hinter rounds each bar by itself: `level.c` reads its result at every size and moves `=`, `+`, `-`, `−` and `≠` back by whole pixels to where they are drawn.

```
finish <in.ttf> <out> [--name-last]
```

`--name-last` keeps the `name` table last and uncompressed in the WOFF2, so that the site can rewrite it. `SOURCE_DATE_EPOCH` fixes `head.modified`. Exit code: 0 done, 1 failure, 2 bad usage.

## Build

CMake 3.28 or newer, GCC 13 or newer (C23), a C++ compiler for HarfBuzz, and network access at configure time.

```
cmake -S finisher -B <build>
cmake --build <build> -j
```

On Windows with MinGW, name the toolchain so that CMake does not pick another compiler:

```
cmake -S finisher -B <build> -G "MinGW Makefiles" -DCMAKE_C_COMPILER=<mingw>/bin/gcc.exe -DCMAKE_CXX_COMPILER=<mingw>/bin/g++.exe -DCMAKE_MAKE_PROGRAM=<mingw>/bin/mingw32-make.exe
```

## Dependencies

Build tools, linked statically into `finish` and not shipped in the font. Versions and SHA-256 are pinned in `CMakeLists.txt`.

| Library | Version | Licence |
| --- | --- | --- |
| [ttfautohint](https://github.com/fonttools/ttfautohint) | 1.8.4.16-eb64 (generated files from the 1.8.4 release) | FreeType License or GPLv2 |
| [FreeType](https://freetype.org) | 2.13.3 | FreeType License or GPLv2 |
| [HarfBuzz](https://github.com/harfbuzz/harfbuzz) | 8.5.0 | Old MIT |
| [Brotli](https://github.com/google/brotli) | 1.2.1 | MIT |
