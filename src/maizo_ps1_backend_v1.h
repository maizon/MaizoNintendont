/* MAIZO / WiiSX 4.2.2 in-process adapter contract.
 *
 * This header is not an emulator. A WiiSX-derived implementation must link
 * into the same MAIZO boot.dol and provide MZPS1_GetNativeBackend().
 * No chainloading and no automatic fallback to an external WiiSX executable.
 */
#ifndef MAIZO_PS1_BACKEND_V1_H
#define MAIZO_PS1_BACKEND_V1_H
#include <stddef.h>
#define MZPS1_NATIVE_ABI 0x50533101u /* PS1 v1 */
typedef struct MZPS1_BackendV1 {
    unsigned int abi;
    unsigned int struct_size;
    const char *upstream_version; /* e.g. WiiSX 4.2.2 */
    /*
     * Blocking entry: takes loader-mounted FAT path usb:/ps1/game.cue;
     * returns only after user requests exit. Must save memory cards and
     * states safely, release GX/AI/VI, undo callbacks and restore libfat
     * ownership before returning control to the MAIZO game selector.
     * NULL bios_path means upstream's documented HLE/fallback behavior.
     *
     * NOTE: upstream WiiSX CMake builds a complete standalone Wii homebrew.
     * Its main() and libogc2 runtime cannot be passed as this callback
     * without isolating the PSX core and reworking GX, input, audio,
     * filesystem, virtual memory and startup/shutdown.
     */
    int (*boot)(const char *image_path,const char *bios_path);
    void (*request_stop)(void);
} MZPS1_BackendV1;

#ifdef __cplusplus
extern "C" {
#endif
/* Build must link WiiSX backend; no unimplemented fallback can pass. */
extern const MZPS1_BackendV1 *MZPS1_GetNativeBackend(void);
#ifdef __cplusplus
}
#endif
#endif
