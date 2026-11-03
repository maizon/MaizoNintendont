#include <strings.h>
/* Maizo v1.1 UI progression. Native GX, bounded allocations, no gameplay hooks.
 * Loaded by integrate_v11.py after Aurora v1.0.
 */
static GRRLIB_texImg *MZ8_LoadNamedPNG(const char *kind,const char *id);
static int mz11_carousel=-1,mz11_from=0,mz11_target=0,mz11_frames=0;
static int mz11_dashboard=0; /* 0=Jogos; 1=Media */
static GRRLIB_texImg *mz11_fanart=NULL;
static char mz11_fanart_id[7]={0},mz11_fanart_root[4]={0};

#define MZ11_FRAMES 18
static int MZ11_Smooth(int elapsed)
{
    int x;
    if(elapsed<0)elapsed=0;
    if(elapsed>MZ11_FRAMES)elapsed=MZ11_FRAMES;
    x=elapsed*1000/MZ11_FRAMES;
    return x*x*(3000-2*x)/1000000;
}
static int MZ11_AnimatePosition(int target)
{
    if(mz11_carousel<0){
        mz11_carousel=target;mz11_from=target;mz11_target=target;
        mz11_frames=0;
    }
    if(target!=mz11_target){
        mz11_from=mz11_carousel;
        mz11_target=target;
        mz11_frames=MZ11_FRAMES;
    }
    if(mz11_frames>0){
        int t=MZ11_Smooth(MZ11_FRAMES-mz11_frames+1);
        mz11_carousel=mz11_from+
            (mz11_target-mz11_from)*t/1000;
        mz11_frames--;
        if(mz11_frames==0)mz11_carousel=mz11_target;
    }
    return mz11_carousel;
}
static void MZ11_Cards(MZ10_Tile t[7],int origin,int position,int scale,int gap)
{
    int order[7],distance[7],i,j,pitch=MZ10_HomeStep(scale,gap);
    for(i=0;i<7;i++){
        int dx=(origin+i-3)*1000-position;
        order[i]=i;
        distance[i]=dx<0?-dx:dx;
    }
    for(i=0;i<7;i++)
        for(j=i+1;j<7;j++)
            if(distance[order[i]]<distance[order[j]]){
                int tmp=order[i];order[i]=order[j];order[j]=tmp;
            }
    for(i=0;i<7;i++){
        int slot=order[i],dx=(origin+slot-3)*1000-position;
        int d=dx<0?-dx:dx;
        int near=1000-d,cx,w,h;
        MZ10_Tile c;
        if(!t[slot].on||d>3900)continue;
        if(near<0)near=0;
        cx=320+dx*pitch/1000;
        w=(108+24*near/1000)*scale/100;
        h=(151+33*near/1000)*scale/100;
        c=t[slot];
        c.focused=(d<=400);
        MZ10_Cover(&c,cx-w/2,396-h,w,h);
    }
}
static void MZ11_HomeTitle(const char *title,const char *id,int focus,int count)
{
    GRRLIB_Rectangle(0,402,640,40,0x070B14E8u,true);
    GRRLIB_Rectangle(0,402,640,1,0x7182B050u,true);
    PrintFormat(16,MZ10_INK,21,413,"%.35s",title?title:"");
    if(count>0)PrintFormat(12,MZ10_SOFT,550,419,"%d/%d",focus+1,count);
}
static void MZ7_DrawHome(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,focus=0,pos=ctx->games.posX+ctx->games.scrollX;
    int position,origin,scale,gap;
    char title[44]={0},gameid[7]={0};
    const char *name="Nenhum jogo";
    MZ10_Tile cards[7];
    memset(cards,0,sizeof(cards));
    MZ7_Load();MZ8_LoadVisual();
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    if(n){
        name=ctx->games.gi[ids[focus]].Name;
        if(!name)name="Jogo";
        MZ_Id(&ctx->games.gi[ids[focus]],gameid);
    }
    mz8_tick++;
    if(strlen(name)>35){
        unsigned int max=(unsigned int)strlen(name)-35;
        unsigned int shift=(mz8_tick/10)%(max+25);
        if(shift>max)shift=max;
        snprintf(title,sizeof(title),"%.35s",name+shift);
        mz8_marquee=1;
    }else{
        snprintf(title,sizeof(title),"%.35s",name);
        mz8_marquee=0;
    }
    position=MZ11_AnimatePosition(focus*1000);
    origin=(position+500)/1000;
    if(origin<0)origin=0;
    if(origin>=n&&n>0)origin=n-1;
    scale=mz8_cover_scale;gap=MZ10_HomeGap(mz8_spacing);
    MZ5_Frame("INICIO");
    if(n)MZ8_DrawHomeArt(&ctx->games.gi[ids[focus]]);
    for(i=0;i<7;i++){
        int ordinal=origin+i-3,idx;
        char id[7]={0};
        MZ10_Tile *t=&cards[i];
        if(ordinal<0||ordinal>=n)continue;
        idx=ids[ordinal];
        t->on=true;
        t->name=ctx->games.gi[idx].Name;
        t->tex=MZ10_CachedCover(&ctx->games.gi[idx],i);
        if(MZ_Id(&ctx->games.gi[idx],id))
            t->fav=MZ5_ListHas(mz5_favorites,mz5_favorites_n,id);
    }
    MZ11_Cards(cards,origin,position,scale,gap);
    MZ11_HomeTitle(title,gameid,focus,n);
    MZ7_FooterControls();
    MZ9_DrawViewFade(0);
}
static void MZ11_LoadFanart(const gameinfo *g)
{
    char id[7]={0};const char *root=GetRootDevice();
    if(!MZ_Id(g,id))return;
    if(strcmp(id,mz11_fanart_id)==0 &&
       strcmp(root,mz11_fanart_root)==0)return;
    if(mz11_fanart){GRRLIB_FreeTexture(mz11_fanart);mz11_fanart=NULL;}
    memcpy(mz11_fanart_id,id,7);
    snprintf(mz11_fanart_root,sizeof(mz11_fanart_root),"%s",root);
    mz11_fanart=MZ8_LoadNamedPNG("backgrounds",id);
}
static void MZ5_DrawLibrary(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,focus=0,pos=ctx->games.posX+ctx->games.scrollX;
    int first,idx;MZ10_Tile cover;
    char id[7]={0};
    u32 ac=MZ8_AccentColor();
    MZ7_Load();MZ8_LoadVisual();
    if(!mz7_view&&!mz6_nav_area){MZ7_DrawHome(ctx);return;}
    mz8_marquee=0;
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    MZ5_Frame("BIBLIOTECA");
    if(n>0){
        idx=ids[focus];
        MZ11_LoadFanart(&ctx->games.gi[idx]);
        if(mz11_fanart&&mz11_fanart->w&&mz11_fanart->h)
            GRRLIB_DrawImg(0,0,mz11_fanart,0,
              640.0f/mz11_fanart->w,480.0f/mz11_fanart->h,0xFFFFFFFFu);
    }
    GRRLIB_Rectangle(0,0,640,480,0x080B14A0u,true);
    GRRLIB_Rectangle(14,73,391,359,0x080C19D8u,true);
    GRRLIB_Rectangle(15,75,3,353,ac,true);
    MZ10_Header("BIBLIOTECA");
    MZ10_Round(20,59,76,22,UseSD?0x1A2030D0u:ac);
    MZ10_Round(103,59,76,22,UseSD?ac:0x1A2030D0u);
    PrintFormat(11,UseSD?MZ10_SOFT:MZ10_INK,44,64,"USB");
    PrintFormat(11,UseSD?MZ10_INK:MZ10_SOFT,129,64,"SD");
    PrintFormat(11,MZ10_SOFT,240,64,"%d/%d",n?focus+1:0,n);
    first=focus-4;
    if(first>n-9)first=n-9;
    if(first<0)first=0;
    for(i=0;i<9&&first+i<n;i++){
        int ordinal=first+i,y=89+i*36;
        const char *title=ctx->games.gi[ids[ordinal]].Name;
        bool selected=(ordinal==focus);
        if(selected){
            MZ10_Round(24,y-3,365,31,0x128FB5DEu);
            GRRLIB_Rectangle(25,y-3,4,31,ac,true);
        }
        PrintFormat(13,selected?MZ10_INK:MZ10_SOFT,35,y+4,
                   "%.37s",title?title:"Jogo");
    }
    if(!n)PrintFormat(15,MZ10_SOFT,40,202,"Nenhum jogo encontrado.");
    memset(&cover,0,sizeof(cover));
    if(n){
        idx=ids[focus];
        cover.on=true;cover.focused=true;
        cover.tex=MZ10_CachedCover(&ctx->games.gi[idx],8);
        MZ10_Cover(&cover,445,144,156,220);
        MZ_Id(&ctx->games.gi[idx],id);
        PrintFormat(12,MZ10_INK,477,378,"%.6s",id);
    }
    MZ7_FooterControls();
    MZ9_DrawViewFade(1);
}

