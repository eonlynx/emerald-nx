"""Test the patched visible encounter movement without a ROM or console."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from voxel_runtime_test import function


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", type=Path, required=True)
    args = parser.parse_args()
    source = (args.tree / "src/wild_encounter.c").read_text(encoding="utf-8")
    struct_start = source.index("struct VisibleWild\n")
    struct_end = source.index("\n};", struct_start) + len("\n};")

    fixture = """
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
typedef uint8_t bool8, u8;
typedef int8_t s8;
typedef int16_t s16;
typedef uint16_t u16;
typedef uint32_t u32;
#define TRUE 1
#define VW_MAX 1
"""
    fixture += source[struct_start:struct_end]
    fixture += """
static struct VisibleWild sVisible[VW_MAX];
static bool8 sVisibleShifted;
static u32 direction;
static u32 Random(void) { return direction; }
static bool8 VisibleTileFits(s16 x, s16 y, bool8 water) {
    (void)x; (void)y; (void)water;
    return TRUE;
}
static struct VisibleWild *VisibleAt(s16 x, s16 y, const struct VisibleWild *skip) {
    (void)x; (void)y; (void)skip;
    return NULL;
}
"""
    fixture += function(source, "static void VisibleMove(")
    fixture += function(source, "void VisibleWild_CameraShift(")
    fixture += """
int main(void) {
    struct VisibleWild *wild = &sVisible[0];
    *wild = (struct VisibleWild){
        .x = 7, .y = 8, .homeLeft = 7, .homeRight = 12, .homeTop = 7, .homeBottom = 11
    };

    direction = 2;
    VisibleMove(wild, 6, 8, 0);
    assert(wild->progress == 0 && wild->idle == 30);

    VisibleWild_CameraShift(4, -2);
    assert(sVisibleShifted && wild->x == 3 && wild->y == 10);
    assert(wild->homeLeft == 3 && wild->homeRight == 8);
    assert(wild->homeTop == 9 && wild->homeBottom == 13);
    wild->idle = 0;
    VisibleMove(wild, 0, 0, 0);
    assert(wild->progress == 0);

    wild->idle = 0;
    direction = 3;
    VisibleMove(wild, 0, 0, 0);
    assert(wild->progress == 1 && wild->dx == 1);
}
"""

    with tempfile.TemporaryDirectory(prefix="visible-wild-bounds-") as temporary:
        path = Path(temporary)
        source_file, executable = path / "test.c", path / "test"
        source_file.write_text(fixture, encoding="utf-8")
        subprocess.run(
            ["cc", "-std=c99", "-Wall", "-Wextra", "-Werror", str(source_file), "-o", str(executable)],
            check=True,
        )
        subprocess.run([str(executable)], check=True)


if __name__ == "__main__":
    main()
