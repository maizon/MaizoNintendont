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

/* Mutable player preferences. The MAIZO settings page persists these to
 * a bounded, versioned FatFs record; no WiiMC XML tree is required. */
static int mzmc_volume=50,mzmc_cache_fill=30,mzmc_skip_back=10,mzmc_skip_fwd=30;
static int mzmc_zoom_h=100,mzmc_zoom_v=100,mzmc_shift_x=0,mzmc_shift_y=0;
static int mzmc_full=0,mzmc_norm=0,mzmc_prefs_loaded=0;
extern void wiiSetCacheFill(int);
extern void wiiSetOnlineCacheFill(int);
extern void wiiSetAutoResume(int);
extern void wiiSetSeekForward(int);
extern void wiiSetSeekBackward(int);
extern void wiiSetVolume(int);
extern void wiiSetVolNorm0(void);
extern void wiiSetVolNorm1(void);
extern void wiiSetVolNorm2(void);
extern void wiiSetFullScreen(void);
extern void wiiSetScreenNorm(void);
extern void GX_SetScreenPos(int,int,float,float);

/* Original WiiMC MPlayer configuration applied on its worker thread. */

/* Stable 16-byte settings format; reject partial or invalid FAT writes. */
static void MZMC_LoadPlaybackPrefs(void)
{
    FIL f;UINT read=0;u8 b[16],sum=0;char path[180];int i;
    if(mzmc_prefs_loaded)return;
    mzmc_prefs_loaded=1;
    MZ5_Path(path,sizeof(path),"wiimc3-media.bin");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    if(f_size(&f)!=sizeof(b) ||
       f_read(&f,b,sizeof(b),&read)!=FR_OK || read!=sizeof(b)){
        f_close(&f);return;
    }
    f_close(&f);
    for(i=0;i<15;i++)sum^=b[i];
    if(memcmp(b,"M3S1",4) || b[4]!=1 || b[15]!=(u8)(sum^0xA5))
        return;
    if(b[5]>100 || b[6]<50 || b[6]>150 ||
       b[7]<50 || b[7]>150 || b[8]<14 || b[8]>114 ||
       b[9]<14 || b[9]>114 || b[10]<10 || b[10]>90 ||
       b[11]<1 || b[11]>60 || b[12]<1 || b[12]>90 ||
       b[13]>1 || b[14]>2)return;
    mzmc_volume=b[5];mzmc_zoom_h=b[6];mzmc_zoom_v=b[7];
    mzmc_shift_x=b[8]-64;mzmc_shift_y=b[9]-64;
    mzmc_cache_fill=b[10];mzmc_skip_back=b[11];
    mzmc_skip_fwd=b[12];mzmc_full=b[13];mzmc_norm=b[14];
}
static int MZMC_SavePlaybackPrefs(void)
{
    FIL f;UINT written=0;u8 b[16],sum=0;char path[180];int i;
    memcpy(b,"M3S1",4);
    b[4]=1;b[5]=mzmc_volume;b[6]=mzmc_zoom_h;b[7]=mzmc_zoom_v;
    b[8]=mzmc_shift_x+64;b[9]=mzmc_shift_y+64;
    b[10]=mzmc_cache_fill;b[11]=mzmc_skip_back;b[12]=mzmc_skip_fwd;
    b[13]=mzmc_full;b[14]=mzmc_norm;
    for(i=0;i<15;i++)sum^=b[i];
    b[15]=sum^0xA5;
    MZ5_Dir();
    MZ5_Path(path,sizeof(path),"wiimc3-media.bin");
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return 0;
    if(f_write(&f,b,sizeof(b),&written)!=FR_OK){
        f_close(&f);return 0;
    }
    f_close(&f);
    return written==sizeof(b);
}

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
void SetMPlayerSettings(void)
{
    wiiSetCacheFill(mzmc_cache_fill);
    wiiSetOnlineCacheFill(20);
    wiiSetAutoResume(0); /* MAIZO does not manage WiiMC restore-point files. */
    wiiSetSeekForward(mzmc_skip_fwd);
    wiiSetSeekBackward(mzmc_skip_back);
    if(mzmc_full)wiiSetFullScreen();
    else wiiSetScreenNorm();
    GX_SetScreenPos(mzmc_shift_x,mzmc_shift_y,
        mzmc_zoom_h/100.0f,mzmc_zoom_v/100.0f);
}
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