/* The Media dashboard is a real bounded FAT directory browser. Playback
 * deliberately remains unavailable until a WiiMC-compatible engine has
 * a verified loader/runtime; no fake "play" button or silent chainload. */
#define MZ11_MEDIA_MAX 48
static const char *const mz11_media_categories[3]={
    "videos","musicas","fotos"
};
static char mz11_media_names[MZ11_MEDIA_MAX][96];
static u8 mz11_media_dirs[MZ11_MEDIA_MAX];
static int mz11_media_count=0,mz11_media_category=0,mz11_media_pos=0;
static int mz11_media_loaded=0,mz11_media_depth=0;
static char mz11_media_path[200]={0};
static char mz11_media_message[96]={0};
static int MZ11_MediaSupported(const char *name)
{
    const char *dot=strrchr(name,'.');
    static const char *video[]={".avi",".mp4",".mkv",".mov",".mpg",".mpeg",".flv",".wmv"};
    static const char *audio[]={".mp3",".ogg",".flac",".wav",".wma",".aac",".brstm",".adx"};
    static const char *photo[]={".png",".jpg",".jpeg",".bmp"};
    const char *const *list=NULL;
    int i,count=0;
    if(!dot)return 0;
    if(mz11_media_category==0){list=video;count=8;}
    else if(mz11_media_category==1){list=audio;count=8;}
    else{list=photo;count=4;}
    for(i=0;i<count;i++)if(strcasecmp(dot,list[i])==0)return 1;
    return 0;
}
static void MZ11_MediaScan(void)
{
    DIR directory;FILINFO entry;
    FRESULT result;
    int count=0;
    const char *roots[]={"usb","sd"};
    int i;
    mz11_media_loaded=1;
    mz11_media_count=0;mz11_media_pos=0;
    if(!mz11_media_path[0]){
        for(i=0;i<2;i++){
            snprintf(mz11_media_path,sizeof(mz11_media_path),
               "%s:/media/%s",roots[i],
               mz11_media_categories[mz11_media_category]);
            if(f_opendir_char(&directory,mz11_media_path)==FR_OK)break;
        }
        if(i==2){
            mz11_media_path[0]=0;
            snprintf(mz11_media_message,sizeof(mz11_media_message),
               "Crie USB:/media/%s (ou SD:/media/%s)",
               mz11_media_categories[mz11_media_category],
               mz11_media_categories[mz11_media_category]);
            return;
        }
    }else{
        result=f_opendir_char(&directory,mz11_media_path);
        if(result!=FR_OK){
            snprintf(mz11_media_message,sizeof(mz11_media_message),
                "Falha ao abrir pasta (FAT %d)",(int)result);
            return;
        }
    }
    mz11_media_message[0]=0;
    while(count<MZ11_MEDIA_MAX && f_readdir(&directory,&entry)==FR_OK
          && entry.fname[0]){
        const char *name=wchar_to_char(entry.fname);
        if(!name||!name[0]||name[0]=='.')continue;
        if(!(entry.fattrib&AM_DIR)&&!MZ11_MediaSupported(name))continue;
        snprintf(mz11_media_names[count],sizeof(mz11_media_names[count]),
            "%.95s",name);
        mz11_media_dirs[count]=(entry.fattrib&AM_DIR)?1:0;
        count++;
    }
    f_closedir(&directory);
    mz11_media_count=count;
    if(count==MZ11_MEDIA_MAX)
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "Mostrando os primeiros %d arquivos",MZ11_MEDIA_MAX);
}
static void MZ11_MediaCategory(int direction)
{
    mz11_media_category=(mz11_media_category+direction+3)%3;
    mz11_media_path[0]=0;mz11_media_depth=0;
    MZ11_MediaScan();
}
static void MZ11_MediaMove(int direction)
{
    if(!mz11_media_loaded)MZ11_MediaScan();
    if(mz11_media_count>0){
        mz11_media_pos+=direction;
        if(mz11_media_pos<0)mz11_media_pos=mz11_media_count-1;
        if(mz11_media_pos>=mz11_media_count)mz11_media_pos=0;
    }
}
static void MZ11_MediaOpen(void)
{
    char next[200];
    if(!mz11_media_loaded)MZ11_MediaScan();
    if(mz11_media_count<1)return;
    if(!mz11_media_dirs[mz11_media_pos]){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "Motor de reproducao nao instalado.");
        return;
    }
    snprintf(next,sizeof(next),"%.191s/%.90s",
        mz11_media_path,mz11_media_names[mz11_media_pos]);
    if(strlen(next)>=sizeof(next)-1){
        snprintf(mz11_media_message,sizeof(mz11_media_message),
            "Caminho muito longo.");
        return;
    }
    snprintf(mz11_media_path,sizeof(mz11_media_path),"%s",next);
    mz11_media_depth++;
    MZ11_MediaScan();
}
static void MZ11_MediaBack(void)
{
    char *slash;
    if(mz11_media_depth<=0)return;
    slash=strrchr(mz11_media_path,'/');
    if(slash)*slash=0;
    mz11_media_depth--;
    MZ11_MediaScan();
}
static void MZ11_DrawMedia(void)
{
    int i,first;
    u32 ac=MZ8_AccentColor();
    if(!mz11_media_loaded)MZ11_MediaScan();
    MZ5_Frame("MEDIA");
    PrintFormat(20,MZ10_INK,26,66,"MEDIA CENTER");
    for(i=0;i<3;i++){
        int x=27+i*201;
        MZ10_Round(x,108,189,39,i==mz11_media_category?ac:0x2D354CCC);
        PrintFormat(14,i==mz11_media_category?0x101929FFu:MZ10_SOFT,
                    x+22,120,"%s",mz11_media_categories[i]);
    }
    MZ10_Round(27,160,586,269,0x0A1020CFu);
    PrintFormat(11,MZ10_DIM,35,169,"%.79s",mz11_media_path);
    first=mz11_media_pos-4;
    if(first>mz11_media_count-7)first=mz11_media_count-7;
    if(first<0)first=0;
    for(i=0;i<7&&first+i<mz11_media_count;i++){
        int j=first+i,y=193+i*30;
        if(j==mz11_media_pos)MZ10_Round(34,y-2,566,28,0x3C8DB4B0u);
        PrintFormat(12,j==mz11_media_pos?MZ10_INK:MZ10_SOFT,
                    48,y+5,"%s%.66s",
                    mz11_media_dirs[j]?"[PASTA] ":"",mz11_media_names[j]);
    }
    if(mz11_media_count==0)
        PrintFormat(14,MZ10_SOFT,72,252,"Nenhum arquivo encontrado.");
    PrintFormat(11,ac,35,415,"%.90s",mz11_media_message);
    MZ5_RenderFooter("L/R Dash   ESQ/DIR Categoria   A Pasta   B Voltar");
}
