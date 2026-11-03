/* Maizo in-process modules; preserve Aurora and FPAD/HID when returning. */
static void MZ11_ModuleMenu(void)
{
    for(;;){
        MZ5_Frame("MODULOS NATIVOS");
        MZ10_Round(21,81,598,335,0x0B1120DFu);
        PrintFormat(15,MZ10_INK,43,101,"Fotos PNG - ativo");
        PrintFormat(12,MZ10_SOFT,43,133,"GX integrado, retorno B, sem outro .dol.");
        PrintFormat(15,MZ10_INK,43,176,"Video AVI RGB24/32 - ativo");
        PrintFormat(12,MZ10_SOFT,43,208,"AVI sem compressao, 480x360 no maximo.");
        PrintFormat(12,MZ10_SOFT,43,230,"Sem audio; conversao por ffmpeg necessaria.");
        PrintFormat(15,MZ10_INK,43,274,"WiiMC-SSLC (MPlayer) - nao portado");
        PrintFormat(12,MZ10_SOFT,43,306,
                    "H264, MP4, MKV e audio ainda indisponiveis.");
        PrintFormat(12,MZ10_SOFT,43,360,
                    "HID: somente controles reconhecidos no FPAD.");
        MZ5_RenderFooter("B Voltar   |   Midia dentro da interface Maizo");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
}
