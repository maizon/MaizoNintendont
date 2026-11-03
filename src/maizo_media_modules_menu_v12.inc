/* Registered in-process modules only. No .dol chainloader.
 * The native module contract is for WiiMC decoders ported into Maizo.
 */
static void MZ11_ModuleMenu(void)
{
    for(;;){
        MZ5_Frame("MODULOS NATIVOS");
        MZ10_Round(21,81,598,335,0x0B1120DFu);
        PrintFormat(16,MZ10_INK,43,104,
            "Modulo registrado: Fotos PNG");
        PrintFormat(13,MZ10_SOFT,43,143,
            "ABI v1 | renderizacao GX | controles FPAD/HID");
        PrintFormat(16,MZ10_INK,43,209,
            "WiiMC-SSLC: motor interno pendente");
        PrintFormat(13,MZ10_SOFT,43,251,
            "Video e audio requerem port dos decodificadores");
        PrintFormat(13,MZ10_SOFT,43,274,
            "para este processo - sem abrir outro programa.");
        PrintFormat(12,MZ10_SOFT,43,338,
            "Compatibilidade USB depende do HID ser reconhecido.");
        MZ5_RenderFooter("B Voltar - sem lancamento de aplicativos");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
}
