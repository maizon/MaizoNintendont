/* MAIZO native WiiMC-SSLC 3.0 host: original MPlayer/FFmpeg decoding.
 * All playback happens inside the existing PPC process. No second DOL.
 * WiiMC source: v3.0.0-2024 / 9e4237c3e9f61c919ecbda88a77c33dcc43b5112.
 * GPLv3 WiiMC and original MPlayer licenses apply.
 */
#include <ogc/lwp.h>
#include <ogc/video.h>
#include <ogc/gx.h>
#include <malloc.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "mem2_manager.h"

/* Old WiiMC static archives were built for an earlier newlib. */
extern const char _ctype_[];
char *__ctype_ptr__ = (char *)_ctype_;

bool use32kHz=false;
bool useDumbRP=true;
int sync_interlace=0;
int embedded_pic=0;
int getMESS=0,getWeird=0,waitReload=0,cntReconnect=0;
unsigned char *font_mem=NULL,*mono_mem=NULL;
unsigned font_mem_size=0,mono_mem_size=0;
int have_mono=0,subtitleFontFound=0;
volatile int mzmc_progress_done=0,mzmc_progress_total=0;
static lwp_t mzmc_cache_thread=LWP_THREAD_NULL;

/* MPlayer-SSLC public controls and worker entry points. */
extern int mplayer_main(void);
extern void *mplayercachethread(void *);
extern void wiiLoadFile(char *,char *);
extern void wiiPause(void);
extern void wiiFastForward(void);
extern void wiiRewind(void);
extern bool wiiIsPlaying(void);
extern volatile int mzmc_at_idle,mzmc_exit_requested;
extern int controlledbygui;
extern void GX_AllocTextureMemory(void);
extern int stop_cache_thread;

void SuspendCacheThread(void)
{
    if(mzmc_cache_thread!=LWP_THREAD_NULL)
        LWP_SuspendThread(mzmc_cache_thread);
}
void ResumeCacheThread(void)
{
    if(mzmc_cache_thread!=LWP_THREAD_NULL)
        LWP_ResumeThread(mzmc_cache_thread);
}
bool CacheThreadSuspended(void)
{
    return mzmc_cache_thread!=LWP_THREAD_NULL &&
           LWP_ThreadIsSuspended(mzmc_cache_thread);
}
/* WiiMC GUI callbacks adapted for MAIZO: MAIZO draws no GX commands
 * while MPlayer owns the GX pipeline. Input is polled on the GUI thread. */
void ShutdownGui(void){}
void SetMPlayerSettings(void){}
bool FindNextFile(bool load){(void)load;return false;}
void SetLastDVDMotorTime(void){}
bool StartDVDMotor(void){return false;}
bool WakeupUSB(void){return true;}
/* SMB reconnect is excluded: MAIZO currently opens only local FAT media. */
void CheckMplayerNetwork(void){}

void SetMplTiled(void){}
void SetMplTiledOff(void){}
void SetInterlace(void){}
void SetInterlaceOff(void){}
void TakeScreenshot(void){}
bool DisableVideoImg(void){return true;}
int DrawMPlayerGui(void){return 0;}
volatile int mzmc_buffering=0;
void SetBufferingStatus(int state){mzmc_buffering=state;}
void ShowProgress(const char *msg,int done,int total)
{
    (void)msg;mzmc_progress_done=done;mzmc_progress_total=total;
}
GXRModeObj *vmode=NULL;
bool need_wait=false,flip_pending=false,point_on=false,safe_gc=false;
unsigned char whichfb=0;
