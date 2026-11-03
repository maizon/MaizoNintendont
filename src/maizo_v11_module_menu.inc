/* Unified GX external-module picker; DOL boot is intentionally one-way. */
static void MZ11_ModuleMenu(void)
{
    int pos=0,first=0,i;
    char message[112];
    MZ11_ScanModules();
    for(;;){
        MZ5_Frame("MODULOS EXTERNOS");
        MZ10_Round(21,77,598,353,0x0B1120E0u);
        PrintFormat(12,MZ10_SOFT,38,91,
          "Aplicativos Wii independentes (SD/USB) - %d detectados",
          mz11_module_count);
        if(mz11_module_count==0)
            PrintFormat(14,MZ10_INK,37,208,
              "Sem modulos. Instale apps/wiimc/boot.dol ou modules/<id>/boot.dol.");
        else{
            if(pos<first)first=pos;
            if(pos>=first+8)first=pos-7;
            for(i=0;i<8&&first+i<mz11_module_count;i++){
                int k=first+i,y=129+i*34;
                if(k==pos)MZ10_Round(35,y-2,569,31,0x208CB8D0u);
                PrintFormat(13,k==pos?MZ10_INK:MZ10_SOFT,
                            45,y+7,"%.30s",mz11_modules[k].id);
                PrintFormat(11,MZ10_DIM,424,y+10,"%u KB",
                            (unsigned)(mz11_modules[k].size/1024));
            }
        }
        MZ5_RenderFooter("A Iniciar modulo   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(mz11_module_count){
            if(FPAD_Up(0))pos=(pos+mz11_module_count-1)%mz11_module_count;
            if(FPAD_Down(0))pos=(pos+1)%mz11_module_count;
            if(FPAD_OK(0)){
                if(!MZ5_Confirm("INICIAR MODULO?",
                     "A inicializacao encerra a interface Maizo atual."))continue;
                i=MZ11_BootDol(mz11_modules[pos].path,NULL);
                snprintf(message,sizeof(message),
                    "Falha no modulo. Codigo %d. Nada foi executado.",i);
                MZ5_Confirm("MODULO",message);
            }
        }
    }
}
