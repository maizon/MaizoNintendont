/* Maizo v0.8: per-game offline artwork gallery.
 * Only reads vetted local PNG assets; no invented online image endpoints.
 */
#ifndef MAIZO_ART_V08
#define MAIZO_ART_V08
static const char *MZ8_ArtFolder(int idx)
{
    static const char *const dirs[]={
      "covers","coverfull","banners","logos",
      "screenshots","backgrounds","alternates"};
    return idx>=0&&idx<7?dirs[idx]:"banners";
}
static int MZ8_ArtPrefType(const char *id)
{
    char path[156];FIL f;UINT rd=0;u8 data[8]={0};
    if(!id||strlen(id)!=6)return 2;
    snprintf(path,sizeof(path),
       "%s:/apps/MaizoNintendont/artpref_%s.bin",GetRootDevice(),id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 2;
    if(f_size(&f)!=sizeof(data)||
       f_read(&f,data,sizeof(data),&rd)!=FR_OK||rd!=sizeof(data)){
       f_close(&f);return 2;
    }
    f_close(&f);
    if(memcmp(data,"AR08",4)!=0 ||
       (data[4]!=2&&data[4]!=4&&data[4]!=5&&data[4]!=6) ||
       data[5]!=(u8)(data[4]^0xB7))return 2;
    return data[4];
}
static int MZ8_SaveArtPref(const char *id,int kind)
{
    char path[156];FIL f;UINT wr=0;FRESULT ret;
    u8 b[8]={'A','R','0','8',0,0,0,0};
    if(!id||strlen(id)!=6||
       (kind!=2&&kind!=4&&kind!=5&&kind!=6))return 0;
    b[4]=(u8)kind;b[5]=(u8)(b[4]^0xB7);
    MZ5_Dir();
    snprintf(path,sizeof(path),
       "%s:/apps/MaizoNintendont/artpref_%s.bin",GetRootDevice(),id);
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return 0;
    ret=f_write(&f,b,sizeof(b),&wr);
    f_close(&f);
    if(ret!=FR_OK||wr!=sizeof(b))return 0;
    MZ8_FreeHomeArt();
    return 1;
}
static GRRLIB_texImg *MZ8_LoadGalleryArt(const gameinfo *g,int kind)
{
    char id[7];
    if(!MZ_Id(g,id))return NULL;
    if(kind==0)return MZ_LoadCover(g);
    return MZ8_LoadNamedPNG(MZ8_ArtFolder(kind),id);
}
static void MZ8_ArtDetails(const gameinfo *g)
{
    static const char *const labels[]={
        "Capa","Capa completa","Banner","Logo",
        "Gameplay","Fundo","Alternativa"};
    int focus=0,loadedKind=-1,homeArt;
    char id[7]={0},message[106]="";
    GRRLIB_texImg *tex=NULL;
    if(!g||!MZ_Id(g,id))return;
    homeArt=MZ8_ArtPrefType(id);
    for(;;){
        int i;
        if(loadedKind!=focus){
            if(tex)GRRLIB_FreeTexture(tex);
            tex=MZ8_LoadGalleryArt(g,focus);
            loadedKind=focus;
        }
        MZ5_Frame("ARTES DO JOGO");
        PrintFormat(12,MZ_MUTED,24,78,
            "%.6s - %s",id,"imagens locais do SD ou USB");
        MZ6_Panel(22,104,186,306,false);
        for(i=0;i<7;i++){
            int y=113+i*40;
            MZ6_Pill(29,y,169,35,labels[i],focus==i);
            if(homeArt==i)
                GRRLIB_Rectangle(188,y+10,5,16,MZ8_AccentColor(),true);
        }
        MZ6_Panel(224,108,392,296,false);
        if(tex&&tex->w&&tex->h){
            float sx=376.0f/tex->w,sy=263.0f/tex->h;
            float scale=(sx<sy)?sx:sy;
            float tw=tex->w*scale,th=tex->h*scale;
            GRRLIB_DrawImg(420-tw/2,254-th/2,tex,0,
                scale,scale,0xFFFFFFFF);
        }else
            PrintFormat(13,MZ_MUTED,263,228,
                "Imagem nao encontrada neste dispositivo.");
        PrintFormat(11,MZ_ACCENT,25,422,"%.98s",message);
        MZ5_RenderFooter(
          "A Escolher fundo  CIMA/BAIXO Ver artes  B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0))focus=(focus+1)%7;
        if(FPAD_Up(0))focus=(focus+6)%7;
        if(FPAD_OK(0)){
            if(!tex){
                snprintf(message,sizeof(message),"Primeiro coloque o PNG em /%s/%.6s.png",
                    MZ8_ArtFolder(focus),id);
            }else if(focus==0||focus==1||focus==3){
                snprintf(message,sizeof(message),
                    "Apenas banner, gameplay, fundo e alternativa servem de fundo.");
            }else if(MZ8_SaveArtPref(id,focus)){
                homeArt=focus;
                snprintf(message,sizeof(message),
                    "Arte de fundo selecionada para %.6s.",id);
            }else
                snprintf(message,sizeof(message),
                    "Falha ao salvar preferencia no dispositivo.");
        }
    }
    if(tex)GRRLIB_FreeTexture(tex);
}
#endif /* MAIZO_ART_V08 */
