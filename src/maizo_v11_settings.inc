/* One continuous settings list with visible groups and L/R group jumps.
 * Every original loader action remains at its original index.
 */
static void MZ11_UnifiedSettings(const gameinfo *gi,int count,int selected)
{
    static const char *const names[]={
      "Remapear controle", "Teste HID / diagnostico", "Perfil de controle",
      "Configuracoes de video / resolucao", "Ajustes visuais",
      "Tamanho e espaco das capas", "USB / SD e armazenamento",
      "Memory cards", "Baixar capas / imagens", "Metadados GameTDB",
      "Inicio / Biblioteca", "Colunas da biblioteca",
      "Pesquisar jogos", "Favoritos", "Recentes", "Todos os jogos",
      "Colecoes", "Favorito deste jogo", "Modo seguro",
      "Idioma e configuracoes originais", "Restaurar interface",
      "Informacoes dos modulos", "WiiMC: audio e video",
      "Sair das configuracoes"
    };
    static const char *const category[]={
      "CONTROLES", "VIDEO E VISUAL", "ARMAZENAMENTO",
      "CAPAS E METADADOS", "BIBLIOTECA", "SISTEMA", "MODULOS"
    };
    static const int start[]={0,3,6,8,10,18,21};
    const int total=sizeof(names)/sizeof(names[0]);
    int focus=0,first=0,i,section;
    for(;;){
        MZ5_Frame("CONFIGURACOES");
        MZ10_Round(18,73,604,357,0x0B1120DFu);
        for(section=0;section<7;section++)
            if(focus<start[section])break;
        if(section>0)section--;
        MZ10_Round(29,78,324,28,0x1B537FCFu);
        PrintFormat(12,MZ10_INK,42,85,"%s",category[section]);
        PrintFormat(11,MZ10_SOFT,460,86,"%d/%d - %d/%d",
            section+1,7,focus+1,total);
        GRRLIB_Rectangle(31,106,576*(section+1)/7,2,0x54C7E8FFu,true);
        if(focus<first)first=focus;
        if(focus>=first+9)first=focus-8;
        for(i=0;i<9&&first+i<total;i++){
            int row=first+i,y=110+i*33;
            if(row==focus)MZ10_Round(29,y-2,578,31,0x228CB6DEu);
            PrintFormat(12,row==focus?MZ10_INK:MZ10_SOFT,
                44,y+6,"%.67s",names[row]);
        }
        MZ5_RenderFooter("L/R Categorias   CIMA/BAIXO Opcoes   A Abrir   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Left(0))focus=start[(section+6)%7];
        if(FPAD_Right(0))focus=start[(section+1)%7];
        if(FPAD_Up(0))focus=(focus+total-1)%total;
        if(FPAD_Down(0))focus=(focus+1)%total;
        if(!FPAD_OK(0))continue;
        if(focus==23)break;
        if(focus==0)MZ5_Keymapper();
        if(focus==1)MZ5_Diagnostics();
        if(focus==2)MZ7_ProfileMenu();
        if(focus==3)MZ11_VideoMenu();
        if(focus==4||focus==5)MZ8_VisualMenu();
        if(focus==6)MZ5_Storage();
        if(focus==7&&selected>=0&&selected<count)
            MZ5_SavesMenu(&gi[selected]);
        if(focus==8)MZ7_ArtMenu(gi,count);
        if(focus==9){
            MZ5_ScreenMessage("METADADOS","Consultando GameTDB...");
            GRRLIB_Render();ClearScreen();
            if(!MZ5_MetadataDownload())
                MZ5_Confirm("Falha no download","Dados anteriores mantidos.");
            else MZ5_Confirm("Concluido","Metadados salvos.");
        }
        if(focus==10)MZ7_ViewMenu();
        if(focus==11)MZ7_ColumnsMenu();
        if(focus==12){MZ5_Search();break;}
        if(focus>=13&&focus<=15){
            mz5_filter=focus==13?1:focus==14?2:0;
            MZ_ReleaseTextures();break;
        }
        if(focus==16)MZ5_CollectionMenu(
            selected>=0&&selected<count?&gi[selected]:NULL);
        if(focus==17&&selected>=0&&selected<count)
            MZ5_Favorite(&gi[selected]);
        if(focus==18){
            mz5_safe=!mz5_safe;
            if(mz5_safe){mz_cover_enabled=0;MZ_SavePref();MZ_ReleaseTextures();}
            MZ5_SaveDisplay();
        }
        if(focus==19)MZ_OptionsUi(gi,count);
        if(focus==20){
            if(MZ5_Confirm("Restaurar visual?","Nao apaga saves ou controles.")){
                mz7_view=0;mz7_columns=3;mz7_pad=0;
                MZ7_Save();MZ_ReleaseTextures();
            }
        }
        if(focus==21)MZ11_ModuleMenu();
        if(focus==22)MZMC_SettingsMenu();
    }
}
