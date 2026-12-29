#include "finisher.h"

#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_OUTLINE_H

#include <math.h>
#include <stdio.h>
#include <string.h>

/*
 * The hinter puts each bar on the pixel grid by itself and leaves the diagonals alone: at 16 pixels the bars of an equal
 * sign stood one pixel above the tip of the greater sign that follows. A sign goes back by whole pixels to where it is
 * drawn, so that its bars stay sharp.
 */

static const char *const level_signs[] = {"equal", "plus", "minus", "hyphen", "notequal"};

constexpr int MAX_BARS = 2;
constexpr double PIXEL = 64;

typedef struct {
    int first, last;
    double drawn, hinted;
} Bar;

/* The middle of the left end of a contour: that of its bar, or of its two bars, whatever crosses them. */
static double left_end(const FT_Outline *drawn, const FT_Outline *shown, int first, int last)
{
    FT_Pos left = drawn->points[first].x;
    for (int i = first; i <= last; i++)
        if (drawn->points[i].x < left)
            left = drawn->points[i].x;

    FT_Pos low = 0, high = 0;
    bool found = false;
    for (int i = first; i <= last; i++) {
        if (drawn->points[i].x > left + 8)
            continue;
        FT_Pos y = shown->points[i].y;
        low = !found || y < low ? y : low;
        high = !found || y > high ? y : high;
        found = true;
    }
    return (low + high) / 2.0 / PIXEL;
}

/* The bars of a sign at a size, as drawn and as hinted; 0 when it is not made of one or two contours. */
static int read_bars(FT_Face face, FT_UInt glyph, unsigned ppem, FT_Outline *kept, Bar bars[MAX_BARS])
{
    if (FT_Set_Pixel_Sizes(face, 0, ppem) || FT_Load_Glyph(face, glyph, FT_LOAD_NO_HINTING | FT_LOAD_NO_BITMAP))
        return 0;
    const FT_Outline *now = &face->glyph->outline;
    int count = now->n_contours;
    if (count < 1 || count > MAX_BARS || now->n_points != kept->n_points)
        return 0;
    memcpy(kept->points, now->points, (size_t)now->n_points * sizeof *now->points);
    if (FT_Load_Glyph(face, glyph, FT_LOAD_NO_AUTOHINT | FT_LOAD_NO_BITMAP))
        return 0;
    now = &face->glyph->outline;
    for (int i = 0, first = 0; i < count; i++) {
        int last = now->contours[i];
        bars[i] = (Bar){first, last, left_end(kept, kept, first, last), left_end(kept, now, first, last)};
        first = last + 1;
    }
    return count;
}

/* How far the bars stand from their place once moved: the middle of the sign counts first, then its worst bar. */
static double misplaced(const Bar *bars, const int *moves, int count)
{
    double middle = 0, worst = 0;
    for (int i = 0; i < count; i++) {
        double off = bars[i].hinted + moves[i] - bars[i].drawn;
        middle += off / count;
        worst = fmax(worst, fabs(off));
    }
    return 2 * fabs(middle) + worst;
}

static void best_moves(const Bar *bars, int count, int best[MAX_BARS])
{
    memset(best, 0, MAX_BARS * sizeof *best);
    double least = misplaced(bars, best, count) - 0.05;
    for (int a = -1; a <= 1; a++) {
        for (int b = -1; b <= (count > 1 ? 1 : -1); b++) {
            int moves[MAX_BARS] = {a, b};
            double now = misplaced(bars, moves, count);
            if (now < least) {
                least = now;
                memcpy(best, moves, sizeof moves);
            }
        }
    }
}

bool level(const uint8_t *hinted, size_t size, unsigned first_ppem, unsigned last_ppem, Buffer *control, const char **error)
{
    FT_Library library;
    if (FT_Init_FreeType(&library)) {
        *error = "FreeType does not start";
        return false;
    }
    FT_Face face;
    if (FT_New_Memory_Face(library, hinted, (FT_Long)size, 0, &face)) {
        FT_Done_FreeType(library);
        *error = "FreeType does not read the hinted font";
        return false;
    }

    bool ok = true;
    for (size_t s = 0; ok && s < sizeof level_signs / sizeof *level_signs; s++) {
        FT_UInt glyph = FT_Get_Name_Index(face, level_signs[s]);
        if (!glyph || FT_Load_Glyph(face, glyph, FT_LOAD_NO_SCALE))
            continue;
        FT_Outline kept;
        if (FT_Outline_New(library, (FT_UInt)face->glyph->outline.n_points, face->glyph->outline.n_contours, &kept)) {
            *error = "out of memory";
            ok = false;
            break;
        }
        for (unsigned ppem = first_ppem; ppem <= last_ppem; ppem++) {
            Bar bars[MAX_BARS];
            int moves[MAX_BARS];
            int count = read_bars(face, glyph, ppem, &kept, bars);
            best_moves(bars, count, moves);
            for (int i = 0; i < count; i++) {
                if (!moves[i])
                    continue;
                char line[96];
                int length = snprintf(line, sizeof line, "%s touch %d-%d yshift %d @ %u\n", level_signs[s], bars[i].first,
                                      bars[i].last, moves[i], ppem);
                put(control, line, (size_t)length);
            }
        }
        FT_Outline_Done(library, &kept);
    }
    if (ok && control->failed) {
        *error = "out of memory";
        ok = false;
    }
    FT_Done_Face(face);
    FT_Done_FreeType(library);
    return ok;
}
