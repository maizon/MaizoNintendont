/* Maizo native AVI RGB player.
 * Deliberately independent of WiiMC-SSLC GPLv3. This is a real in-process
 * video backend for uncompressed AVI (DIB BI_RGB 24/32-bit, stream 00).
 * No audio/MPEG/H264 or MPlayer capability is claimed.
 *
 * Limits prevent parsing corrupt FAT files into out-of-bounds GX memory.
 */
#define MZ13_AVI_MAX_WIDTH 480
#define MZ13_AVI_MAX_HEIGHT 360
#define MZ13_AVI_MAX_HEADER (256u*1024u)
#define MZ13_AVI_MAX_RIFF (2047u*1024u*1024u)

typedef struct {
    FIL file;
    int opened;
    u32 file_end, movi_start, movi_end, cursor;
    u32 frame_us, frame_count;
    int width,height,bpp,bottom_up;
    u32 stride,frame_bytes;
    u8 *raw;
    GRRLIB_texImg *tex;
} MZ13_AVIState;
static MZ13_AVIState mz13_avi;

static u32 MZ13_Le32(const u8 *p)
{
    return (u32)p[0]|((u32)p[1]<<8)|((u32)p[2]<<16)|((u32)p[3]<<24);
}
static u16 MZ13_Le16(const u8 *p)
{
    return (u16)(p[0]|(p[1]<<8));
}
static int MZ13_Match(const u8 *p,const char *tag)
{
    return memcmp(p,tag,4)==0;
}
static int MZ13_ReadAt(FIL *f,u32 pos,void *dst,u32 count)
{
    UINT rd=0;
    if(f_lseek(f,pos)!=FR_OK)return 0;
    return f_read(f,dst,count,&rd)==FR_OK&&rd==count;
}
/* Scan AVI header LISTs only. Only first video stream is supported. */
static void MZ13_ParseHeader(FIL *f,u32 begin,u32 end,
                             int depth,int is_video)
{
    u32 pos=begin;
    u8 header[48];
    if(depth>3)return;
    while(pos+8u<=end){
        u32 len,body,next;
        if(!MZ13_ReadAt(f,pos,header,8))return;
        len=MZ13_Le32(header+4);
        body=pos+8u;
        if(len>end-body)return;
        next=body+len+(len&1u);
        if(next>end+1u)return;
        if(MZ13_Match(header,"LIST")){
            if(len>=4u&&MZ13_ReadAt(f,body,header+8,4)){
                if(MZ13_Match(header+8,"hdrl") ||
                   MZ13_Match(header+8,"strl"))
                    MZ13_ParseHeader(f,body+4,body+len,depth+1,0);
            }
        }else if(MZ13_Match(header,"avih") && len>=4u){
            if(MZ13_ReadAt(f,body,header+8,4)){
                u32 t=MZ13_Le32(header+8);
                if(t>=16000u&&t<=1000000u)mz13_avi.frame_us=t;
            }
        }else if(MZ13_Match(header,"strh") && len>=8u){
            if(MZ13_ReadAt(f,body,header+8,8))
                is_video=MZ13_Match(header+8,"vids");
        }else if(MZ13_Match(header,"strf") && is_video &&
                 len>=40u && mz13_avi.width==0){
            if(MZ13_ReadAt(f,body,header,40)){
                u32 bi=MZ13_Le32(header);
                int w=(int)MZ13_Le32(header+4);
                int h=(int)MZ13_Le32(header+8);
                u32 comp=MZ13_Le32(header+16);
                int bpp=(int)MZ13_Le16(header+14);
                if(bi>=40u&&w>=4&&w<=MZ13_AVI_MAX_WIDTH&&
                   h!=-2147483647-1 && h!=0 &&
                   (h>0?h:-h)<=MZ13_AVI_MAX_HEIGHT &&
                   (bpp==24||bpp==32)&&comp==0u){
                    mz13_avi.width=w;
                    mz13_avi.height=h>0?h:-h;
                    mz13_avi.bottom_up=h>0;
                    mz13_avi.bpp=bpp;
                }
            }
        }
        pos=next;
    }
}
static void MZ13_CloseVideo(void)
{
    if(mz13_avi.tex)GRRLIB_FreeTexture(mz13_avi.tex);
    if(mz13_avi.raw)free(mz13_avi.raw);
    if(mz13_avi.opened)f_close(&mz13_avi.file);
    memset(&mz13_avi,0,sizeof(mz13_avi));
}
static int MZ13_OpenHeader(const char *path)
{
    u8 head[12],chunk[12];
    u32 pos,limit,declared;
    if(f_open_char(&mz13_avi.file,path,
                   FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 0;
    mz13_avi.opened=1;
    mz13_avi.file_end=(u32)f_size(&mz13_avi.file);
    if(mz13_avi.file_end<64u ||
       mz13_avi.file_end>MZ13_AVI_MAX_RIFF ||
       !MZ13_ReadAt(&mz13_avi.file,0,head,12) ||
       !MZ13_Match(head,"RIFF") || !MZ13_Match(head+8,"AVI "))
        return 0;
    declared=MZ13_Le32(head+4);
    if(declared>mz13_avi.file_end-8u || declared<4u)return 0;
    limit=declared+8u;
    mz13_avi.frame_us=66667u;
    pos=12u;
    while(pos+12u<=limit && pos<MZ13_AVI_MAX_HEADER){
        u32 len,body,next;
        if(!MZ13_ReadAt(&mz13_avi.file,pos,chunk,12))break;
        len=MZ13_Le32(chunk+4);
        body=pos+8u;
        if(len>limit-body)break;
        next=body+len+(len&1u);
        if(next>limit+1u)break;
        if(MZ13_Match(chunk,"LIST") && len>=4u){
            if(MZ13_Match(chunk+8,"hdrl"))
                MZ13_ParseHeader(&mz13_avi.file,body+4,body+len,0,0);
            if(MZ13_Match(chunk+8,"movi")){
                mz13_avi.movi_start=body+4u;
                mz13_avi.movi_end=body+len;
                break;
            }
        }
        pos=next;
    }
    if(!mz13_avi.movi_start || !mz13_avi.width ||
       !mz13_avi.height || !mz13_avi.bpp)return 0;
    mz13_avi.stride=(u32)
        (((mz13_avi.width*mz13_avi.bpp+31)/32)*4);
    mz13_avi.frame_bytes=mz13_avi.stride*(u32)mz13_avi.height;
    if(!mz13_avi.frame_bytes || mz13_avi.frame_bytes>800000u)
        return 0;
    mz13_avi.raw=(u8*)malloc(mz13_avi.frame_bytes);
    if(!mz13_avi.raw)return 0;
    mz13_avi.tex=GRRLIB_CreateEmptyTexture(
       (mz13_avi.width+3)&~3,(mz13_avi.height+3)&~3);
    if(!mz13_avi.tex || !mz13_avi.tex->data)return 0;
    mz13_avi.cursor=mz13_avi.movi_start;
    return 1;
}
/* Decode bottom-up Windows DIB to Wii's tiled RGBA8 texture layout. */
static void MZ13_UploadTexture(void)
{
    int x,y,w=mz13_avi.width,h=mz13_avi.height;
    u32 texw=mz13_avi.tex->w;
    u8 *dst=(u8*)mz13_avi.tex->data;
    memset(dst,0,mz13_avi.tex->w*mz13_avi.tex->h*4);
    for(y=0;y<h;y++){
        int sy=mz13_avi.bottom_up?h-1-y:y;
        const u8 *row=mz13_avi.raw+(u32)sy*mz13_avi.stride;
        for(x=0;x<w;x++){
            u32 block=((u32)(y>>2)*(texw>>2)+(u32)(x>>2))*64u;
            u32 pix=((u32)(y&3)*4u+(u32)(x&3))*2u;
            const u8 *src=row+x*(mz13_avi.bpp/8);
            dst[block+pix]=255;
            dst[block+pix+1]=src[2];
            dst[block+32u+pix]=src[1];
            dst[block+33u+pix]=src[0];
        }
    }
    GRRLIB_FlushTex(mz13_avi.tex);
}
/* Return 1 for decoded frame, 0 on end of movi/error. */
static int MZ13_NextFrame(void)
{
    u8 chunk[12];
    u32 pos=mz13_avi.cursor,end=mz13_avi.movi_end;
    int tries=0;
    while(pos+8u<=end && tries++<100000){
        u32 len,body,next;
        if(!MZ13_ReadAt(&mz13_avi.file,pos,chunk,8))break;
        len=MZ13_Le32(chunk+4);body=pos+8;
        if(len>end-body)break;
        next=body+len+(len&1u);
        if(next>end+1u)break;
        if(MZ13_Match(chunk,"LIST") && len>=4u){
            if(!MZ13_ReadAt(&mz13_avi.file,body,chunk+8,4))
                break;
            if(MZ13_Match(chunk+8,"rec ")){
                pos=body+4u;continue;
            }
        }
        if((MZ13_Match(chunk,"00db") || MZ13_Match(chunk,"00dc")) &&
           len>=mz13_avi.frame_bytes &&
           len<=mz13_avi.frame_bytes+4u){
            if(!MZ13_ReadAt(&mz13_avi.file,body,
                            mz13_avi.raw,mz13_avi.frame_bytes))break;
            mz13_avi.cursor=next;
            MZ13_UploadTexture();
            mz13_avi.frame_count++;
            return 1;
        }
        pos=next;
    }
    mz13_avi.cursor=end;
    return 0;
}
static MZ_MediaResult MZ13_AviInit(const MZ_MediaHostV1 *host)
{
    if(!host || host->abi!=MZ_MEDIA_ABI_VERSION ||
       host->struct_size<sizeof(*host) || !host->poll_input)
        return MZ_MEDIA_BAD_STATE;
    return MZ_MEDIA_OK;
}
static MZ_MediaResult MZ13_AviOpen(const char *path)
{
    int frames_left=0,paused=0,ready=0;
    u32 previous=0;
    MZ_MediaResult out=MZ_MEDIA_OK;
    if(!path||!strrchr(path,'.')||
       strcasecmp(strrchr(path,'.'),".avi"))return MZ_MEDIA_UNSUPPORTED;
    MZ13_CloseVideo();
    if(!MZ13_OpenHeader(path)){
        MZ13_CloseVideo();
        return MZ_MEDIA_UNSUPPORTED;
    }
    for(;;){
        MZ_MediaInput input;
        u32 keys=0;
        float scx=600.0f/mz13_avi.tex->w;
        float scy=360.0f/mz13_avi.tex->h;
        float sc=scx<scy?scx:scy;
        float dw=mz13_avi.tex->w*sc,dh=mz13_avi.tex->h*sc;
        if(!paused && frames_left<=0){
            if(!MZ13_NextFrame())break;
            ready=1;
            frames_left=(int)((mz13_avi.frame_us+8333u)/16667u);
            if(frames_left<1)frames_left=1;
            if(frames_left>60)frames_left=60;
        }
        MZ5_Frame("VIDEO NATIVO AVI");
        if(ready)GRRLIB_DrawImg((640.0f-dw)*0.5f,
            100.0f+(360.0f-dh)*0.5f,
            mz13_avi.tex,0,sc,sc,0xFFFFFFFFu);
        PrintFormat(12,MZ10_SOFT,26,71,
             "AVI sem compressao RGB24/32 - sem audio  |  Frame %lu",
             (unsigned long)mz13_avi.frame_count);
        MZ5_RenderFooter(paused?
             "A Continuar   B Voltar":
             "A Pausar   B Voltar (controle USB via HID/FPAD)");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        memset(&input,0,sizeof(input));
        input.abi=MZ_MEDIA_ABI_VERSION;
        input.struct_size=sizeof(input);
        keys=MZ12_PollInput(&input);
        if(keys&MZ_MEDIA_BTN_CANCEL)break;
        if((keys&MZ_MEDIA_BTN_ACCEPT) &&
           !(previous&MZ_MEDIA_BTN_ACCEPT))paused=!paused;
        if((keys&MZ_MEDIA_BTN_PLAY_PAUSE) &&
           !(previous&MZ_MEDIA_BTN_PLAY_PAUSE))paused=!paused;
        previous=keys;
        if(!paused)frames_left--;
    }
    MZ13_CloseVideo();
    return out;
}
static MZ_MediaResult MZ13_AviTick(void){return MZ_MEDIA_OK;}
static MZ_MediaResult MZ13_AviControl(u32 action)
{
    (void)action;
    return MZ_MEDIA_UNSUPPORTED;
}
static void MZ13_AviClose(void){MZ13_CloseVideo();}
static void MZ13_AviShutdown(void){MZ13_CloseVideo();}
static const MZ_MediaModuleV1 mz13_avi_module={
    MZ_MEDIA_ABI_VERSION,sizeof(MZ_MediaModuleV1),
    "maizo-native-avi-rgb","AVI RGB24/32 nativo",
    MZ_MEDIA_VIDEO|MZ_MEDIA_INPUT,
    MZ13_AviInit,MZ13_AviOpen,MZ13_AviTick,
    MZ13_AviControl,MZ13_AviClose,MZ13_AviShutdown
};
