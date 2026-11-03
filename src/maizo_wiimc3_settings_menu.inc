/* WiiMC original decoder controls, tuned through the MAIZO host callbacks.
 * Video zoom/shift uses original GX_SetScreenPos; volume/seek/cache use
 * upstream original WiiMC MPlayer APIs. All choices remain visible.
 */
static void MZMC_SettingsMenu(void)
{
    static const char *const labels[]={
      "Volume", "Normalizacao", "Tela cheia", "Zoom horizontal",
      "Zoom vertical", "Posicao horizontal", "Posicao vertical",
      "Cache local", "Pular para tras", "Pular adiante"
    };
    const int total=(int)(sizeof(labels)/sizeof(labels[0]));
    int focus=0,first=0,i,change;
    MZMC_LoadPlaybackPrefs();
    for(;;){
        const char *group=focus<2?"AUDIO":(focus<7?"VIDEO":"REPRODUCAO");
        char values[10][30];
        snprintf(values[0],30,"%d%%",mzmc_volume);
        snprintf(values[1],30,"%s",mzmc_norm==0?"Desligada":
                 (mzmc_norm==1?"Leve":"Forte"));
        snprintf(values[2],30,"%s",mzmc_full?"Ativada":"Desativada");
        snprintf(values[3],30,"%d%%",mzmc_zoom_h);
        snprintf(values[4],30,"%d%%",mzmc_zoom_v);
        snprintf(values[5],30,"%+d",mzmc_shift_x);
        snprintf(values[6],30,"%+d",mzmc_shift_y);
        snprintf(values[7],30,"%d%%",mzmc_cache_fill);
        snprintf(values[8],30,"%d segundos",mzmc_skip_back);
        snprintf(values[9],30,"%d segundos",mzmc_skip_fwd);
        if(focus<first)first=focus;
        if(focus>=first+8)first=focus-7;
        MZ5_Frame("WiiMC ORIGINAL - AJUSTES");
        MZ10_Round(19,77,601,352,0x0B1120E6u);
        MZ10_Round(30,88,320,28,0x1D6381D9u);
        PrintFormat(13,MZ10_INK,44,94,"%s",group);
        PrintFormat(11,MZ10_SOFT,502,97,"%d/%d",focus+1,total);
        for(i=0;i<8 && first+i<total;i++){
            int row=first+i,y=128+i*35;
            if(row==focus)MZ10_Round(30,y-2,577,32,0x1D88AFCFu);
            PrintFormat(12,row==focus?MZ10_INK:MZ10_SOFT,
                43,y+6,"%s",labels[row]);
            PrintFormat(12,row==focus?MZ10_INK:MZ10_SOFT,
                398,y+6,"%s",values[row]);
        }
        MZ5_RenderFooter("CIMA/BAIXO Navegar   ESQ/DIR Ajustar   B Salvar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0)){
            if(!MZMC_SavePlaybackPrefs())
                MZ5_Confirm("SALVAR","Nao foi possivel gravar no SD/USB.");
            break;
        }
        if(FPAD_Up(0))focus=(focus+total-1)%total;
        if(FPAD_Down(0))focus=(focus+1)%total;
        if(FPAD_MaizoL())focus=focus<2?7:focus<7?0:2;
        if(FPAD_MaizoR())focus=focus<2?2:focus<7?7:0;
        change=(FPAD_Right(0)||FPAD_OK(0))?1:(FPAD_Left(0)?-1:0);
        if(!change)continue;
        switch(focus){
        case 0:
            mzmc_volume+=5*change;
            if(mzmc_volume<0)mzmc_volume=0;
            if(mzmc_volume>100)mzmc_volume=100;
            break;
        case 1: mzmc_norm=(mzmc_norm+change+3)%3;break;
        case 2: mzmc_full=!mzmc_full;break;
        case 3:
            mzmc_zoom_h+=5*change;
            if(mzmc_zoom_h<50)mzmc_zoom_h=50;
            if(mzmc_zoom_h>150)mzmc_zoom_h=150;
            break;
        case 4:
            mzmc_zoom_v+=5*change;
            if(mzmc_zoom_v<50)mzmc_zoom_v=50;
            if(mzmc_zoom_v>150)mzmc_zoom_v=150;
            break;
        case 5:
            mzmc_shift_x+=2*change;
            if(mzmc_shift_x < -50)mzmc_shift_x=-50;
            if(mzmc_shift_x>50)mzmc_shift_x=50;
            break;
        case 6:
            mzmc_shift_y+=2*change;
            if(mzmc_shift_y < -50)mzmc_shift_y=-50;
            if(mzmc_shift_y>50)mzmc_shift_y=50;
            break;
        case 7:
            mzmc_cache_fill+=5*change;
            if(mzmc_cache_fill<10)mzmc_cache_fill=10;
            if(mzmc_cache_fill>90)mzmc_cache_fill=90;
            break;
        case 8:
            mzmc_skip_back+=5*change;
            if(mzmc_skip_back<1)mzmc_skip_back=1;
            if(mzmc_skip_back>60)mzmc_skip_back=60;
            break;
        case 9:
            mzmc_skip_fwd+=5*change;
            if(mzmc_skip_fwd<1)mzmc_skip_fwd=1;
            if(mzmc_skip_fwd>90)mzmc_skip_fwd=90;
            break;
        }
    }
}
