cmake_minimum_required(VERSION 3.28)
project(finisher LANGUAGES C CXX)

include(FetchContent)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(BUILD_SHARED_LIBS OFF)

function(fetch name url hash)
  FetchContent_Declare(${name} URL ${url} URL_HASH SHA256=${hash} DOWNLOAD_EXTRACT_TIMESTAMP TRUE EXCLUDE_FROM_ALL ${ARGN})
  FetchContent_MakeAvailable(${name})
  set(${name}_SOURCE_DIR ${${name}_SOURCE_DIR} PARENT_SCOPE)
endfunction()

foreach(option FT_DISABLE_ZLIB FT_DISABLE_BZIP2 FT_DISABLE_PNG FT_DISABLE_HARFBUZZ FT_DISABLE_BROTLI BROTLI_DISABLE_TESTS)
  set(${option} ON CACHE BOOL "" FORCE)
endforeach()
set(BROTLI_BUILD_TOOLS OFF CACHE BOOL "" FORCE)

fetch(freetype
  https://download.savannah.gnu.org/releases/freetype/freetype-2.13.3.tar.xz
  0550350666d427c74daeb85d5ac7bb353acba5f76956395995311a9c6f063289)
fetch(brotli
  https://github.com/google/brotli/archive/refs/tags/v1.2.1.tar.gz
  98d35d11a78dc453aebb7d10c3748f3f73ff78c8267c0dc697b8631f67bf7e8f)
# Source-only archives: SOURCE_SUBDIR names a missing folder so that nothing of theirs is configured.
fetch(harfbuzz
  https://github.com/harfbuzz/harfbuzz/releases/download/8.5.0/harfbuzz-8.5.0.tar.xz
  77e4f7f98f3d86bf8788b53e6832fb96279956e1c3961988ea3d4b7ca41ddc27
  SOURCE_SUBDIR none)
fetch(ttfautohint
  https://github.com/fonttools/ttfautohint/archive/eb64cdf2116a77b5091f1fe84a67abd051d362bc.tar.gz
  e28fd965f3736b237bd2699f5dae8e7dbae39b313a6fa7f98417ac1a025ca725
  SOURCE_SUBDIR none)
# The release tarball ships the flex, bison and perl outputs; their inputs are those of the commit above.
fetch(ttfautohint_release
  https://download.savannah.gnu.org/releases/freetype/ttfautohint-1.8.4.tar.gz
  8a876117fa6ebfd2ffe1b3682a9a98c802c0f47189f57d3db4b99774206832e1
  SOURCE_SUBDIR none)

add_library(harfbuzz STATIC ${harfbuzz_SOURCE_DIR}/src/harfbuzz.cc)
target_include_directories(harfbuzz SYSTEM PUBLIC ${harfbuzz_SOURCE_DIR}/src)
target_compile_definitions(harfbuzz PRIVATE HAVE_FREETYPE HB_NO_MT)
target_compile_options(harfbuzz PRIVATE -fno-exceptions -fno-rtti)
if(MINGW)
  target_compile_options(harfbuzz PRIVATE -Wa,-mbig-obj)
endif()
target_link_libraries(harfbuzz PUBLIC freetype)

set(generated ${CMAKE_CURRENT_BINARY_DIR}/ttfautohint)
foreach(file tablue.c tablue.h tacontrol-bison.c tacontrol-bison.h tacontrol-flex.c tacontrol-flex.h)
  configure_file(${ttfautohint_release_SOURCE_DIR}/lib/${file} ${generated}/${file} COPYONLY)
endforeach()

set(ttfa_version 1.8.4.16-eb64)
file(READ ${ttfautohint_SOURCE_DIR}/lib/ttfautohint.h.in header)
string(REPLACE "%TTFAUTOHINT_MAJOR%" 1 header "${header}")
string(REPLACE "%TTFAUTOHINT_MINOR%" 8 header "${header}")
string(REPLACE "%TTFAUTOHINT_REVISION%" 4 header "${header}")
string(REPLACE "%TTFAUTOHINT_VERSION%" ${ttfa_version} header "${header}")
file(CONFIGURE OUTPUT ${generated}/ttfautohint.h CONTENT "@header@" @ONLY)
configure_file(config.h.in ${generated}/config.h @ONLY)

set(sources numberset sds-wrapper tabytecode tacontrol tacvt tadsig tadummy tadump taerror tafeature tafile tafont
  tafpgm tagasp tagloadr taglobal taglyf tagpos tahints tahmtx talatin taloader taloca tamaxp taname tapost taprep
  taranges tascript tasfnt tashaper tasort tatables tatime tattc tattf tattfa taversion ttfautohint)
list(TRANSFORM sources PREPEND ${ttfautohint_SOURCE_DIR}/lib/)
list(TRANSFORM sources APPEND .c)
add_library(ttfautohint STATIC ${sources}
  ${generated}/tablue.c ${generated}/tacontrol-bison.c ${generated}/tacontrol-flex.c)
target_include_directories(ttfautohint SYSTEM PUBLIC ${generated} ${ttfautohint_SOURCE_DIR}/lib)
target_link_libraries(ttfautohint PUBLIC harfbuzz freetype)
target_compile_definitions(ttfautohint PRIVATE _GNU_SOURCE)
if(MINGW)
  target_sources(ttfautohint PRIVATE strndup.c)
  set_source_files_properties(strndup.c PROPERTIES COMPILE_OPTIONS "-Wall;-Wextra;-Wpedantic")
elseif(UNIX)
  target_link_libraries(ttfautohint PUBLIC m)
endif()

add_executable(finish main.c hint.c level.c sfnt.c woff2.c)
set_target_properties(finish PROPERTIES C_STANDARD 23 C_STANDARD_REQUIRED ON C_EXTENSIONS OFF)
target_compile_options(finish PRIVATE -Wall -Wextra -Wpedantic)
target_link_libraries(finish PRIVATE ttfautohint freetype brotlienc)
if(WIN32)
  target_link_options(finish PRIVATE -static)
endif()
