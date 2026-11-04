/* Independent loader-video settings. Does not modify nincfg.bin or
 * in-game GameCube video options. Preview automatically reverts in ~10s.
 */
extern int MZ11_SetLoaderVideo(int mode);
static int mz11_video_loaded=0,mz11_video_mode=0;
/* VI width: 0 means native mode; otherwise 640..720 in even increments.
 * Legacy persisted enum 1/2 is decoded as 704/720 on load. */
int mz11_vi_width=0;
static void MZ11_SaveVideo(void)
{
    FIL f;UINT wr=0;
    char path[180];
    u8 data[8]={'M','V','1','1',0,0,0,0};
    data[4]=(u8)mz11_video_mode;
    data[5]=(u8)(data[4]^0xB7);
    /* Encoding 0=default, 3..43 = widths 640..720 step 2.
     * Values 1/2 remain reserved for legacy 704/720 settings. */
    data[6]=(u8)(mz11_vi_width ? 3+(mz11_vi_width-640)/2 : 0);
    data[7]=(u8)(data[6]^0xB7);
    MZ5_Dir();
    MZ5_Path(path,sizeof(path),"video11.bin");
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,data,sizeof(data),&wr);
        f_close(&f);
    }
}
static void MZ11_LoadVideo(void)
{
    char path[180]; FIL f;UINT rd=0;u8 data[8]={0};
    if(mz11_video_loaded)return;
    mz11_video_loaded=1;
    /* Hold B+X at the game list to bypass a stored incompatible mode. */
    if(FPAD_Cancel(0)&&FPAD_X(0))return;
    MZ5_Path(path,sizeof(path),"video11.bin");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    if(f_size(&f)==sizeof(data) &&
       f_read(&f,data,sizeof(data),&rd)==FR_OK &&
       rd==sizeof(data) && !memcmp(data,"MV11",4) &&
       data[4]<=4 && data[5]==(u8)(data[4]^0xB7))
    {
        mz11_video_mode=data[4];
        /* Previously unused bytes 6/7 were both zero: backwards compatible. */
        if(data[6]<=43 &&
           ((data[6]==0 && data[7]==0) ||
            data[7]==(u8)(data[6]^0xB7))){
            if(data[6]==1)mz11_vi_width=704;
            else if(data[6]==2)mz11_vi_width=720;
            else if(data[6]>=3)mz11_vi_width=640+2*(data[6]-3);
            else mz11_vi_width=0;
        }
    }
    f_close(&f);
    if((mz11_video_mode || mz11_vi_width) &&
       MZ11_SetLoaderVideo(mz11_video_mode)<0){
        mz11_video_mode=0;
        mz11_vi_width=0;
    }
}
/* Each VI width and mode change must be confirmed or reverted. */
static int MZ11_TestVideo(int newmode,int newwidth)
{
    int oldmode=mz11_video_mode,oldwidth=mz11_vi_width;
    int frame,max,confirmed=0;
    if(newmode==oldmode && newwidth==oldwidth)return 1;
    if(newwidth && (newwidth<640 || newwidth>720 || (newwidth&1)))return 0;
    mz11_vi_width=newwidth;
    if(MZ11_SetLoaderVideo(newmode)<0){
        mz11_vi_width=oldwidth;
        MZ5_Confirm("VIDEO","Falha ao preparar video; padrao mantido.");
        return 0;
    }
    max=newmode==4?500:600;
    for(frame=0;frame<max;frame++){
        MZ5_Frame("CONFIRMAR VIDEO");
        PrintFormat(17,MZ10_INK,39,177,
            "Imagem visivel? Pressione A para manter.");
        PrintFormat(14,MZ10_SOFT,44,229,
            "Reversao automatica em %d s",
            (max-frame+(newmode==4?49:59))/(newmode==4?50:60));
        MZ5_RenderFooter("A Confirmar   B Reverter");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_OK(0)){confirmed=1;break;}
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
    if(confirmed){
        mz11_video_mode=newmode;
        MZ11_SaveVideo();
        return 1;
    }
    mz11_vi_width=oldwidth;
    if(MZ11_SetLoaderVideo(oldmode)<0){
        mz11_vi_width=0;
        mz11_video_mode=0;
        MZ11_SetLoaderVideo(0);
    }
    return 0;
}
static void MZ11_VideoMenu(void)
{
    static const char *const labels[]={
      "Automatico (console)","NTSC 480i / 60 Hz",
      "PAL-M 480i / 60 Hz","PAL60 480i / 60 Hz",
      "PAL50 576i / 50 Hz"
    };
    int choice=mz11_video_mode,i,dir,next;
    for(;;){
        MZ5_Frame("VIDEO E RESOLUCAO");
        MZ10_Round(23,79,595,347,0x0B1120DFu);
        PrintFormat(12,MZ10_SOFT,36,91,
             "Video da interface MAIZO - nao altera jogos GameCube.");
        PrintFormat(11,MZ10_DIM,36,108,
             "Largura VI: 640-720 (passos de 2), apenas interface.");
        for(i=0;i<6;i++){
            int y=130+i*44;
            if(i==choice)MZ10_Round(36,y,565,39,0x258BB0CCu);
            if(i==5)
                PrintFormat(14,i==choice?MZ10_INK:MZ10_SOFT,
                  49,y+10,"Largura VI: %s",mz11_vi_width ? "Personalizada":"Original");
            else
                PrintFormat(14,i==choice?MZ10_INK:MZ10_SOFT,
                            49,y+10,"%.45s",labels[i]);
        }
        if(choice==5 && mz11_vi_width)
            PrintFormat(12,MZ10_SOFT,49,405,
                        "Valor: %d pixels (ESQ/DIR +/-2)",mz11_vi_width);
        MZ5_RenderFooter("ESQ/DIR largura  A testar  X Perfis TV  B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))choice=(choice+5)%6;
        if(FPAD_Down(0))choice=(choice+1)%6;
        if(FPAD_X(0)){MZGC_TVProfilesMenu();continue;}
        dir=FPAD_Right(0)?1:FPAD_Left(0)?-1:0;
        if(choice==5 && dir){
            if(dir>0)next=mz11_vi_width==0?640:
                mz11_vi_width>=720?0:mz11_vi_width+2;
            else next=mz11_vi_width==0?720:
                mz11_vi_width<=640?0:mz11_vi_width-2;
            MZ11_TestVideo(mz11_video_mode,next);
        }else if(FPAD_OK(0)){
            if(choice==5){
                next=mz11_vi_width==0?640:
                    mz11_vi_width>=720?0:mz11_vi_width+2;
                MZ11_TestVideo(mz11_video_mode,next);
            }else MZ11_TestVideo(choice,mz11_vi_width);
        }
    }
}
