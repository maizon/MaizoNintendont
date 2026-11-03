/* Maizo in-process media runtime v1: real ABI + a registered PNG renderer.
 * Decoder backends must remain in this process. An external .dol is NOT
 * an acceptable media module. WiiMC codec port is not yet available.
 */
#include "maizo_media_abi_v1.h"
static u32 mz12_input_frame=0;
/* FPAD already merges Wii U pad, Wii/Classic, GC and recognized Nintendont
 * USB HID reports. No claim is made for unrecognized USB receivers. */
static u32 MZ12_PollInput(MZ_MediaInput *out)
{
    u32 keys=0;
    if(!out || out->abi!=MZ_MEDIA_ABI_VERSION ||
       out->struct_size<sizeof(*out))return 0;
    if(FPAD_Up(true))keys|=MZ_MEDIA_BTN_UP;
    if(FPAD_Down(true))keys|=MZ_MEDIA_BTN_DOWN;
    if(FPAD_Left(true))keys|=MZ_MEDIA_BTN_LEFT;
    if(FPAD_Right(true))keys|=MZ_MEDIA_BTN_RIGHT;
    if(FPAD_OK(true))keys|=MZ_MEDIA_BTN_ACCEPT;
    if(FPAD_Cancel(true))keys|=MZ_MEDIA_BTN_CANCEL;
    if(FPAD_Start(true))keys|=MZ_MEDIA_BTN_PLAY_PAUSE;
    if(FPAD_X(true))keys|=MZ_MEDIA_BTN_PREV;
    if(FPAD_Y(true))keys|=MZ_MEDIA_BTN_NEXT;
    out->digital=keys;
    out->axis_x=0;out->axis_y=0;
    out->frame=++mz12_input_frame;
    return keys;
}
static MZ_MediaResult MZ12_PngInit(const MZ_MediaHostV1 *host)
{
    if(!host || host->abi!=MZ_MEDIA_ABI_VERSION ||
       host->struct_size<sizeof(*host))return MZ_MEDIA_BAD_STATE;
    return MZ_MEDIA_OK;
}
static MZ_MediaResult MZ12_PngOpen(const char *path)
{
    const char *dot;
    if(!path)return MZ_MEDIA_IO;
    dot=strrchr(path,'.');
    if(!dot||strcasecmp(dot,".png"))return MZ_MEDIA_UNSUPPORTED;
    /* Existing bounded native GX renderer; it reads selected media name. */
    MZ11_ShowPhoto();
    return MZ_MEDIA_OK;
}
static MZ_MediaResult MZ12_PngTick(void){return MZ_MEDIA_OK;}
static MZ_MediaResult MZ12_PngControl(u32 action)
{
    (void)action;
    return MZ_MEDIA_UNSUPPORTED;
}
static void MZ12_PngClose(void){}
static void MZ12_PngShutdown(void){}
static const MZ_MediaModuleV1 mz12_photo_module={
    MZ_MEDIA_ABI_VERSION,sizeof(MZ_MediaModuleV1),
    "maizo-photo-png","Fotos PNG nativas",MZ_MEDIA_IMAGE|MZ_MEDIA_INPUT,
    MZ12_PngInit,MZ12_PngOpen,MZ12_PngTick,
    MZ12_PngControl,MZ12_PngClose,MZ12_PngShutdown
};
static const MZ_MediaHostV1 mz12_host={
    MZ_MEDIA_ABI_VERSION,sizeof(MZ_MediaHostV1),
    NULL,NULL,MZ12_PollInput,NULL
};
static const MZ_MediaModuleV1 *MZ12_GetMediaModule(int category)
{
    /* The WiiMC decoder is not yet ported to the Maizo GX runtime. */
    return category==2?&mz12_photo_module:NULL;
}
static void MZ12_RunSelectedMedia(int category)
{
    const MZ_MediaModuleV1 *module=MZ12_GetMediaModule(category);
    char path[320];
    MZ_MediaResult result;
    if(!module){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "Motor WiiMC nativo indisponivel (sem abrir outro .dol).");
        return;
    }
    if(strlen(mz11_media_path)+
       strlen(mz11_media_names[mz11_media_pos])+2>=sizeof(path)){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "Nome de arquivo excede o limite.");
        return;
    }
    snprintf(path,sizeof(path),"%s/%s",mz11_media_path,
             mz11_media_names[mz11_media_pos]);
    result=module->initialize(&mz12_host);
    if(result==MZ_MEDIA_OK)result=module->open(path);
    module->close();
    module->shutdown();
    if(result!=MZ_MEDIA_OK){
        /* Show an actionable failure stage instead of one misleading -2.
         * This is user-visible only; no successful playback is claimed. */
        const char *reason="erro desconhecido";
        if(result==MZ_MEDIA_MOUNT_FAILED)reason="libfat legado";
        else if(result==MZ_MEDIA_BRIDGE_FAILED)reason="ponte FatFs indisponivel";
        else if(result==MZ_MEDIA_FILE_FAILED || result==MZ_MEDIA_IO)
            reason="leitura via FatFs falhou";
        else if(result==MZ_MEDIA_NO_MEMORY)reason="memoria insuficiente";
        else if(result==MZ_MEDIA_BAD_STATE)reason="MPlayer nao iniciou";
        else if(result==MZ_MEDIA_PLAYER_EXITED)reason="MPlayer encerrou";
        else if(result==MZ_MEDIA_PLAYER_TIMEOUT)reason="MPlayer nao iniciou video";
        else if(result==MZ_MEDIA_OPEN_STREAM_FAILED)
            reason="MPlayer nao abriu fluxo de arquivo";
        else if(result==MZ_MEDIA_DEMUXER_FAILED)
            reason="MPlayer nao reconheceu container";
        else if(result==MZ_MEDIA_VIDEO_LIMIT)
            reason="video excede limite de resolucao";
        else if(result==MZ_MEDIA_UNSUPPORTED)reason="formato nao suportado";
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "WiiMC %d: %s (OS %d)",(int)result,reason,
            mzmc_last_os_errno);
    }
}
