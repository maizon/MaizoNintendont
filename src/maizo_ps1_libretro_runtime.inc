/* MAIZO / PCSX-ReARMed libretro frontend, based on WiiSX 4.2.2 source.
 * The PS1 core is linked into this boot.dol as a PowerPC static archive.
 * No secondary DOL is started. EXPERIMENTAL: Wii hardware testing pending.
 */
#include "libretro.h"
#include <ogc/audio.h>
#include <ogc/lwp.h>
#include <malloc.h>
#include <stdint.h>

#define MZPS1_DMA_FRAMES 1024
#define MZPS1_DMA_SLOTS 8
#define MZPS1_VIDEO_LIMIT_W 720
#define MZPS1_VIDEO_LIMIT_H 576

extern int MZMC_FatBridgeInstall(int usb);
extern void MZMC_FatBridgeUninstall(int usb);
extern volatile int mzmc_exit_requested;

static volatile int mzps1_stop_requested=0;
static volatile unsigned int mzps1_dma_produced=0,mzps1_dma_consumed=0;
static unsigned int mzps1_dma_fill=0;
static s16 mzps1_dma_ring[MZPS1_DMA_SLOTS][MZPS1_DMA_FRAMES*2]
    ATTRIBUTE_ALIGN(32);
static s16 mzps1_dma_silence[MZPS1_DMA_FRAMES*2] ATTRIBUTE_ALIGN(32);
static unsigned int mzps1_src_rate=44100,mzps1_phase=0;
static int mzps1_audio_active=0;
static AIDCallback mzps1_prior_dma_callback=NULL;
static u32 mzps1_prior_dma_addr=0,mzps1_prior_dma_len=0;
static u32 mzps1_prior_sample_rate=AI_SAMPLERATE_48KHZ;
static int mzps1_prior_dma_enabled=0;
/* Persisted PS1 options: versioned sixteen-byte record on the selected
 * loader device. These are passed through original PCSX-ReARMed libretro
 * core options, not private undocumented WiiSX globals.
 */
