/* Maizo 1.1 PNG photo viewer. Native GX; bounded file and image dimensions.
 * JPEG requires a separately linked decoder and is not advertised here.
 */
#define MZ11_PHOTO_MAX_BYTES (1024u*1024u)
static void MZ11_ShowPhoto(void)
{
    char path[260];
    FIL file;
    u8 *bytes=NULL;
    GRRLIB_texImg *tex=NULL;
    UINT read=0;
    u32 length,w,h;
    int opened=0;
    const char *name=mz11_media_names[mz11_media_pos];
    const char *dot=strrchr(name,'.');
    if(!dot||strcasecmp(dot,".png")){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Visualizador: selecione uma imagem PNG.");
        return;
    }
    if(strlen(mz11_media_path)+strlen(name)+2>=sizeof(path)){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Caminho de imagem muito longo.");
        return;
    }
    snprintf(path,sizeof(path),"%s/%s",mz11_media_path,name);
    if(f_open_char(&file,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Nao foi possivel abrir a foto.");return;
    }
    opened=1;
    length=(u32)f_size(&file);
    if(length<24||length>MZ11_PHOTO_MAX_BYTES){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Foto PNG excede limite de 1 MB.");
        goto done;
    }
    bytes=(u8*)malloc(length);
    if(!bytes){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Memoria insuficiente para foto.");goto done;
    }
    if(f_read(&file,bytes,length,&read)!=FR_OK||read!=length){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Leitura incompleta da foto.");goto done;
    }
    if(!MZ5_PNGInfo(bytes,length,&w,&h)||w>1024||h>1024){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "PNG invalido ou acima de 1024x1024.");goto done;
    }
    tex=GRRLIB_LoadTexturePNG(bytes);
    if(!tex||!tex->w||!tex->h||!tex->data){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Nao foi possivel decodificar o PNG.");goto done;
    }
    f_close(&file);opened=0;
    free(bytes);bytes=NULL;
    for(;;){
        float sx=600.0f/tex->w,sy=388.0f/tex->h;
        float sc=sx<sy?sx:sy;
        float dw=tex->w*sc,dh=tex->h*sc;
        MZ5_Frame("FOTOS");
        GRRLIB_DrawImg((640.0f-dw)/2.0f,(462.0f-dh)/2.0f,
                       tex,0,sc,sc,0xFFFFFFFFu);
        GRRLIB_Rectangle(0,0,640,49,0x090C14E0u,true);
        PrintFormat(12,MZ10_INK,15,14,"%.75s",name);
        MZ5_RenderFooter("B Voltar  START Sair");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
done:
    if(opened)f_close(&file);
    if(bytes)free(bytes);
    if(tex)GRRLIB_FreeTexture(tex);
}
