/* Reconfigure Wii GX loader output without shutting down FreeType or game
 * resources. 640x480 GX canvas remains constant; PAL50 copy is scaled into
 * a 576-line XFB. No GameCube kernel video mode is modified here.
 * Modes: 0=Auto,1=NTSC480i,2=MPAL480i,3=PAL60,4=PAL50.
 */
extern int mz11_vi_width;
int MZ11_SetLoaderVideo(int mode)
{
    GXRModeObj *target;
    static GXRModeObj custom;
    void *new0,*new1,*old0,*old1;
    u32 copyH;
    f32 y;
    Mtx44 projection;
    if(mode<0||mode>4)return -1;
    if(mode==1)target=&TVNtsc480Int;
    else if(mode==2)target=&TVMpal480IntDf;
    else if(mode==3)target=&TVEurgb60Hz480Int;
    else if(mode==4)target=&TVPal576IntDfScale;
    else if(CONF_GetProgressiveScan()>0 && VIDEO_HaveComponentCable())
        target=&TVNtsc480Prog;
    else if(CONF_GetVideo()==CONF_VIDEO_MPAL)target=&TVMpal480IntDf;
    else if(CONF_GetVideo()==CONF_VIDEO_PAL)
        target=CONF_GetEuRGB60()?&TVEurgb60Hz480Int:&TVPal576IntDfScale;
    else target=&TVNtsc480Int;
    /* Maintain the application's fixed 640x480 GUI coordinate space.
       The PAL50 framebuffer scaler expands it to the VI height. */
    custom=*target;
    if(mz11_vi_width){
        /* VI output width is an actual hardware register setting. Keep the
         * 640x480 GX coordinate system; this is NOT a decoder scaler. */
        if(mz11_vi_width<640 || mz11_vi_width>720 || (mz11_vi_width&1))return -1;
        custom.viWidth=mz11_vi_width;
        custom.viXOrigin=(720-custom.viWidth)/2;
    }
    custom.fbWidth=640;
    custom.efbHeight=480;
    new0=SYS_AllocateFramebuffer(&custom);
    if(!new0)return -2;
    new1=SYS_AllocateFramebuffer(&custom);
    if(!new1){free(new0);return -2;}
    old0=xfb[0];old1=xfb[1];
    xfb[0]=MEM_K0_TO_K1(new0);
    xfb[1]=MEM_K0_TO_K1(new1);
    rmode=&custom;
    VIDEO_SetBlack(TRUE);
    VIDEO_Configure(rmode);
    VIDEO_ClearFrameBuffer(rmode,xfb[0],COLOR_BLACK);
    VIDEO_ClearFrameBuffer(rmode,xfb[1],COLOR_BLACK);
    y=GX_GetYScaleFactor(rmode->efbHeight,rmode->xfbHeight);
    copyH=GX_SetDispCopyYScale(y);
    GX_SetDispCopySrc(0,0,rmode->fbWidth,rmode->efbHeight);
    GX_SetDispCopyDst(rmode->fbWidth,copyH);
    GX_SetCopyFilter(rmode->aa,rmode->sample_pattern,GX_TRUE,rmode->vfilter);
    GX_SetFieldMode(rmode->field_rendering,
                   rmode->viHeight==2*rmode->xfbHeight?GX_ENABLE:GX_DISABLE);
    GX_SetViewport(0,0,rmode->fbWidth,rmode->efbHeight,0,1);
    GX_SetScissor(0,0,rmode->fbWidth,rmode->efbHeight);
    guOrtho(projection,0,rmode->efbHeight,0,rmode->fbWidth,0,1000.0f);
    GX_LoadProjectionMtx(projection,GX_ORTHOGRAPHIC);
    VIDEO_SetNextFramebuffer(xfb[fb]);
    VIDEO_Flush();
    VIDEO_WaitVSync();
    VIDEO_SetBlack(FALSE);
    VIDEO_Flush();
    if(old0)free(MEM_K1_TO_K0(old0));
    if(old1)free(MEM_K1_TO_K0(old1));
    return 0;
}
