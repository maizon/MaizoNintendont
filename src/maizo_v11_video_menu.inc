/* Independent loader-video settings. Does not modify nincfg.bin or
 * in-game GameCube video options. Preview automatically reverts in ~10s.
 */
extern int MZ11_SetLoaderVideo(int mode);
static int mz11_video_loaded=0,mz11_video_mode=0;
static void MZ11_SaveVideo(void)
{
    FIL f;UINT wr=0;
    char path[180];
    u8 data[8]={'M','V','1','1',0,0,0,0};
    data[4]=(u8)mz11_video_mode;
    data[5]=(u8)(data[4]^0xB7);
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
        mz11_video_mode=data[4];
    f_close(&f);
    if(mz11_video_mode && MZ11_SetLoaderVideo(mz11_video_mode)<0)
        mz11_video_mode=0;
}
static void MZ11_VideoMenu(void)
{
    static const char *const label[]={
      "Automatico (console)","NTSC 480i / 60 Hz",
      "PAL-M 480i / 60 Hz","PAL60 480i / 60 Hz",
      "PAL50 576i / 50 Hz"
    };
    int choice=mz11_video_mode;
    int i;
    for(;;){
        MZ5_Frame("VIDEO DO LOADER");
        MZ10_Round(23,85,595,331,0x0B1120DFu);
        PrintFormat(12,MZ10_SOFT,36,96,
             "Apenas a interface Maizo - jogos mantem suas configuracoes.");
        for(i=0;i<5;i++){
            int y=137+i*49;
            if(i==choice)MZ10_Round(36,y,565,41,0x258BB0CCu);
            PrintFormat(14,i==choice?MZ10_INK:MZ10_SOFT,
                        49,y+12,"%.45s",label[i]);
        }
        MZ5_RenderFooter("CIMA/BAIXO Modo   A Testar   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))choice=(choice+4)%5;
        if(FPAD_Down(0))choice=(choice+1)%5;
        if(FPAD_OK(0)){
            int old=mz11_video_mode,confirmed=0,frame,max;
            if(choice==old)continue;
            if(MZ11_SetLoaderVideo(choice)<0){
                MZ5_Confirm("VIDEO","Nao foi possivel alocar framebuffer.");
                continue;
            }
            max=choice==4?500:600;
            for(frame=0;frame<max;frame++){
                MZ5_Frame("CONFIRMAR VIDEO");
                PrintFormat(18,MZ10_INK,48,180,
                    "Imagem visivel? Pressione A para manter.");
                PrintFormat(14,MZ10_SOFT,49,233,
                    "Reversao automatica em %d s",(max-frame+49)/50);
                MZ5_RenderFooter("A Confirmar  B Cancelar");
                GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
                if(Shutdown)LoaderShutdown();
                if(FPAD_OK(0)){confirmed=1;break;}
                if(FPAD_Cancel(0)||FPAD_Start(0))break;
            }
            if(confirmed){
                mz11_video_mode=choice;MZ11_SaveVideo();
            }else{
                if(MZ11_SetLoaderVideo(old)<0)
                    MZ11_SetLoaderVideo(0);
                choice=old;
            }
        }
    }
}
