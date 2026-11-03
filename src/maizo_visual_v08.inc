/* Maizo v0.8 home visuals: native GX sprites with bounded transitions.
 * 640x480 UI only. No CRT mode, shaders, new GC kernel hooks or MEM2 patches.
 */
#ifndef MAIZO_VISUAL_V08
#define MAIZO_VISUAL_V08
static int mz8_visual_loaded=0;
static int mz8_theme=0,mz8_accent=0,mz8_cover_scale=100,mz8_spacing=175;
static int mz8_slide_frames=0,mz8_slide_dir=0,mz8_previous_pos=-1;
static int mz8_marquee=0;
static unsigned int mz8_tick=0;
static GRRLIB_texImg *mz8_logo=NULL,*mz8_home_banner=NULL;
static char mz8_art_id[7]={0};
static char mz8_art_root[4]={0};

static u32 MZ8_AccentColor(void)
{
    static const u32 accents[]={0xB6A9F0FF,0x83CCDDFF,0xD4B788FF};
    return accents[(mz8_accent>=0&&mz8_accent<3)?mz8_accent:0];
}
static void MZ8_LoadVisual(void)
{
    FIL f;char path[164];UINT rd=0;u8 b[12]={0};
    if(mz8_visual_loaded)return;
    mz8_visual_loaded=1;
    MZ5_Path(path,sizeof(path),"visual08.bin");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        if(f_size(&f)==sizeof(b)&&
           f_read(&f,b,sizeof(b),&rd)==FR_OK&&rd==sizeof(b)&&
           !memcmp(b,"MV08",4)&&b[4]<3&&b[5]<3&&
           b[6]>=85&&b[6]<=110&&b[7]>=150&&b[7]<=195&&
           b[11]==(u8)(b[4]^b[5]^b[6]^b[7]^0x8A)){
            mz8_theme=b[4];mz8_accent=b[5];
            mz8_cover_scale=b[6];mz8_spacing=b[7];
        }
        f_close(&f);
    }
}
static void MZ8_SaveVisual(void)
{
    char path[164];FIL f;UINT wr=0;
    u8 b[12]={'M','V','0','8',0,0,0,0,0,0,0,0};
    b[4]=(u8)mz8_theme;b[5]=(u8)mz8_accent;
    b[6]=(u8)mz8_cover_scale;b[7]=(u8)mz8_spacing;
    b[11]=(u8)(b[4]^b[5]^b[6]^b[7]^0x8A);
    MZ5_Dir();MZ5_Path(path,sizeof(path),"visual08.bin");
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        if(f_write(&f,b,sizeof(b),&wr)!=FR_OK||wr!=sizeof(b))
            gprintf("Maizo: unable to persist visual settings\n");
        f_close(&f);
    }
}
static void MZ8_FreeHomeArt(void)
{
    if(mz8_logo){GRRLIB_FreeTexture(mz8_logo);mz8_logo=NULL;}
    if(mz8_home_banner){GRRLIB_FreeTexture(mz8_home_banner);mz8_home_banner=NULL;}
    mz8_art_id[0]=0;mz8_art_root[0]=0;
}
static GRRLIB_texImg *MZ8_LoadNamedPNG(const char *kind,const char *id)
{
    char path[192];FIL f;u8 *data;UINT rd=0;u32 bytes,w,h;
    GRRLIB_texImg *texture=NULL;
    if(strlen(id)!=6)return NULL;
    snprintf(path,sizeof(path),"%s:/apps/MaizoNintendont/%s/%s.png",
        GetRootDevice(),kind,id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return NULL;
    bytes=(u32)f_size(&f);
    if(bytes<32||bytes>512*1024){f_close(&f);return NULL;}
    data=(u8*)malloc(bytes);
    if(!data){f_close(&f);return NULL;}
    if(f_read(&f,data,bytes,&rd)==FR_OK&&rd==bytes&&
       MZ5_PNGInfo(data,bytes,&w,&h)&&w<=640&&h<=480)
        texture=GRRLIB_LoadTexturePNG(data);
    free(data);f_close(&f);
    return texture;
}
static void MZ8_DrawHomeArt(const gameinfo *g)
{
    char id[7]={0};
    const char *root=GetRootDevice();
    if(!g||!MZ_Id(g,id))return;
    if(strcmp(id,mz8_art_id)!=0||strcmp(root,mz8_art_root)!=0){
        MZ8_FreeHomeArt();
        memcpy(mz8_art_id,id,7);
        snprintf(mz8_art_root,sizeof(mz8_art_root),"%s",root);
        mz8_logo=MZ8_LoadNamedPNG("logos",id);
        mz8_home_banner=MZ8_LoadNamedPNG("banners",id);
    }
    if(mz8_home_banner&&mz8_home_banner->w&&mz8_home_banner->h){
        GRRLIB_DrawImg(22,71,mz8_home_banner,0,
           595.0f/mz8_home_banner->w,76.0f/mz8_home_banner->h,0xFFFFFF80);
        GRRLIB_Rectangle(22,71,595,76,0x22252B80,true);
    }
    if(mz8_logo&&mz8_logo->w&&mz8_logo->h){
        float sx=178.0f/mz8_logo->w,sy=62.0f/mz8_logo->h;
        float scale=(sx<sy)?sx:sy;
        GRRLIB_DrawImg(430,78,mz8_logo,0,scale,scale,0xFFFFFFFF);
    }
}
static int MZ8_NeedsRedraw(void)
{
    return (mz8_slide_frames>0||mz8_marquee!=0);
}
static void MZ8_VisualMenu(void)
{
    static const char *const themes[]={"Grafite","Ardosia","Preto"};
    static const char *const accents[]={"Lavanda","Ciano","Dourado"};
    int focus=0;
    for(;;){
        MZ8_LoadVisual();
        MZ5_Frame("AJUSTES VISUAIS");
        MZ6_Panel(26,90,588,326,false);
        PrintFormat(13,MZ_TEXT,44,106,"GPU GX - efeitos leves para Wii 4:3");
        MZ6_Pill(43,151,551,48,"Tema",focus==0);
        PrintFormat(13,MZ_ACCENT,410,167,"%.17s",themes[mz8_theme]);
        MZ6_Pill(43,209,551,48,"Destaque",focus==1);
        PrintFormat(13,MZ_ACCENT,410,225,"%.17s",accents[mz8_accent]);
        MZ6_Pill(43,267,551,48,"Tamanho das capas",focus==2);
        PrintFormat(13,MZ_ACCENT,460,284,"%d%%",mz8_cover_scale);
        MZ6_Pill(43,325,551,48,"Espacamento",focus==3);
        PrintFormat(13,MZ_ACCENT,475,342,"%d",mz8_spacing);
        MZ5_RenderFooter("ESQ/DIR Ajustar  CIMA/BAIXO Opcao  B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))focus=(focus+3)%4;
        if(FPAD_Down(0))focus=(focus+1)%4;
        if(FPAD_Left(0)){
            if(focus==0)mz8_theme=(mz8_theme+2)%3;
            if(focus==1)mz8_accent=(mz8_accent+2)%3;
            if(focus==2){mz8_cover_scale-=5;if(mz8_cover_scale<85)mz8_cover_scale=85;}
            if(focus==3){mz8_spacing-=5;if(mz8_spacing<150)mz8_spacing=150;}
            MZ8_SaveVisual();
        }
        if(FPAD_Right(0)){
            if(focus==0)mz8_theme=(mz8_theme+1)%3;
            if(focus==1)mz8_accent=(mz8_accent+1)%3;
            if(focus==2){mz8_cover_scale+=5;if(mz8_cover_scale>110)mz8_cover_scale=110;}
            if(focus==3){mz8_spacing+=5;if(mz8_spacing>195)mz8_spacing=195;}
            MZ8_SaveVisual();
        }
    }
}
#endif