static u8 mzps1_prefs[16]={'P','1','M','1',1,0,1,0,1,0,1,1,0,1,1,0};
static int mzps1_prefs_loaded=0;
static void MZPS1_PrefsLoad(void)
{
    FIL file;UINT bytes=0;u8 record[16];u8 sum=0;int i;
    char path[192];
    if(mzps1_prefs_loaded)return;
    mzps1_prefs_loaded=1;
    MZ5_Path(path,sizeof(path),"ps1.cfg");
    if(f_open_char(&file,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    if(f_size(&file)==16 &&
       f_read(&file,record,16,&bytes)==FR_OK&&bytes==16){
        for(i=0;i<15;i++)sum^=record[i];
        if(!memcmp(record,"P1M1",4)&&record[4]==1 &&
           record[15]==(u8)(sum^0x5Au) &&
           record[5]<=1&&record[6]<=1&&record[7]<=2&&
           record[8]<=1&&record[9]<=1&&record[10]<=1&&
           record[11]<=3&&record[12]<=3&&record[13]<=1&&record[14]<=1)
            memcpy(mzps1_prefs,record,16);
    }
    f_close(&file);
}
static int MZPS1_PrefsSave(void)
{
    FIL file;UINT bytes=0;FRESULT result;u8 sum=0;int i;
    char path[192];
    MZ5_Dir();
    MZ5_Path(path,sizeof(path),"ps1.cfg");
    for(i=0;i<15;i++)sum^=mzps1_prefs[i];
    mzps1_prefs[15]=(u8)(sum^0x5Au);
    result=f_open_char(&file,path,FA_WRITE|FA_CREATE_ALWAYS);
    if(result!=FR_OK)return 0;
    result=f_write(&file,mzps1_prefs,16,&bytes);
    if(result==FR_OK&&bytes==16)result=f_sync(&file);
    f_close(&file);
    return result==FR_OK&&bytes==16;
}

static GRRLIB_texImg *mzps1_texture=NULL;
static unsigned int mzps1_width=0,mzps1_height=0;
static unsigned int mzps1_frames_received=0;
static enum retro_pixel_format mzps1_pixel_format=RETRO_PIXEL_FORMAT_0RGB1555;
static char mzps1_system_dir[320]={0},mzps1_save_dir[320]={0};
/* The upstream WiiSX 4.2.2 PCSX-ReARMed libretro exports disc
 * callbacks for M3U playlists / multi-disc games. Preserve them only
 * while the core is loaded, and request changes through its own API. */
static struct retro_disk_control_callback mzps1_discs;
static int mzps1_discs_ready=0;
static int MZPS1_SwapDisc(void)
{
    unsigned int count,current,next;
    if(!mzps1_discs_ready || !mzps1_discs.get_num_images ||
       !mzps1_discs.get_image_index || !mzps1_discs.set_image_index ||
       !mzps1_discs.set_eject_state)
        return -1;
    count=mzps1_discs.get_num_images();
    if(count<2)return -2;
    current=mzps1_discs.get_image_index();
    next=(current+1u)%count;
    if(!mzps1_discs.set_eject_state(true))return -3;
    if(!mzps1_discs.set_image_index(next)){
        mzps1_discs.set_eject_state(false);
        return -4;
    }
    if(!mzps1_discs.set_eject_state(false))return -5;
    return (int)(next+1u);
}


static void MZPS1_AudioISR(void)
{
    unsigned int idx;
    if(mzps1_dma_consumed<mzps1_dma_produced){
        idx=mzps1_dma_consumed%MZPS1_DMA_SLOTS;
        AUDIO_InitDMA((u32)mzps1_dma_ring[idx],
                      sizeof(mzps1_dma_ring[0]));
        mzps1_dma_consumed++;
    }else{
        AUDIO_InitDMA((u32)mzps1_dma_silence,
                      sizeof(mzps1_dma_silence));
    }
}
static void MZPS1_AudioBegin(void)
{
    mzps1_dma_fill=0;
    mzps1_dma_produced=mzps1_dma_consumed=0;
    mzps1_phase=0;
    memset(mzps1_dma_ring,0,sizeof(mzps1_dma_ring));
    memset(mzps1_dma_silence,0,sizeof(mzps1_dma_silence));
    DCFlushRange(mzps1_dma_silence,sizeof(mzps1_dma_silence));
    /* The loader may have installed audio for menus/media. Preserve it. */
    mzps1_prior_dma_addr=AUDIO_GetDMAStartAddr();
    mzps1_prior_dma_len=AUDIO_GetDMALength();
    mzps1_prior_sample_rate=AUDIO_GetDSPSampleRate();
    mzps1_prior_dma_enabled=AUDIO_GetDMAEnableFlag()!=0;
    AUDIO_StopDMA();
    mzps1_prior_dma_callback=AUDIO_RegisterDMACallback(MZPS1_AudioISR);
    AUDIO_SetDSPSampleRate(AI_SAMPLERATE_48KHZ);
    mzps1_audio_active=1;
    MZPS1_AudioISR();
    AUDIO_StartDMA();
}
static void MZPS1_AudioEnd(void)
{
    if(!mzps1_audio_active)return;
    AUDIO_StopDMA();
    AUDIO_RegisterDMACallback(mzps1_prior_dma_callback);
    AUDIO_SetDSPSampleRate((u8)mzps1_prior_sample_rate);
    /* Restore prior buffer only if valid and previously running. */
    if(mzps1_prior_dma_enabled&&mzps1_prior_dma_addr&&
       mzps1_prior_dma_len>=32&&!(mzps1_prior_dma_len&31)){
        AUDIO_InitDMA(mzps1_prior_dma_addr,mzps1_prior_dma_len);
        AUDIO_StartDMA();
    }
    mzps1_prior_dma_callback=NULL;
    mzps1_audio_active=0;
    mzps1_dma_fill=0;
}
static void MZPS1_AudioPush(s16 left,s16 right)
{
    unsigned int idx=mzps1_dma_produced%MZPS1_DMA_SLOTS;
    /* Drop a complete buffer rather than corrupting an in-flight DMA slot. */
    if(mzps1_dma_produced-mzps1_dma_consumed>=MZPS1_DMA_SLOTS-1)return;
    mzps1_dma_ring[idx][mzps1_dma_fill*2]=left;
    mzps1_dma_ring[idx][mzps1_dma_fill*2+1]=right;
    mzps1_dma_fill++;
    if(mzps1_dma_fill>=MZPS1_DMA_FRAMES){
        DCFlushRange(mzps1_dma_ring[idx],sizeof(mzps1_dma_ring[idx]));
        mzps1_dma_fill=0;
        mzps1_dma_produced++;
    }
}
static void MZPS1_AudioSample(int16_t left,int16_t right)
{
    mzps1_phase+=48000;
    while(mzps1_phase>=mzps1_src_rate){
        mzps1_phase-=mzps1_src_rate;
        MZPS1_AudioPush(left,right);
    }
}
static size_t MZPS1_AudioBatch(const int16_t *samples,size_t count)
{
    size_t i;
    if(!samples)return 0;
    for(i=0;i<count;i++)
        MZPS1_AudioSample(samples[i*2],samples[i*2+1]);
    return count;
}
static void MZPS1_VideoRefresh(const void *data,
                              unsigned int width,unsigned int height,size_t pitch)
{
    unsigned int x,y,texw,bpp;
    u8 *pixels;
    if(!data || width==0 || height==0 ||
       width>MZPS1_VIDEO_LIMIT_W || height>MZPS1_VIDEO_LIMIT_H)
        return;
    bpp=mzps1_pixel_format==RETRO_PIXEL_FORMAT_XRGB8888?4:2;
    if(pitch<(size_t)width*bpp)return;
    texw=(width+3u)&~3u;
    if(!mzps1_texture || mzps1_texture->w!=texw ||
       mzps1_texture->h!=((height+3u)&~3u)){
        if(mzps1_texture)GRRLIB_FreeTexture(mzps1_texture);
        mzps1_texture=GRRLIB_CreateEmptyTexture(
             texw,(height+3u)&~3u);
        if(!mzps1_texture || !mzps1_texture->data){
            if(mzps1_texture)GRRLIB_FreeTexture(mzps1_texture);
            mzps1_texture=NULL;return;
        }
    }
    pixels=(u8*)mzps1_texture->data;
    memset(pixels,0,texw*mzps1_texture->h*4u);
    for(y=0;y<height;y++){
        const u8 *row=(const u8*)data+y*pitch;
        for(x=0;x<width;x++){
            unsigned int block,part,red,green,blue;
            if(bpp==4){
                u32 pix;
                memcpy(&pix,row+x*4u,4);
                red=(pix>>16)&255u;
                green=(pix>>8)&255u;
                blue=pix&255u;
            }else{
                u16 pix;
                memcpy(&pix,row+x*2u,2);
                if(mzps1_pixel_format==RETRO_PIXEL_FORMAT_RGB565){
                    red=((pix>>11)&31u)*255u/31u;
                    green=((pix>>5)&63u)*255u/63u;
                    blue=(pix&31u)*255u/31u;
                }else{
                    red=((pix>>10)&31u)*255u/31u;
                    green=((pix>>5)&31u)*255u/31u;
                    blue=(pix&31u)*255u/31u;
                }
            }
            block=((y>>2)*(texw>>2)+(x>>2))*64u;
            part=((y&3u)*4u+(x&3u))*2u;
            pixels[block+part]=255u;
            pixels[block+part+1]=red;
            pixels[block+part+32u]=green;
            pixels[block+part+33u]=blue;
        }
    }
    mzps1_width=width;mzps1_height=height;
    mzps1_frames_received++;
    GRRLIB_FlushTex(mzps1_texture);
}
static bool MZPS1_RetroEnvironment(unsigned int cmd,void *data)
{
    switch(cmd){
    case RETRO_ENVIRONMENT_GET_DISK_CONTROL_INTERFACE_VERSION:
        if(!data)return false;
        *(unsigned int*)data=0; /* old ABI: guarantee callback layout */
        return true;
    case RETRO_ENVIRONMENT_SET_DISK_CONTROL_INTERFACE:
        if(!data)return false;
        memcpy(&mzps1_discs,data,sizeof(mzps1_discs));
        mzps1_discs_ready=(mzps1_discs.get_num_images &&
                           mzps1_discs.set_image_index &&
                           mzps1_discs.set_eject_state)?1:0;
        return mzps1_discs_ready!=0;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
        if(!data)return false;
        if(*(const enum retro_pixel_format*)data>RETRO_PIXEL_FORMAT_RGB565)
            return false;
        mzps1_pixel_format=*(enum retro_pixel_format*)data;
        return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
        if(!data)return false;
        *(const char**)data=mzps1_system_dir;
        return true;
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
        if(!data)return false;
        *(const char**)data=mzps1_save_dir;
        return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:
        if(!data)return false;
        *(bool*)data=true;return true;
    case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
        if(!data)return false;
        *(unsigned int*)data=0;return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
        if(!data)return false;
        *(bool*)data=false;return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES:
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
    case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE:
    {
        struct retro_variable *v=(struct retro_variable*)data;
        if(!v||!v->key)return false;
        MZPS1_PrefsLoad();
        if(!strcmp(v->key,"pcsx_rearmed_drc"))
            v->value=mzps1_prefs[6]?"enabled":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_frameskip_type"))
            v->value=mzps1_prefs[9]?"auto":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_region"))
            v->value=mzps1_prefs[7]==1?"NTSC":
                     (mzps1_prefs[7]==2?"PAL":"auto");
        else if(!strcmp(v->key,"pcsx_rearmed_multitap"))
            v->value=mzps1_prefs[12]==1?"port 1":
                     mzps1_prefs[12]==2?"port 2":
                     mzps1_prefs[12]==3?"ports 1 and 2":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_dithering"))
            v->value=mzps1_prefs[8]?"enabled":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_spu_reverb"))
            v->value=mzps1_prefs[10]?"enabled":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_spu_interpolation")){
            static const char *const modes[]={"off","simple","gaussian","cubic"};
            v->value=modes[mzps1_prefs[11]];
        }else if(!strcmp(v->key,"pcsx_rearmed_gpu_unai_lighting"))
            v->value=mzps1_prefs[13]?"enabled":"disabled";
        else if(!strcmp(v->key,"pcsx_rearmed_gpu_unai_blending"))
            v->value=mzps1_prefs[14]?"enabled":"disabled";
        else
            return false;
        return true;
    }
    default:
        return false;
    }
}
/* PADReadGC and Nintendont's HID mapper populate one status per channel at
 * 0x93003100. The old FPAD helper intentionally merges all controllers for
 * the menu; do NOT feed that union into every PS1 player. Preserve a
 * controller-specific snapshot after each single FPAD_Update() scan.
 * The fallback merged state enables Wii Remote / Classic for player 1.
 */
static PADStatus mzps1_pads[4];
static u32 mzps1_merged=0;
static int mzps1_any_pad=0;
static void MZPS1_InputPoll(void)
{
    int i;
    FPAD_Update();
    memcpy(mzps1_pads,(const void*)0x93003100,sizeof(mzps1_pads));
    mzps1_merged=FPAD_MaizoRawButtons();
    mzps1_any_pad=0;
    for(i=0;i<4;i++)
        if(mzps1_pads[i].button)
            mzps1_any_pad=1;
}
static int16_t MZPS1_InputState(unsigned int port,unsigned int device,
                               unsigned int index,unsigned int id)
{
    u32 raw;
    const PADStatus *p;
    int v;
    if(port>=4)return 0;
    p=&mzps1_pads[port];
    if(device==RETRO_DEVICE_ANALOG){
        if(index>1 || id>RETRO_DEVICE_ID_ANALOG_Y)return 0;
        if(index==RETRO_DEVICE_INDEX_ANALOG_LEFT)
            v=id==RETRO_DEVICE_ID_ANALOG_X?p->stickX:-p->stickY;
        else v=id==RETRO_DEVICE_ID_ANALOG_X?p->substickX:-p->substickY;
        return (int16_t)(v*256);
    }
    if(device!=RETRO_DEVICE_JOYPAD || index!=0)return 0;
    raw=p->button;
    /* Wiimote/Classic input is merged by FPAD. Only use it if no local
     * GC/HID channels have button data, or a player-1 remote is active. */
    if(port==0 && !mzps1_any_pad)raw|=mzps1_merged;
    switch(id){
    case RETRO_DEVICE_ID_JOYPAD_UP:
        return ((raw&PAD_BUTTON_UP)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Up(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_DOWN:
        return ((raw&PAD_BUTTON_DOWN)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Down(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_LEFT:
        return ((raw&PAD_BUTTON_LEFT)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Left(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_RIGHT:
        return ((raw&PAD_BUTTON_RIGHT)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Right(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_B:
        return ((raw&PAD_BUTTON_A)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_OK(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_A:
        return ((raw&PAD_BUTTON_B)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Cancel(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_X:
        return ((raw&PAD_BUTTON_Y)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Y(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_Y:
        return ((raw&PAD_BUTTON_X)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_X(true)))?1:0;
    /* Nintendont's generic GC PADStatus has no dedicated L2/R2 buttons.
     * Microntek (0079:0006): SELECT/Z + L or R exposes these buttons
     * without requiring unrecognized HID reports or another USB driver. */
    case RETRO_DEVICE_ID_JOYPAD_L:
        return ((raw&PAD_TRIGGER_L)&&!(raw&PAD_TRIGGER_Z))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_R:
        return ((raw&PAD_TRIGGER_R)&&!(raw&PAD_TRIGGER_Z))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_L2:
        return ((raw&(PAD_TRIGGER_Z|PAD_TRIGGER_L))==
                  (PAD_TRIGGER_Z|PAD_TRIGGER_L))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_R2:
        return ((raw&(PAD_TRIGGER_Z|PAD_TRIGGER_R))==
                  (PAD_TRIGGER_Z|PAD_TRIGGER_R))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_START:
        return ((raw&PAD_BUTTON_START)!=0 ||
            (port==0&&!mzps1_any_pad&&FPAD_Start(true)))?1:0;
    case RETRO_DEVICE_ID_JOYPAD_SELECT:
        return ((raw&PAD_TRIGGER_Z)&&
                !(raw&(PAD_TRIGGER_L|PAD_TRIGGER_R)))?1:0;
    default:return 0;
    }
}
static u32 MZPS1_PathHash(const char *p)
{
    u32 result=2166136261u;
    while(p && *p){result^=(u8)*p++;result*=16777619u;}
    return result;
}
static void MZPS1_FillStoragePaths(const char *path)
{
    const char *volume=!strncmp(path,"usb:",4)?"usb":"sd";
    const char *prefix=!strcmp(volume,"usb")?"mzusb":"mzsd";
    char base[64];
    FIL f;
    const char *const suffixes[]={"/wiisx/bios/SCPH1001.BIN",
                                   "/ps1/bios/SCPH1001.BIN"};
    unsigned int i;
    snprintf(base,sizeof(base),"%s:",volume);
    snprintf(mzps1_save_dir,sizeof(mzps1_save_dir),
             "%s:/ps1/saves",prefix);
    snprintf(mzps1_system_dir,sizeof(mzps1_system_dir),
             "%s:/ps1/bios",prefix);
    for(i=0;i<2;i++){
        char candidate[160];
        snprintf(candidate,sizeof(candidate),"%s%s",base,suffixes[i]);
        if(f_open_char(&f,candidate,FA_READ|FA_OPEN_EXISTING)==FR_OK){
            int correct=f_size(&f)==524288;
            f_close(&f);
            if(correct){
                snprintf(mzps1_system_dir,sizeof(mzps1_system_dir),
                          "%s%s",prefix,i==0?":/wiisx/bios":":/ps1/bios");
                break;
            }
        }
    }
}
static int MZPS1_SaveCard(const char *path,int saving)
{
    const char *volume=!strncmp(path,"usb:",4)?"usb":"sd";
    char top[32],folder[64],filename[128];
    FIL f;FRESULT result;UINT moved=0;size_t size;
    u8 *card=(u8*)retro_get_memory_data(RETRO_MEMORY_SAVE_RAM);
    if(!card)return 0;
    size=retro_get_memory_size(RETRO_MEMORY_SAVE_RAM);
    if(size<8192 || size>524288)return 0;
    snprintf(top,sizeof(top),"%s:/ps1",volume);
    snprintf(folder,sizeof(folder),"%s:/ps1/saves",volume);
    snprintf(filename,sizeof(filename),"%s/%08lX.srm",folder,
        (unsigned long)MZPS1_PathHash(path));
    if(saving){
        f_mkdir_char(top);
        f_mkdir_char(folder);
    }
    result=f_open_char(&f,filename,saving?
                      (FA_WRITE|FA_CREATE_ALWAYS):
                      (FA_READ|FA_OPEN_EXISTING));
    if(result!=FR_OK)return 0;
    if(saving)result=f_write(&f,card,(UINT)size,&moved);
    else if(f_size(&f)==size)result=f_read(&f,card,(UINT)size,&moved);
    else result=FR_INVALID_OBJECT;
    f_close(&f);
    return result==FR_OK&&moved==size;
}
/* Two-slot crash-safe PS1 savestates. Never overwrite the most recent
 * intact slot during saving. FNV-1a checks for incomplete/corrupt writes;
 * compatibility is determined by PCSX-ReARMed's retro_unserialize().
 */
#define MZPS1_STATE_LIMIT (16u*1024u*1024u)
static char mzps1_toast[70]={0};
static int mzps1_toast_frames=0;
static u32 MZPS1_Checksum(const u8 *data,size_t bytes)
{
    u32 hash=2166136261u;
    size_t i;
    for(i=0;i<bytes;i++){hash^=data[i];hash*=16777619u;}
    return hash;
}
static int MZPS1_StatePath(char *output,size_t capacity,
                          const char *game,int slot)
{
    const char *volume=!strncmp(game,"usb:",4)?"usb":"sd";
    int n=snprintf(output,capacity,
        "%s:/ps1/saves/%08lX.state%d",volume,
        (unsigned long)MZPS1_PathHash(game),slot);
    return n>0&&(size_t)n<capacity;
}
static int MZPS1_StateRead(const char *game,int slot,void *data,
                           size_t need,u32 *generation)
{
    FIL f;u8 h[16];UINT got=0;FRESULT r;
    u32 n,g,check;
    char path[180];
    if(!MZPS1_StatePath(path,sizeof(path),game,slot))return 0;
    r=f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING);
    if(r!=FR_OK)return 0;
    r=f_read(&f,h,16,&got);
    if(r!=FR_OK || got!=16 || memcmp(h,"MZST",4) ||
       f_size(&f)!=need+16){
        f_close(&f);return 0;
    }
    memcpy(&g,h+4,4);memcpy(&n,h+8,4);memcpy(&check,h+12,4);
    if(n!=need || g==0){f_close(&f);return 0;}
    if(!data){
        u8 scratch[2048];u32 sum=2166136261u;size_t offset=0;
        while(offset<need){
            UINT n=(UINT)((need-offset)>sizeof(scratch)?
                         sizeof(scratch):(need-offset));
            UINT i;
            got=0;
            r=f_read(&f,scratch,n,&got);
            if(r!=FR_OK||got!=n)break;
            for(i=0;i<n;i++){sum^=scratch[i];sum*=16777619u;}
            offset+=got;
        }
        f_close(&f);
        if(offset!=need||sum!=check)return 0;
        if(generation)*generation=g;
        return 1; /* Never trust a high generation with corrupt contents. */
    }
    {
        size_t offset=0;
        while(offset<need){
            UINT chunk=(UINT)((need-offset)>65536?65536:(need-offset));
            got=0;
            r=f_read(&f,(u8*)data+offset,chunk,&got);
            if(r!=FR_OK||got!=chunk)break;
            offset+=got;
        }
        f_close(&f);
        if(offset!=need || MZPS1_Checksum((const u8*)data,need)!=check)
            return 0;
    }
    if(generation)*generation=g;
    return 1;
}
static int MZPS1_StateSave(const char *game)
{
    size_t size=retro_serialize_size();u8 header[16];
    u32 a=0,b=0,gen;void *buffer;
    UINT written=0;FRESULT r;FIL f;size_t offset;int slot;
    const char *volume=!strncmp(game,"usb:",4)?"usb":"sd";
    char dir[60],path[180];
    if(size<512||size>MZPS1_STATE_LIMIT)return -1;
    buffer=malloc(size);
    if(!buffer)return -2;
    if(!retro_serialize(buffer,size)){free(buffer);return -3;}
    MZPS1_StateRead(game,0,NULL,size,&a);
    MZPS1_StateRead(game,1,NULL,size,&b);
    slot=(a>=b)?1:0;
    gen=(a>=b?a:b)+1;
    if(gen==0)gen=1;
    snprintf(dir,sizeof(dir),"%s:/ps1",volume);
    f_mkdir_char(dir);
    snprintf(dir,sizeof(dir),"%s:/ps1/saves",volume);
    f_mkdir_char(dir);
    if(!MZPS1_StatePath(path,sizeof(path),game,slot)){
        free(buffer);return -4;
    }
    r=f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS);
    if(r!=FR_OK){free(buffer);return -5;}
    memcpy(header,"MZST",4);
    memcpy(header+4,&gen,4);
    {
        u32 length=(u32)size,crc=MZPS1_Checksum((const u8*)buffer,size);
        memcpy(header+8,&length,4);memcpy(header+12,&crc,4);
    }
    r=f_write(&f,header,16,&written);
    offset=0;
    if(r==FR_OK&&written==16){
        while(offset<size){
            UINT count=(UINT)((size-offset)>65536?65536:(size-offset));
            written=0;
            r=f_write(&f,(u8*)buffer+offset,count,&written);
            if(r!=FR_OK||written!=count)break;
            offset+=written;
        }
    }
    if(offset==size&&r==FR_OK)r=f_sync(&f);
    f_close(&f);
    free(buffer);
    return offset==size&&r==FR_OK?0:-6;
}
static int MZPS1_StateLoad(const char *game)
{
    size_t size=retro_serialize_size();
    u32 a=0,b=0;int first;void *buffer;int loaded=0;
    if(size<512||size>MZPS1_STATE_LIMIT)return -1;
    buffer=malloc(size);
    if(!buffer)return -2;
    MZPS1_StateRead(game,0,NULL,size,&a);
    MZPS1_StateRead(game,1,NULL,size,&b);
    first=(b>a)?1:0;
    if(MZPS1_StateRead(game,first,buffer,size,NULL) &&
       retro_unserialize(buffer,size))
        loaded=1;
    else if(MZPS1_StateRead(game,1-first,buffer,size,NULL) &&
            retro_unserialize(buffer,size))
        loaded=1;
    free(buffer);
    return loaded?0:-3;
}
static void MZPS1_CleanupVideo(void)
{
    if(mzps1_texture)GRRLIB_FreeTexture(mzps1_texture);
    mzps1_texture=NULL;mzps1_width=0;mzps1_height=0;
}
static void MZPS1_DrawEmulator(void)
{
    float sc,x,y,sw,sh;
    if(mzps1_texture&&mzps1_width&&mzps1_height){
        sc=640.0f/mzps1_width;
        if(sc>480.0f/mzps1_height)sc=480.0f/mzps1_height;
        sw=mzps1_texture->w*sc;
        sh=mzps1_texture->h*sc;
        x=(640.0f-sw)*0.5f;
        y=(480.0f-sh)*0.5f;
        GRRLIB_DrawImg(x,y,mzps1_texture,0,sc,sc,0xFFFFFFFFu);
    }else{
        MZ5_Frame("PLAYSTATION 1");
        PrintFormat(15,MZ10_SOFT,45,220,
                    "WiiSX: aguardando primeiro quadro...");
    }
    if(mzps1_frames_received<90)
        PrintFormat(12,MZ10_INK,24,29,
          "PS1 nativo  |  START+B pressionados para voltar");
    if(mzps1_toast_frames>0){
        MZ10_Round(30,417,576,31,0x0A263AEA);
        PrintFormat(13,MZ10_INK,43,426,"%.60s",mzps1_toast);
        mzps1_toast_frames--;
    }
    GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();
}
/* Crash-stage breadcrumbs: the Wii DSI handler may reboot before stdout
 * can be collected. Persist only transitions (never per-frame writes).
 * This does not attempt to recover from invalid memory access. */
static void MZPS1_TraceStage(const char *image_path,const char *stage)
{
    const char *volume;
    char filename[80],line[144];
    FIL f;UINT written=0;int n;
    if(!image_path||!stage)return;
    volume=!strncmp(image_path,"usb:",4)?"usb":
           !strncmp(image_path,"sd:",3)?"sd":NULL;
    if(!volume)return;
    snprintf(filename,sizeof(filename),"%s:/ps1/maizo-crash-stage.txt",volume);
    n=snprintf(line,sizeof(line),"PS1 stage=%s game_hash=%08lX\\n",
               stage,(unsigned long)MZPS1_PathHash(image_path));
    if(n<=0||(size_t)n>=sizeof(line))return;
    if(f_open_char(&f,filename,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return;
    if(f_write(&f,line,(UINT)n,&written)==FR_OK&&written==(UINT)n)
        f_sync(&f);
    f_close(&f);
}

static int MZPS1_NativeBootOnWorker(const char *image_path,const char *bios_path)
{
    struct retro_game_info info;
    struct retro_system_av_info av;
    char corepath[400];
    const char *colon;
    int usb,opened=0,initialized=0,frames=0,held=0,result=-1;
    int previous_action=0;
    (void)bios_path;
    if(!image_path||strlen(image_path)>360)return -2;
    if(!strncmp(image_path,"usb:",4))usb=1;
    else if(!strncmp(image_path,"sd:",3))usb=0;
    else return -3;
    colon=strchr(image_path,':');
    if(!colon || snprintf(corepath,sizeof(corepath),"%s%s",
                          usb?"mzusb":"mzsd",colon)>=(int)sizeof(corepath))
        return -4;
    /* libretro needs writable directories during initialization.
     * FatFs already owns the USB volume, so do not remount it. */
    {
        char dir[64];const char *volume=usb?"usb":"sd";
        snprintf(dir,sizeof(dir),"%s:/ps1",volume);
        f_mkdir_char(dir);
        snprintf(dir,sizeof(dir),"%s:/ps1/saves",volume);
        f_mkdir_char(dir);
    }
    mzmc_exit_requested=0;
    mzps1_stop_requested=0;
    mzps1_frames_received=0;mzps1_pixel_format=RETRO_PIXEL_FORMAT_0RGB1555;
    mzps1_discs_ready=0;
    memset(&mzps1_discs,0,sizeof(mzps1_discs));
    MZPS1_FillStoragePaths(image_path);
    MZPS1_TraceStage(image_path,"bridge-install");
    if(!MZMC_FatBridgeInstall(usb))return -5;
    MZPS1_TraceStage(image_path,"retro-init");
    retro_set_environment(MZPS1_RetroEnvironment);
    retro_set_video_refresh(MZPS1_VideoRefresh);
    retro_set_audio_sample(MZPS1_AudioSample);
    MZPS1_PrefsLoad();
    retro_set_audio_sample_batch(MZPS1_AudioBatch);
    retro_set_input_poll(MZPS1_InputPoll);
    retro_set_input_state(MZPS1_InputState);
    retro_init();initialized=1;
    MZPS1_TraceStage(image_path,"retro-load-game");
    memset(&info,0,sizeof(info));
    info.path=corepath;
    if(!retro_load_game(&info)){
        MZPS1_TraceStage(image_path,"retro-load-game-failed");
        result=-6;goto cleanup;
    }
    opened=1;
    MZPS1_TraceStage(image_path,"controller-setup");
    {
        unsigned int i,n=(mzps1_prefs[12]>0)?4:2;
        unsigned int type=mzps1_prefs[5]?
            RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_ANALOG,1):
            RETRO_DEVICE_JOYPAD;
        for(i=0;i<n;i++)
            retro_set_controller_port_device(i,type);
    }
    MZPS1_SaveCard(image_path,0);
    memset(&av,0,sizeof(av));
    retro_get_system_av_info(&av);
    if(av.timing.sample_rate>=8000&&av.timing.sample_rate<=192000)
        mzps1_src_rate=(unsigned int)av.timing.sample_rate;
    else mzps1_src_rate=44100;
    MZPS1_TraceStage(image_path,"audio-begin");
    MZPS1_AudioBegin();
    MZPS1_TraceStage(image_path,"first-retro-run");
    result=0;
    mzps1_toast_frames=0;
    while(!mzps1_stop_requested){
        int action=0;
        retro_run();
        if(frames==0)MZPS1_TraceStage(image_path,"first-frame-returned");
        if(FPAD_Start(true)&&FPAD_X(true))action=1;
        else if(FPAD_Start(true)&&FPAD_Y(true))action=2;
        else if(FPAD_Start(true)&&
                (mzps1_pads[0].button&PAD_TRIGGER_R))action=3;
        if(action && action!=previous_action){
            int saved=action==1?MZPS1_StateSave(image_path):
                      action==2?MZPS1_StateLoad(image_path):
                                MZPS1_SwapDisc();
            if(action==3)
                snprintf(mzps1_toast,sizeof(mzps1_toast),
                    "Trocar disco: %s (%d)",
                    saved>0?"disco ativado":"falha",saved);
            else
                snprintf(mzps1_toast,sizeof(mzps1_toast),
                    "%s estado: %s (%d)",
                    action==1?"Salvar":"Carregar",
                    saved==0?"OK":"falha",saved);
            mzps1_toast_frames=180;
        }
        previous_action=action;
        if(FPAD_Start(true)&&FPAD_Cancel(true))held++;
        else held=0;
        if(held>=45)break;
        if(Shutdown){result=-8;break;}
        MZPS1_DrawEmulator();
        if(++frames>600 && mzps1_frames_received==0){
            MZPS1_TraceStage(image_path,"no-video-after-600-frames");
            result=-9;break; /* Diagnostic: no video emitted. */
        }
    }
cleanup:
    MZPS1_TraceStage(image_path,"cleanup");
    MZPS1_AudioEnd();
    if(opened){
        MZPS1_SaveCard(image_path,1);
        retro_unload_game();
    }
    if(initialized)retro_deinit();
    mzps1_discs_ready=0;
    memset(&mzps1_discs,0,sizeof(mzps1_discs));
    MZPS1_CleanupVideo();
    /* Keep the final stage explicit; never mistake a clean exit for a crash. */
    if(result==0)MZPS1_TraceStage(image_path,"normal-exit");
    else if(result==-8)MZPS1_TraceStage(image_path,"shutdown-requested");
    MZMC_FatBridgeUninstall(usb);
    mzmc_exit_requested=0;
    FPAD_Update();
    return result;
}
/* Isolate nested libchdr/PCSX stack from the Nintendont GUI main stack.
 * Main LWP joins without touching GX, controller polling or FatFs. */
typedef struct {
    const char *image,*bios;
    int result;
} MZPS1_Work;
static void *MZPS1_Worker(void *arg)
{
    MZPS1_Work *w=(MZPS1_Work*)arg;
    w->result=MZPS1_NativeBootOnWorker(w->image,w->bios);
    return NULL;
}
static int MZPS1_NativeBoot(const char *image_path,const char *bios_path)
{
    enum { MZPS1_STACK_SIZE=512*1024 };
    MZPS1_Work work={image_path,bios_path,-11};
    lwp_t thread=LWP_THREAD_NULL;
    void *stack=memalign(32,MZPS1_STACK_SIZE);
    void *thread_result=NULL;
    if(!stack){
        MZPS1_TraceStage(image_path,"stack-allocation-failed");
        return -10;
    }
    if(LWP_CreateThread(&thread,MZPS1_Worker,&work,
                        stack,MZPS1_STACK_SIZE,68)!=0){
        free(stack);
        MZPS1_TraceStage(image_path,"thread-creation-failed");
        return -11;
    }
    LWP_JoinThread(thread,&thread_result);
    free(stack);
    return work.result;
}
static void MZPS1_RequestStop(void){mzps1_stop_requested=1;}
static const MZPS1_BackendV1 mzps1_real_backend={
    MZPS1_NATIVE_ABI,sizeof(MZPS1_BackendV1),"WiiSX 4.2.2 / PCSX-ReARMed",
    MZPS1_NativeBoot,MZPS1_RequestStop
};
const MZPS1_BackendV1 *MZPS1_GetNativeBackend(void)
{
    return &mzps1_real_backend;
}
