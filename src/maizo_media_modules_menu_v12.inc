/* MAIZO native modules status: distinguish link-time checks from hardware proof.
 * This screen never claims playback/USB HID works unless verified on Wii.
 */
static void MZ11_ModuleMenu(void)
{
    for(;;){
        MZ5_Frame("CENTRAL DE MODULOS");
        MZ10_Round(21,79,598,342,0x0C1424E9u);
        MZ10_Round(32,91,575,82,0x153854D9u);
        GRRLIB_Rectangle(32,91,4,82,0x55CA96FFu,true);
        PrintFormat(16,MZ10_INK,49,106,"FOTOS - PNG NATIVO");
        PrintFormat(12,MZ10_SOFT,49,135,
            "Imagem GX integrada ao mesmo boot.dol.");

        MZ10_Round(32,185,575,131,0x16304AE8u);
        GRRLIB_Rectangle(32,185,4,131,0x61B6EBFFu,true);
        PrintFormat(16,MZ10_INK,49,197,"WiiMC-SSLC 3.0 - EXPERIMENTAL");
        PrintFormat(12,MZ10_SOFT,49,225,
            "MPlayer / FFmpeg originais vinculados no MAIZO.");
        PrintFormat(12,MZ10_SOFT,49,247,
            "Leitura USB/SD: ponte com FatFs do Nintendont.");
        PrintFormat(12,MZ10_SOFT,49,269,
            "H264, AAC, MP3, FLAC: presentes nos arquivos .a.");
        PrintFormat(12,MZ10_SOFT,49,291,
            "Reproducao e retorno B exigem teste real no Wii.");

        MZ10_Round(32,329,575,75,0x4B3629DCu);
        GRRLIB_Rectangle(32,329,4,75,0xE7AF65FFu,true);
        PrintFormat(13,MZ10_INK,49,342,"AVISO SOBRE DISTRIBUICAO");
        PrintFormat(11,MZ10_SOFT,49,365,
            "GPLv2 do loader + GPLv3 do WiiMC: permissao pendente.");
        PrintFormat(11,MZ10_SOFT,49,386,
            "Somente branch experimental - sem release final.");

        MZ5_RenderFooter("B Voltar  |  L/R Categorias nas configuracoes");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
}
