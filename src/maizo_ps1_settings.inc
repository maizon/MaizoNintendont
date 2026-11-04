/* PS1 settings: all integrated libretro options are visible and persist.
 * The values are consumed by the original PCSX-ReARMed update_variables().
 * WiiSX hardware playback is still experimental until console validation.
 */
static void MZPS1_SettingsMenu(void)
{
    static const char *const names[]={
      "Controle", "Motor de CPU", "Regiao PS1",
      "Dithering", "Pular quadros", "Reverberacao",
      "Interpolacao de audio", "Multitap",
      "Iluminacao GPU Unai", "Mistura de cores Unai",
      "Restaurar padroes"
    };
    static const char *const categories[]={
      "CONTROLES E CPU","VIDEO E REGIAO","AUDIO",
      "MULTIJOGADOR","GPU UNAI","MANUTENCAO"
    };
    static const int offsets[]={0,2,5,7,8,10};
    static const char *const interpolation[]={
       "Desligada","Simples","Gaussiana","Cubica"
    };
    static const char *const multitap[]={
       "Desligado","Porta 1","Porta 2","Portas 1 e 2"
    };
    int focus=0,first=0,section=0,i,change;
    MZPS1_PrefsLoad();
    for(;;){
        char values[11][30];
        snprintf(values[0],30,"%s",mzps1_prefs[5]?"DualShock":"Digital");
        snprintf(values[1],30,"%s",mzps1_prefs[6]?"Lightrec":"Interpretador");
        snprintf(values[2],30,"%s",mzps1_prefs[7]==0?"Automatica":
            mzps1_prefs[7]==1?"NTSC":"PAL");
        snprintf(values[3],30,"%s",mzps1_prefs[8]?"Ativado":"Desativado");
        snprintf(values[4],30,"%s",mzps1_prefs[9]?"Automatico":"Desligado");
        snprintf(values[5],30,"%s",mzps1_prefs[10]?"Ativada":"Desativada");
        snprintf(values[6],30,"%s",interpolation[mzps1_prefs[11]]);
        snprintf(values[7],30,"%s",multitap[mzps1_prefs[12]]);
        snprintf(values[8],30,"%s",mzps1_prefs[13]?"Ativada":"Desativada");
        snprintf(values[9],30,"%s",mzps1_prefs[14]?"Ativada":"Desativada");
        snprintf(values[10],30,"Confirmar com A");
        for(section=0;section<6;section++)
            if(focus<offsets[section])break;
        if(section>0)section--;
        if(focus<first)first=focus;
        if(focus>=first+7)first=focus-6;
        MZ5_Frame("PS1 - CONFIGURACOES");
        MZ10_Round(19,80,600,345,0x0A1222E5u);
        MZ10_Round(34,95,407,30,0x255982EFu);
        PrintFormat(13,MZ10_INK,47,102,"%s",categories[section]);
        PrintFormat(12,MZ10_SOFT,500,104,"%d/11",focus+1);
        GRRLIB_Rectangle(34,130,555*(section+1)/6,3,0x5DC6E4FFu,true);
        for(i=0;i<7&&first+i<11;i++){
            int row=first+i,y=144+i*35;
            if(row==focus)
                MZ10_Round(35,y-2,568,33,0x297DB5DBu);
            PrintFormat(12,row==focus?MZ10_INK:MZ10_SOFT,
                        45,y+8,"%.27s",names[row]);
            PrintFormat(11,row==focus?MZ10_INK:MZ10_SOFT,
                        391,y+8,"%.26s",values[row]);
        }
        MZ5_RenderFooter("L/R Grupos   ESQ/DIR Ajustar   A Aplicar   B Salvar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0)){
            if(!MZPS1_PrefsSave())
                MZ5_Confirm("CONFIGURACOES PS1",
                   "Nao foi possivel salvar no dispositivo.");
            break;
        }
        if(FPAD_MaizoL())focus=offsets[(section+5)%6];
        if(FPAD_MaizoR())focus=offsets[(section+1)%6];
        if(FPAD_Up(0))focus=(focus+10)%11;
        if(FPAD_Down(0))focus=(focus+1)%11;
        change=FPAD_Right(0)?1:(FPAD_Left(0)?-1:
                 (FPAD_OK(0)?1:0));
        if(!change)continue;
        if(focus==10){
            static const u8 defaults[]={0,1,0,1,0,1,1,0,1,1};
            if(change>0&&MZ5_Confirm("RESTAURAR PS1?",
                                     "Voltar configuracoes PS1 ao padrao?"))
                memcpy(&mzps1_prefs[5],defaults,sizeof(defaults));
        }else{
            static const u8 maxval[]={1,1,2,1,1,1,3,3,1,1};
            int slot=focus+5;
            int mx=maxval[focus];
            mzps1_prefs[slot]=(u8)((mzps1_prefs[slot]+mx+1+change)%
                                        (mx+1));
        }
    }
}
