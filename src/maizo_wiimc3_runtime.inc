/* WiiMC-SSLC MPlayer/FFmpeg runtime -- synchronous native MAIZO module.
 * No process restart and no standalone DOL. Original codecs own video/audio.
 * The MPlayer thread is explicitly terminated before returning to the GUI.
 */
extern int MZMC_FatBridgeInstall(int usb);
extern void MZMC_FatBridgeUninstall(int usb);
extern volatile int mzmc_mplayer_failure;
extern int wii_error;
extern int MZMC_GXTexturesReady(void);
extern bool MZMC_AudioReady(void);

static lwp_t mzmc_player_thread=LWP_THREAD_NULL;
static void *mzmc_player_stack=NULL,*mzmc_cache_stack=NULL;
static volatile int mzmc_player_finished=1;
static int mzmc_video_mem=0,mzmc_other_mem=0,mzmc_bridge_device=-1;
static int mzmc_saved_callbacks=0;
static void (*mzmc_prev_gx_callback)(void)=NULL;
static void (*mzmc_prev_vi_callback)(u32)=NULL;
static int mzmc_playback_active=0;
/* Retain the last error for the GUI after module->close(). */
static int mzmc_last_os_errno=0;
static char mzmc_last_path[320]={0};

static void MZMC_DrawDone(void)
{
    need_wait=false;
    flip_pending=true;
}
static void MZMC_VIRetrace(u32 count)
{
    (void)count;
    if(!flip_pending)return;
    VIDEO_SetNextFramebuffer(xfb[whichfb]);
    VIDEO_Flush();
    whichfb^=1;
    flip_pending=false;
}
static void *MZMC_PlayerWorker(void *arg)
{
    (void)arg;
    mplayer_main();
    mzmc_player_finished=1;
    return NULL;
}
static void MZMC_RestoreGraphics(void)
{
    if(mzmc_saved_callbacks){
        VIDEO_SetPostRetraceCallback(mzmc_prev_vi_callback);
        GX_SetDrawDoneCallback(mzmc_prev_gx_callback);
        mzmc_saved_callbacks=0;
    }
    VIDEO_SetNextFramebuffer(xfb[fb]);
    VIDEO_Flush();
    GRRLIB_2dMode();
}
static void MZMC_StopRuntime(void)
{
    unsigned n;
    void *retval=NULL;
    mzmc_exit_requested=1;
    controlledbygui=2;
    if(mzmc_player_thread!=LWP_THREAD_NULL){
        for(n=0;n<1000 && !mzmc_player_finished;n++)usleep(10000);
        /* No LWP_CancelThread in libogc; never kill a worker while it owns
         * GX or MPlayer memory. Ask cache to unwind before joining. */
        if(!mzmc_player_finished){
            stop_cache_thread=1;
            ResumeCacheThread();
            while(!mzmc_player_finished)usleep(10000);
        }
        LWP_JoinThread(mzmc_player_thread,&retval);
        mzmc_player_thread=LWP_THREAD_NULL;
    }
    if(mzmc_cache_thread!=LWP_THREAD_NULL){
        stop_cache_thread=1;
        ResumeCacheThread();
        /* The patched original cache loop now exits cooperatively. */
        LWP_JoinThread(mzmc_cache_thread,&retval);
        mzmc_cache_thread=LWP_THREAD_NULL;
    }
    AUDIO_StopDMA();
    AUDIO_RegisterDMACallback(NULL);
    MZMC_RestoreGraphics();
    /* Free all WiiMC MEM2 areas in reverse arena-allocation order. */
    if(mzmc_other_mem){RemoveMem2Area(MEM2_OTHER);mzmc_other_mem=0;}
    if(mzmc_video_mem){RemoveMem2Area(MEM2_VIDEO);mzmc_video_mem=0;}
    if(mzmc_cache_stack){free(mzmc_cache_stack);mzmc_cache_stack=NULL;}
    if(mzmc_player_stack){free(mzmc_player_stack);mzmc_player_stack=NULL;}
    if(mzmc_bridge_device>=0){
        MZMC_FatBridgeUninstall(mzmc_bridge_device);
        mzmc_bridge_device=-1;
    }
    mzmc_playback_active=0;
    mzmc_at_idle=0;
}
static MZ_MediaResult MZMC_ModuleInit(const MZ_MediaHostV1 *host)
{
    if(!host || host->abi!=MZ_MEDIA_ABI_VERSION ||
       host->struct_size<sizeof(*host) || !host->poll_input)
        return MZ_MEDIA_BAD_STATE;
    if(mzmc_playback_active)return MZ_MEDIA_BAD_STATE;
    MZMC_LoadPlaybackPrefs();
    return MZ_MEDIA_OK;
}
static MZ_MediaResult MZMC_ModuleOpen(const char *path)
{
    FILE *check=NULL;
    char bridge_path[320];
    const char *colon;
    unsigned char signature[32];
    int usb,n,started=0,stopped=0,volume_applied=0;
    int path_length;
    MZ_MediaResult result=MZ_MEDIA_OK;
    mzmc_last_os_errno=0;
    mzmc_last_path[0]=0;
    /* Previous playback may have set cancellation. Reset before I/O probe. */
    mzmc_exit_requested=0;
    if(!path)return MZ_MEDIA_FILE_FAILED;
    if(!strncmp(path,"usb:",4))usb=1;
    else if(!strncmp(path,"sd:",3))usb=0;
    else return MZ_MEDIA_FILE_FAILED;
    /* FatFs (Nintendont's live USB/SD driver) is already mounted.
     * Register a newlib read-only device over that existing filesystem,
     * not libfat's unrelated USB hardware driver. */
    mzmc_bridge_device=-1;
    colon=strchr(path,':');
    path_length=snprintf(bridge_path,sizeof(bridge_path),"%s%s",
                         usb?"mzusb":"mzsd",colon);
    if(path_length<0 || path_length>=(int)sizeof(bridge_path))
        return MZ_MEDIA_FILE_FAILED;
    snprintf(mzmc_last_path,sizeof(mzmc_last_path),"%s",bridge_path);
    if(!MZMC_FatBridgeInstall(usb)){
        mzmc_last_os_errno=errno;
        return MZ_MEDIA_BRIDGE_FAILED;
    }
    mzmc_bridge_device=usb;
    /* Use exactly the original MPlayer's newlib path for read/seek probing. */
    check=fopen(bridge_path,"rb");
    if(!check){
        mzmc_last_os_errno=errno;
        return MZ_MEDIA_FILE_FAILED;
    }
    if(fread(signature,1,sizeof(signature),check)==0 && ferror(check)){
        mzmc_last_os_errno=errno;
        fclose(check);
        return MZ_MEDIA_FILE_FAILED;
    }
    if(fseek(check,0,SEEK_SET)!=0){
        mzmc_last_os_errno=errno;
        fclose(check);
        return MZ_MEDIA_FILE_FAILED;
    }
    fclose(check);
    /* Original SSLC backend requires allocated Y/U/V textures in MEM2. */
    if(!AddMem2Area(4*1024*1024,MEM2_VIDEO))
        return MZ_MEDIA_NO_MEMORY;
    mzmc_video_mem=1;
    if(!AddMem2Area(5*1024*1024,MEM2_OTHER))
        return MZ_MEDIA_NO_MEMORY;
    mzmc_other_mem=1;
    GX_AllocTextureMemory();
    if(!MZMC_GXTexturesReady())return MZ_MEDIA_NO_MEMORY;

    mzmc_player_stack=memalign(32,512*1024);
    mzmc_cache_stack=memalign(32,16*1024);
    if(!mzmc_player_stack || !mzmc_cache_stack)
        return MZ_MEDIA_NO_MEMORY;
    memset(mzmc_player_stack,0,512*1024);
    memset(mzmc_cache_stack,0,16*1024);

    vmode=rmode;
    whichfb=fb;
    flip_pending=false;need_wait=false;
    mzmc_prev_gx_callback=GX_SetDrawDoneCallback(MZMC_DrawDone);
    mzmc_prev_vi_callback=VIDEO_SetPostRetraceCallback(MZMC_VIRetrace);
    mzmc_saved_callbacks=1;
    AUDIO_Init(NULL);
    AUDIO_StopDMA();
    mzmc_exit_requested=0;
    mzmc_at_idle=0;
    mzmc_player_finished=0;
    mzmc_mplayer_failure=0;
    mzmc_playback_active=1;
    if(LWP_CreateThread(&mzmc_cache_thread,mplayercachethread,NULL,
        mzmc_cache_stack,16*1024,70)!=0)
        return MZ_MEDIA_BAD_STATE;
    if(LWP_CreateThread(&mzmc_player_thread,MZMC_PlayerWorker,NULL,
        mzmc_player_stack,512*1024,68)!=0)
        return MZ_MEDIA_BAD_STATE;
    for(n=0;n<1000 && !mzmc_at_idle && !mzmc_player_finished;n++)
        usleep(10000);
    if(!mzmc_at_idle)return MZ_MEDIA_BAD_STATE;
    /* This is the ORIGINAL WiiMC's MPlayer control API. */
    wiiLoadFile(bridge_path,NULL);

    for(n=0;;n++){
        MZ_MediaInput input;
        u32 keys=0;
        VIDEO_WaitVSync();
        FPAD_Update();
        if(Shutdown) {stopped=1;break;}
        memset(&input,0,sizeof(input));
        input.abi=MZ_MEDIA_ABI_VERSION;
        input.struct_size=sizeof(input);
        keys=MZ12_PollInput(&input);
        if(keys&MZ_MEDIA_BTN_CANCEL){stopped=1;break;}
        if(keys&MZ_MEDIA_BTN_PLAY_PAUSE)wiiPause();
        if(keys&MZ_MEDIA_BTN_NEXT)wiiFastForward();
        if(keys&MZ_MEDIA_BTN_PREV)wiiRewind();
        if(mzmc_mplayer_failure==1){
            result=MZ_MEDIA_OPEN_STREAM_FAILED;break;
        }
        if(mzmc_mplayer_failure==2){
            result=MZ_MEDIA_DEMUXER_FAILED;break;
        }
        if(wii_error){
            result=MZ_MEDIA_VIDEO_LIMIT;break;
        }
        if(wiiIsPlaying())started=1;
        if(started && !volume_applied && MZMC_AudioReady()){
            wiiSetVolume(mzmc_volume);
            if(mzmc_norm==1)wiiSetVolNorm1();
            else if(mzmc_norm==2)wiiSetVolNorm2();
            volume_applied=1;
        }
        if(started&&!wiiIsPlaying())break;
        if(mzmc_player_finished){result=MZ_MEDIA_PLAYER_EXITED;break;}
        /* Stop failing tracks without leaving the user on a blank screen. */
        if(!started && n>600){result=MZ_MEDIA_PLAYER_TIMEOUT;break;}
    }
    if(stopped || started)controlledbygui=2;
    return result;
}
static MZ_MediaResult MZMC_ModuleTick(void){return MZ_MEDIA_OK;}
static MZ_MediaResult MZMC_ModuleControl(u32 action)
{
    if(action&MZ_MEDIA_BTN_PLAY_PAUSE){wiiPause();return MZ_MEDIA_OK;}
    if(action&MZ_MEDIA_BTN_CANCEL){controlledbygui=2;return MZ_MEDIA_OK;}
    return MZ_MEDIA_UNSUPPORTED;
}
static void MZMC_ModuleClose(void){MZMC_StopRuntime();}
static void MZMC_ModuleShutdown(void){MZMC_StopRuntime();}
static const MZ_MediaModuleV1 mzmc_wiimc3_module={
    MZ_MEDIA_ABI_VERSION,sizeof(MZ_MediaModuleV1),
    "wiimc-sslc-3.0-mplayer","WiiMC-SSLC 3.0 original MPlayer/FFmpeg",
    MZ_MEDIA_VIDEO|MZ_MEDIA_AUDIO|MZ_MEDIA_INPUT,
    MZMC_ModuleInit,MZMC_ModuleOpen,MZMC_ModuleTick,
    MZMC_ModuleControl,MZMC_ModuleClose,MZMC_ModuleShutdown
};
