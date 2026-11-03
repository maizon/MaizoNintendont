/* Maizo native in-process media module ABI v1.
 * A Wii .dol is a complete application, NOT a Maizo media module.
 * This contract is for native PPC engine code owned by the Maizo runtime.
 * External module loading/relocation is deliberately NOT claimed here.
 */
#ifndef MAIZO_MEDIA_ABI_V1_H
#define MAIZO_MEDIA_ABI_V1_H
#include <gccore.h>
#define MZ_MEDIA_ABI_VERSION 0x00010000u
#define MZ_MEDIA_VIDEO (1u<<0)
#define MZ_MEDIA_AUDIO (1u<<1)
#define MZ_MEDIA_IMAGE (1u<<2)
#define MZ_MEDIA_INPUT (1u<<3)
typedef enum {
    MZ_MEDIA_OK=0, MZ_MEDIA_UNSUPPORTED=-1, MZ_MEDIA_IO=-2,
    MZ_MEDIA_NO_MEMORY=-3, MZ_MEDIA_BAD_STATE=-4,
    MZ_MEDIA_MOUNT_FAILED=-5, MZ_MEDIA_FILE_FAILED=-6,
    MZ_MEDIA_PLAYER_EXITED=-7, MZ_MEDIA_PLAYER_TIMEOUT=-8,
    MZ_MEDIA_BRIDGE_FAILED=-9,
    MZ_MEDIA_OPEN_STREAM_FAILED=-10, MZ_MEDIA_DEMUXER_FAILED=-11,
    MZ_MEDIA_VIDEO_LIMIT=-12
} MZ_MediaResult;
typedef enum {
    MZ_MEDIA_BTN_UP=1u<<0,
    MZ_MEDIA_BTN_DOWN=1u<<1,
    MZ_MEDIA_BTN_LEFT=1u<<2,
    MZ_MEDIA_BTN_RIGHT=1u<<3,
    MZ_MEDIA_BTN_ACCEPT=1u<<4,
    MZ_MEDIA_BTN_CANCEL=1u<<5,
    MZ_MEDIA_BTN_PLAY_PAUSE=1u<<6,
    MZ_MEDIA_BTN_PREV=1u<<7,
    MZ_MEDIA_BTN_NEXT=1u<<8
} MZ_MediaInputBit;
typedef struct {
    u32 abi;
    u32 struct_size;
    u32 digital;  /* Portable actions, not HID VID/PID-specific packets */
    s16 axis_x,axis_y;
    u32 frame;
} MZ_MediaInput;
typedef struct MZ_MediaHostV1 {
    u32 abi;
    u32 struct_size;
    void *(*allocate)(u32 bytes);
    void (*release)(void *pointer);
    u32 (*poll_input)(MZ_MediaInput *out);
    void (*log)(const char *msg);
    /* Audio/video backend hooks must be negotiated and implemented by host:
       not exported as usable features until validated on physical hardware. */
} MZ_MediaHostV1;
typedef struct MZ_MediaModuleV1 {
    u32 abi,struct_size;
    const char *id;
    const char *name;
    u32 capabilities;
    MZ_MediaResult (*initialize)(const MZ_MediaHostV1 *host);
    MZ_MediaResult (*open)(const char *path);
    MZ_MediaResult (*tick)(void);
    MZ_MediaResult (*control)(u32 action);
    void (*close)(void);
    void (*shutdown)(void);
} MZ_MediaModuleV1;
#endif
