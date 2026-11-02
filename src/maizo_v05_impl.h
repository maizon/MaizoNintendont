/* MaizoNintendont v0.5: loader-only dashboard features.
 * Included once from loader/source/menu.c, after v0.2 UI helpers.
 * No changes to Nintendont ARM kernel or in-game controller implementation.
 */
#ifndef MAIZO_V05_IMPL
#define MAIZO_V05_IMPL

#include <network.h>
#include <sys/param.h>
#include "FPad.h"

#define MZ5_SLOTS 8
#define MZ5_MAX_FAVORITES 256
#define MZ5_MAX_RECENT 24
#define MZ5_MAX_COPY (16u * 1024u * 1024u)
#define MZ5_MAX_METADATA (640u * 1024u)

static char mz5_favorites[MZ5_MAX_FAVORITES][7];
static int mz5_favorites_n;
static char mz5_recent[MZ5_MAX_RECENT][7];
static int mz5_recent_n;
static char mz5_collection[3][MZ5_MAX_FAVORITES][7];
static int mz5_collection_n[3];
static int mz5_map_profile=0;
static char mz5_query[25];
static int mz5_filter; /* 0 all, 1 favorites, 2 recent */
static int mz5_loaded;
static bool mz5_refresh;
static char mz5_selected_id[7];
static int mz5_crt;
static int mz5_safe;
static int mz5_mapper_loaded;
static GRRLIB_texImg *mz5_banner;
static GRRLIB_texImg *mz5_detail_cover;

extern volatile u32 MaizoHID_VID, MaizoHID_PID, MaizoHID_ConfigStatus;
extern volatile u32 MaizoHID_ConfigBytes;
extern void FPAD_MaizoSetMap(int action, u32 mask);
extern u32 FPAD_MaizoGetMap(int action);
extern u32 FPAD_MaizoRawButtons(void);
extern void FPAD_MaizoResetMaps(void);

static void MZ5_Dir(void)
{
    char p[128];
    MZ_Mkdir();
    snprintf(p,sizeof(p),"%s:/apps/MaizoNintendont/profiles",GetRootDevice());f_mkdir_char(p);
    snprintf(p,sizeof(p),"%s:/apps/MaizoNintendont/backups",GetRootDevice());f_mkdir_char(p);
    snprintf(p,sizeof(p),"%s:/apps/MaizoNintendont/banners",GetRootDevice());f_mkdir_char(p);
}
static void MZ5_Path(char *out,size_t len,const char *leaf)
{
    snprintf(out,len,"%s:/apps/MaizoNintendont/%s",GetRootDevice(),leaf);
}
static bool MZ5_ListHas(char table[][7],int n,const char *id)
{
    int i;
    for(i=0;i<n;i++)if(!memcmp(table[i],id,6))return true;
    return false;
}
static bool MZ5_ListRead(const char *file,char table[][7],int *count,int max)
{
    FIL f;UINT rd=0;char path[192],id[7]={0};int n=0,j=0;char c;
    *count=0;MZ5_Path(path,sizeof(path),file);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return false;
    while(n<max && f_read(&f,&c,1,&rd)==FR_OK && rd==1) {
        if(c=='\n'||c=='\r') {
            if(j==6 && !MZ5_ListHas(table,n,id)) {memcpy(table[n++],id,7);}
            j=0;memset(id,0,sizeof(id));
        } else if(j<6) {
            if(!isalnum((unsigned char)c)) {j=7;continue;}
            id[j++]=c;
        }
    }
    if(n<max && j==6 && !MZ5_ListHas(table,n,id))memcpy(table[n++],id,7);
    f_close(&f);*count=n;return true;
}
static void MZ5_ListWrite(const char *file,char table[][7],int count)
{
    char path[192];FIL f;UINT done;int i;
    MZ5_Dir();MZ5_Path(path,sizeof(path),file);
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return;
    for(i=0;i<count;i++){f_write(&f,table[i],6,&done);f_write(&f,"\n",1,&done);}
    f_close(&f);
}
static void MZ5_MapperRead(void)
{
    FIL f;char path[164];UINT rd=0;int i;u32 map[9]={0};
    if(mz5_mapper_loaded)return;
    mz5_mapper_loaded=1;
    {
        char file[40];
        snprintf(file,sizeof(file),"keymapper_%d.bin",mz5_map_profile+1);
        MZ5_Path(path,sizeof(path),file);
    }
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    if(f_size(&f)==sizeof(map) && f_read(&f,map,sizeof(map),&rd)==FR_OK &&
       rd==sizeof(map) && map[0]==0x4D5A4D35u) {
        for(i=0;i<8;i++)
            if(map[i+1] && !(map[i+1] & ~0xFFFFu))
                FPAD_MaizoSetMap(i,map[i+1]);
    }
    f_close(&f);
}
static void MZ5_MapperWrite(void)
{
    u32 map[9];char path[164];FIL f;UINT wr;int i;
    map[0]=0x4D5A4D35u;
    for(i=0;i<8;i++)map[i+1]=FPAD_MaizoGetMap(i);
    MZ5_Dir();
    {
        char file[40];
        snprintf(file,sizeof(file),"keymapper_%d.bin",mz5_map_profile+1);
        MZ5_Path(path,sizeof(path),file);
    }
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,map,sizeof(map),&wr);f_close(&f);
    }
}
static void MZ5_Init(void)
{
    FIL f;char path[164];UINT rd=0;char raw[4]={0};
    if(mz5_loaded)return;
    mz5_loaded=1;
    MZ_LoadPref();
    MZ5_ListRead("favorites.txt",mz5_favorites,&mz5_favorites_n,MZ5_MAX_FAVORITES);
    MZ5_ListRead("recent.txt",mz5_recent,&mz5_recent_n,MZ5_MAX_RECENT);
    {
        int i;
        for(i=0;i<3;i++){
            char file[48];
            snprintf(file,sizeof(file),"collection%d.txt",i+1);
            MZ5_ListRead(file,mz5_collection[i],&mz5_collection_n[i],MZ5_MAX_FAVORITES);
        }
    }
    MZ5_MapperRead();
    MZ5_Path(path,sizeof(path),"display.cfg");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        if(f_read(&f,raw,sizeof(raw),&rd)==FR_OK&&rd==sizeof(raw)
           &&raw[0]=='M'&&raw[1]=='Z'&&raw[2]<=1&&raw[3]<=1){
            mz5_crt=raw[2];mz5_safe=raw[3];
        }
        f_close(&f);
    }
}
static void MZ5_SaveDisplay(void)
{
    char path[164];FIL f;UINT wr;
    char raw[4]={'M','Z',0,0};
    raw[2]=(char)mz5_crt;raw[3]=(char)mz5_safe;
    MZ5_Dir();MZ5_Path(path,sizeof(path),"display.cfg");
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,raw,sizeof(raw),&wr);f_close(&f);
    }
}
static void MZ5_ToggleCRT(void)
{
    MZ5_Init();
    mz5_crt=!mz5_crt;
    MZ5_SaveDisplay();
}
static void MZ5_Reload(void)
{
    mz5_loaded=0;mz5_mapper_loaded=0;
    mz5_favorites_n=0;mz5_recent_n=0;
    memset(mz5_collection_n,0,sizeof(mz5_collection_n));
    mz5_map_profile=0;
    mz5_query[0]=0;mz5_filter=0;
    MZ_ReleaseTextures();
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    FPAD_MaizoResetMaps();
    MZ5_Init();
}
static void MZ5_Favorite(const gameinfo *g)
{
    char id[7];int i,j;
    if(!MZ_Id(g,id))return;
    for(i=0;i<mz5_favorites_n;i++){
        if(!strcmp(mz5_favorites[i],id)){
            for(j=i;j<mz5_favorites_n-1;j++)
                memcpy(mz5_favorites[j],mz5_favorites[j+1],7);
            mz5_favorites_n--;
            MZ5_ListWrite("favorites.txt",mz5_favorites,mz5_favorites_n);
            return;
        }
    }
    if(mz5_favorites_n<MZ5_MAX_FAVORITES)
        memcpy(mz5_favorites[mz5_favorites_n++],id,7);
    MZ5_ListWrite("favorites.txt",mz5_favorites,mz5_favorites_n);
}
static void MZ5_AddRecent(const gameinfo *g)
{
    char id[7];int i,j;
    if(!MZ_Id(g,id))return;
    for(i=0;i<mz5_recent_n;i++){
        if(!strcmp(mz5_recent[i],id)){
            for(j=i;j<mz5_recent_n-1;j++)memcpy(mz5_recent[j],mz5_recent[j+1],7);
            mz5_recent_n--;break;
        }
    }
    if(mz5_recent_n>=MZ5_MAX_RECENT)mz5_recent_n=MZ5_MAX_RECENT-1;
    for(i=mz5_recent_n;i>0;i--)memcpy(mz5_recent[i],mz5_recent[i-1],7);
    memcpy(mz5_recent[0],id,7);mz5_recent_n++;
    MZ5_ListWrite("recent.txt",mz5_recent,mz5_recent_n);
}
static bool MZ5_Contains(const char *haystack,const char *needle)
{
    const char *h,*n;
    if(!needle||!needle[0])return true;
    if(!haystack)return false;
    for(;*haystack;haystack++) {
        for(h=haystack,n=needle;*h&&*n;h++,n++)
            if(toupper((unsigned char)*h)!=toupper((unsigned char)*n))break;
        if(!*n)return true;
    }
    return false;
}
static bool MZ5_Match(const gameinfo *g)
{
    char id[7];
    if(!MZ5_Contains(g->Name,mz5_query))return false;
    if(!mz5_filter)return true;
    if(!MZ_Id(g,id))return false;
    if(mz5_filter==1)return MZ5_ListHas(mz5_favorites,mz5_favorites_n,id);
    if(mz5_filter==2)return MZ5_ListHas(mz5_recent,mz5_recent_n,id);
    if(mz5_filter>=3&&mz5_filter<=5){
        int k=mz5_filter-3;
        return MZ5_ListHas(mz5_collection[k],mz5_collection_n[k],id);
    }
    return true;
}
static int MZ5_Visible(const gameinfo *gi,int count,int *indices)
{
    int i,n=0;
    if(count<0)return 0;
    if(count>MAX_GAMES)count=MAX_GAMES;
    for(i=0;i<count;i++)
        if(MZ5_Match(&gi[i])){if(indices)indices[n]=i;n++;}
    return n;
}
static int MZ5_Navigate(const gameinfo *gi,int count,int current,int direction)
{
    int ids[MAX_GAMES],num=MZ5_Visible(gi,count,ids),i,cur=0;
    if(num<1)return -1;
    for(i=0;i<num;i++)if(ids[i]==current){cur=i;break;}
    cur=(cur+direction%num+num)%num;
    return ids[cur];
}
static void MZ5_RenderFooter(const char *hint)
{
    GRRLIB_Rectangle(0,441,640,39,0x17181FFF,true);
    PrintFormat(12,MZ_TEXT,18,453,"%.94s",hint);
}
static void MZ5_Frame(const char *page)
{
    MZ_Backdrop();MZ_Header(page);
    if(mz5_crt){
        GRRLIB_Rectangle(0,62,15,379,0x15161CFF,true);
        GRRLIB_Rectangle(625,62,15,379,0x15161CFF,true);
    }
}
static void MZ5_Card(int x,int y,int w,int h,bool selected)
{
    GRRLIB_Rectangle(x-3,y-3,w+6,h+6,
      selected?MZ_ACCENT:0x363742FF,true);
    GRRLIB_Rectangle(x,y,w,h,0x252632FF,true);
}
static void MZ5_DrawLibrary(MenuCtx *ctx)
{
    int ids[MAX_GAMES],n,i,pos=ctx->games.posX+ctx->games.scrollX,focus=0;
    int first,visible;
    MZ5_Init();
    n=MZ5_Visible(ctx->games.gi,ctx->games.gamecount,ids);
    for(i=0;i<n;i++)if(ids[i]==pos){focus=i;break;}
    first=(focus/MZ5_SLOTS)*MZ5_SLOTS;
    MZ5_Frame(MZ_T("BIBLIOTECA","LIBRARY","BIBLIOTECA"));
    GRRLIB_Rectangle(21,79,122,350,0x21232AFF,true);
    GRRLIB_Rectangle(21,79,3,350,MZ_ACCENT,true);
    PrintFormat(13,MZ_TEXT,32,103,"%s",
        MZ_T("Biblioteca","Library","Biblioteca"));
    PrintFormat(13,mz5_filter==0?MZ_ACCENT:MZ_MUTED,31,145,"Todos");
    PrintFormat(13,mz5_filter==1?MZ_ACCENT:MZ_MUTED,31,183,"Favoritos");
    PrintFormat(13,mz5_filter==2?MZ_ACCENT:MZ_MUTED,31,221,"Recentes");
    PrintFormat(12,mz5_filter>=3?MZ_ACCENT:MZ_MUTED,31,267,
        mz5_filter>=3?"Colecao":"GameCube");
    PrintFormat(12,MZ_MUTED,31,290,"%s",UseSD?"SD":"USB");
    GRRLIB_Rectangle(153,79,467,31,0x252630FF,true);
    PrintFormat(13,MZ_TEXT,166,87,"%.25s",
        mz5_query[0]?mz5_query:MZ_T("JOGOS INSTALADOS","INSTALLED","INSTALADOS"));
    PrintFormat(13,MZ_MUTED,558,87,"%d/%d",n?focus+1:0,n);
    visible=0;
    for(i=first;i<n&&i<first+MZ5_SLOTS;i++){
        int slot=i-first,idx=ids[i];
        int x=159+(slot%4)*116,y=119+(slot/4)*158;
        const gameinfo *g=&ctx->games.gi[idx];
        char id[7],title[24];
        bool selected=(idx==pos);
        MZ5_Card(x,y,109,144,selected);
        if(mz_cover_enabled&&MZ_Id(g,id)){
            if(strcmp(mz_texid[slot],id)){
                if(mz_tex[slot])GRRLIB_FreeTexture(mz_tex[slot]);
                mz_tex[slot]=MZ_LoadCover(g);
                memcpy(mz_texid[slot],id,7);
            }
            if(mz_tex[slot])
                GRRLIB_DrawImg(x+3,y+3,mz_tex[slot],0,
                    103.0f/mz_tex[slot]->w,111.0f/mz_tex[slot]->h,0xFFFFFFFF);
            else MZ_DrawFallback(x+3,y+3,103,111);
        } else MZ_DrawFallback(x+3,y+3,103,111);
        snprintf(title,sizeof(title),"%.16s",g->Name?g->Name:"");
        PrintFormat(12,MZ_TEXT,x+4,y+121,"%s",title);
        if(MZ_Id(g,id)&&MZ5_ListHas(mz5_favorites,mz5_favorites_n,id))
            GRRLIB_Rectangle(x+95,y+6,9,9,MZ_ACCENT,true);
        visible++;
    }
    if(!visible)PrintFormat(DEFAULT_SIZE,MZ_MUTED,179,232,
        "%s",MZ_T("Nenhum jogo encontrado","No games found","Sin juegos"));
    MZ5_RenderFooter(
      mz5_crt?"A Detalhes   B Config.   X Info   Y Menu   START SD/USB":
              "A Detalhes  B Config.  X Info  Y Menu  START Dispositivo");
}
static void MZ5_ScreenMessage(const char *caption,const char *msg)
{
    MZ5_Frame(caption);
    GRRLIB_Rectangle(47,131,548,230,MZ_PANEL,true);
    PrintFormat(DEFAULT_SIZE,MZ_TEXT,63,176,"%.41s",caption);
    PrintFormat(13,MZ_MUTED,63,240,"%.67s",msg?msg:"");
    MZ5_RenderFooter("A Confirmar   B Voltar");
}
static bool MZ5_Confirm(const char *caption,const char *message)
{
    for(;;){
        MZ5_ScreenMessage(caption,message);
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))return false;
        if(FPAD_OK(0))return true;
    }
}
static bool MZ5_PNGInfo(const u8 *png,u32 size,u32 *w,u32 *h)
{
    if(!png||size<32||memcmp(png,"\x89PNG\r\n\x1a\n",8))return false;
    *w=((u32)png[16]<<24)|((u32)png[17]<<16)|((u32)png[18]<<8)|png[19];
    *h=((u32)png[20]<<24)|((u32)png[21]<<16)|((u32)png[22]<<8)|png[23];
    return (*w>=16&&*w<=1024&&*h>=16&&*h<=512);
}
static GRRLIB_texImg *MZ5_LoadBanner(const gameinfo *g)
{
    char id[7],path[192];FIL f;u8 *data;UINT rd=0;u32 size,w,h;
    GRRLIB_texImg *texture=NULL;
    if(!MZ_Id(g,id))return NULL;
    snprintf(path,sizeof(path),"%s:/apps/MaizoNintendont/banners/%s.png",
        GetRootDevice(),id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return NULL;
    size=(u32)f_size(&f);
    if(size<32||size>384*1024){f_close(&f);return NULL;}
    data=(u8*)malloc(size);
    if(!data){f_close(&f);return NULL;}
    if(f_read(&f,data,size,&rd)==FR_OK&&rd==size&&MZ5_PNGInfo(data,size,&w,&h))
        texture=GRRLIB_LoadTexturePNG(data);
    free(data);f_close(&f);return texture;
}
static void MZ5_GetTitle(const gameinfo *g,char *out,size_t max)
{
    char path[160],id[7],line[160]={0};FIL f;UINT rd=0;char ch;int i=0;
    if(!out||!max)return;
    snprintf(out,max,"%s",g->Name?g->Name:"GameCube");
    if(!MZ_Id(g,id))return;
    MZ5_Path(path,sizeof(path),"wiitdb.txt");
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    while(f_read(&f,&ch,1,&rd)==FR_OK&&rd==1){
        if(ch=='\r'||ch=='\n'){
            if(i>9&&memcmp(line,id,6)==0&&line[6]==' '&&line[7]=='='&&line[8]==' '){
                snprintf(out,max,"%.110s",line+9);break;
            }
            i=0;continue;
        }
        if(i<sizeof(line)-1){line[i++]=ch;line[i]=0;}
    }
    f_close(&f);
}
static void MZ5_DetailArt(const gameinfo *g)
{
    char id[7];
    GRRLIB_Rectangle(26,83,589,179,0x292A36FF,true);
    if(!mz5_banner)mz5_banner=MZ5_LoadBanner(g);
    if(mz5_banner)
       GRRLIB_DrawImg(26,83,mz5_banner,0,
           589.0f/mz5_banner->w,179.0f/mz5_banner->h,0xFFFFFFFF);
    else {
        GRRLIB_Rectangle(26,83,589,179,0x34323EFF,true);
        if(MZ_Id(g,id)){
            if(mz5_detail_cover){
                GRRLIB_DrawImg(465,89,mz5_detail_cover,0,
                    112.0f/mz5_detail_cover->w,
                    166.0f/mz5_detail_cover->h,0xFFFFFFFF);
            }
        }
    }
}
static void MZ5_GamePrefsMenu(const gameinfo *g);
static void MZ5_SavesMenu(const gameinfo *g);
static bool MZ5_Details(const gameinfo *g)
{
    char id[7]={0},region[20],name[128];
    int focus=0;
    MZ5_Init();MZ_Id(g,id);
    MZ5_GetTitle(g,name,sizeof(name));
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    mz5_detail_cover=MZ_LoadCover(g);
    for(;;){
        MZ5_Frame(MZ_T("DETALHES","GAME DETAILS","DETALLES"));
        MZ5_DetailArt(g);
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,43,105,"%.30s",name);
        snprintf(region,sizeof(region),"%s",id[3]=='P'?"PAL":id[3]=='E'?"NTSC-U":id[3]=='J'?"NTSC-J":"Auto");
        PrintFormat(13,MZ_TEXT,43,147,"ID %.6s  |  %s",id,region);
        PrintFormat(13,MZ_MUTED,43,180,"GameCube  |  %s",UseSD?"SD":"USB");
        GRRLIB_Rectangle(27,282,589,94,0x24262EFF,true);
        {
            const char *titles[4]={"JOGAR","CONFIGURAR","SAVES","FAVORITO"};
            int i;
            for(i=0;i<4;i++){
                int x=40+i*143;
                GRRLIB_Rectangle(x,299,130,59,focus==i?0x6B5487FF:0x383943FF,true);
                PrintFormat(12,MZ_TEXT,x+13,323,"%s",titles[i]);
            }
        }
        MZ5_RenderFooter("A Selecionar   B Voltar   ESQ/DIR Escolher");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Right(0))focus=(focus+1)%4;
        if(FPAD_Left(0))focus=(focus+3)%4;
        if(FPAD_OK(0)){
            if(focus==0){if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
                if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
                return true;}
            if(focus==1)MZ5_GamePrefsMenu(g);
            if(focus==2)MZ5_SavesMenu(g);
            if(focus==3)MZ5_Favorite(g);
        }
    }
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
    return false;
}
/* Per-game preferences use separate files; original global config is saved
 * before application, and kernel sees normal, supported NIN_CFG flags. */
#define MZ5_PROFILE_MAGIC 0x4D5A5035u
typedef struct {u32 magic;u8 values[8];u8 pad[4];} MZ5_Profile;
static void MZ5_ProfilePath(const gameinfo *g,char *p,size_t n)
{
    char id[7]={0};
    MZ_Id(g,id);
    snprintf(p,n,"%s:/apps/MaizoNintendont/profiles/%s.cfg",GetRootDevice(),id);
}
static void MZ5_ReadProfile(const gameinfo *g,MZ5_Profile *cfg)
{
    FIL f;char path[192];UINT rd=0;int i;
    memset(cfg,0,sizeof(*cfg));cfg->magic=MZ5_PROFILE_MAGIC;
    if(!MZ_Id(g,path))return;
    MZ5_ProfilePath(g,path,sizeof(path));
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    {
        MZ5_Profile tmp;
        if(f_size(&f)==sizeof(tmp)&&f_read(&f,&tmp,sizeof(tmp),&rd)==FR_OK
           &&rd==sizeof(tmp)&&tmp.magic==MZ5_PROFILE_MAGIC){
            for(i=0;i<8;i++)if(tmp.values[i]<=((i==4)?5:2))
                cfg->values[i]=tmp.values[i];
        }
    }
    f_close(&f);
}
static void MZ5_WriteProfile(const gameinfo *g,const MZ5_Profile *cfg)
{
    FIL f;char path[192];UINT wr=0;
    MZ5_Dir();MZ5_ProfilePath(g,path,sizeof(path));
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,cfg,sizeof(*cfg),&wr);f_close(&f);
    }
}
static const char *MZ5_PrefValue(const MZ5_Profile *p,int i)
{
    static const char *videos[]={"Padrao","PAL50","PAL60","NTSC","MPAL","Sem force"};
    if(i==4)return videos[p->values[i]<=5?p->values[i]:0];
    return p->values[i]==0?"Padrao":p->values[i]==1?"Ligado":"Desligado";
}
static void MZ5_GamePrefsMenu(const gameinfo *g)
{
    static const char *labels[]={
        "Widescreen","Progressivo","Memory Card emulado","Cheats",
        "Video (PAL/NTSC/MPAL)","Controle nativo","BBA Emulation","Skip IPL"};
    MZ5_Profile cfg;int focus=0,i;
    char id[7];if(!MZ_Id(g,id))return;
    MZ5_ReadProfile(g,&cfg);
    for(;;){
        MZ5_Frame("CONFIGURACOES DESTE JOGO");
        PrintFormat(14,MZ_MUTED,30,78,"%.35s [%.6s]",g->Name,id);
        for(i=0;i<8;i++){
            int y=114+i*38;
            GRRLIB_Rectangle(28,y,584,35,focus==i?0x50445FFF:MZ_PANEL,true);
            PrintFormat(12,MZ_TEXT,40,y+7,"%s",labels[i]);
            PrintFormat(12,MZ_ACCENT,413,y+7,"%s",MZ5_PrefValue(&cfg,i));
        }
        PrintFormat(12,MZ_MUTED,35,418,"A/ESQ/DIR altera  |  X restaura padroes");
        MZ5_RenderFooter("B Salvar/voltar    X Restaurar preferencias globais");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0)){MZ5_WriteProfile(g,&cfg);break;}
        if(FPAD_Down(0))focus=(focus+1)%8;
        if(FPAD_Up(0))focus=(focus+7)%8;
        if(FPAD_X(0)){
            if(MZ5_Confirm("Restaurar padrao?","Usar configuracoes globais do Nintendont?")){
                memset(cfg.values,0,sizeof(cfg.values));MZ5_WriteProfile(g,&cfg);
            }
        }
        if(FPAD_OK(0)||FPAD_Right(0)){
            cfg.values[focus]=(cfg.values[focus]+1)%((focus==4)?6:3);
            MZ5_WriteProfile(g,&cfg);
        }else if(FPAD_Left(0)){
            cfg.values[focus]=(cfg.values[focus]+((focus==4)?5:2))%((focus==4)?6:3);
            MZ5_WriteProfile(g,&cfg);
        }
    }
}
static void MZ5_ApplyTriState(u32 *bits,u32 flag,u8 state)
{
    if(state==1)*bits|=flag;
    if(state==2)*bits&=~flag;
}
void MZ5_ApplyGamePreferences(void)
{
    MZ5_Profile cfg;gameinfo g;char path[192];
    FIL f;UINT rd=0;
    if(!mz5_selected_id[0])return;
    memset(&g,0,sizeof(g));memcpy(g.ID,mz5_selected_id,6);
    MZ5_ProfilePath(&g,path,sizeof(path));
    memset(&cfg,0,sizeof(cfg));
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    if(f_size(&f)!=sizeof(cfg)||f_read(&f,&cfg,sizeof(cfg),&rd)!=FR_OK
       ||rd!=sizeof(cfg)||cfg.magic!=MZ5_PROFILE_MAGIC){
        f_close(&f);return;
    }
    f_close(&f);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_FORCE_WIDE,cfg.values[0]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_FORCE_PROG,cfg.values[1]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_MEMCARDEMU,cfg.values[2]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_CHEATS,cfg.values[3]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_NATIVE_SI,cfg.values[5]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_BBA_EMU,cfg.values[6]);
    MZ5_ApplyTriState(&ncfg->Config,NIN_CFG_SKIP_IPL,cfg.values[7]);
    if(cfg.values[4]>0 && cfg.values[4]<=5){
        static const u32 video_modes[]={0,NIN_VID_FORCE_PAL50,
            NIN_VID_FORCE_PAL60,NIN_VID_FORCE_NTSC,NIN_VID_FORCE_MPAL,0};
        ncfg->VideoMode&=~(NIN_VID_MASK|NIN_VID_FORCE_MASK);
        if(cfg.values[4]!=5){
            ncfg->VideoMode|=NIN_VID_FORCE|video_modes[cfg.values[4]];
        }else ncfg->VideoMode|=NIN_VID_NONE;
    }
    DCFlushRange((void*)ncfg,sizeof(NIN_CFG));
}
static void MZ5_OnSelectedGame(const gameinfo *g)
{
    char id[7];MZ5_AddRecent(g);
    if(MZ_Id(g,id))memcpy(mz5_selected_id,id,7);
    else mz5_selected_id[0]=0;
}
static bool MZ5_Copy(const char *from,const char *to)
{
    FIL src,dst;UINT rd=0,wr=0;FRESULT result;u32 remaining;
    u8 *buffer;
    if(!strcmp(from,to))return false;
    if(f_open_char(&src,from,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return false;
    remaining=(u32)f_size(&src);
    if(remaining==0||remaining>MZ5_MAX_COPY){f_close(&src);return false;}
    buffer=(u8*)malloc(16384);
    if(!buffer){f_close(&src);return false;}
    if(f_open_char(&dst,to,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK){
        free(buffer);f_close(&src);return false;
    }
    while(remaining){
        UINT n=(remaining>16384)?16384:(UINT)remaining;
        result=f_read(&src,buffer,n,&rd);
        if(result!=FR_OK||rd!=n)break;
        result=f_write(&dst,buffer,n,&wr);
        if(result!=FR_OK||wr!=n)break;
        remaining-=n;
    }
    f_close(&dst);f_close(&src);free(buffer);
    FlushDevices();
    return remaining==0;
}
static void MZ5_SavePaths(const gameinfo *g,char *src,char *dst,char *pre)
{
    char id[7]={0},base[12]={0};
    if(!MZ_Id(g,id)){src[0]=dst[0]=pre[0]=0;return;}
    if(ncfg->Config & NIN_CFG_MC_MULTI)
        snprintf(base,sizeof(base),"ninmem%s",(id[3]=='J'||id[3]=='K')?"j":"");
    else snprintf(base,sizeof(base),"%.4s",id);
    snprintf(src,192,"%s:/saves/%s.raw",GetRootDevice(),base);
    snprintf(dst,192,"%s:/apps/MaizoNintendont/backups/%s.raw",GetRootDevice(),base);
    snprintf(pre,192,"%s:/apps/MaizoNintendont/backups/%s.prerestore",GetRootDevice(),base);
}
static u32 MZ5_Filesize(const char *path)
{
    FIL f;u32 n=0;
    if(!path||!path[0])return 0;
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK) {
        n=(u32)f_size(&f);f_close(&f);
    }
    return n;
}
static void MZ5_SavesMenu(const gameinfo *g)
{
    char path[192],backup[192],pre[192];
    char status[120]="";int focus=0;u32 size;
    MZ5_SavePaths(g,path,backup,pre);
    if(!path[0])return;
    for(;;) {
        size=MZ5_Filesize(path);
        MZ5_Frame("GERENCIADOR DE MEMORY CARDS");
        GRRLIB_Rectangle(26,90,589,287,MZ_PANEL,true);
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,46,108,"%.35s",g->Name);
        PrintFormat(13,MZ_MUTED,46,149,"%.68s",path);
        PrintFormat(13,MZ_TEXT,46,175,"Arquivo: %lu KB  | Backup: %s",
            (unsigned long)(size/1024),MZ5_Filesize(backup)?"Encontrado":"Ausente");
        GRRLIB_Rectangle(43,212,250,58,focus==0?0x524462FF:MZ_CARD,true);
        GRRLIB_Rectangle(308,212,270,58,focus==1?0x524462FF:MZ_CARD,true);
        PrintFormat(13,MZ_TEXT,55,235,"CRIAR BACKUP");
        PrintFormat(13,MZ_TEXT,322,235,"RESTAURAR BACKUP");
        PrintFormat(12,MZ_ACCENT,47,301,"%.72s",status);
        MZ5_RenderFooter("A Confirmar   B Voltar   ESQ/DIR Escolher");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Left(0)||FPAD_Right(0))focus^=1;
        if(FPAD_OK(0)){
            if(focus==0){
                if(!size)snprintf(status,sizeof(status),"Save nao encontrado.");
                else if(MZ5_Filesize(backup) &&
                        !MZ5_Confirm("Substituir backup?","Backup anterior sera substituido.")){}
                else{
                    MZ5_Dir();
                    snprintf(status,sizeof(status),"%s",MZ5_Copy(path,backup)?
                        "Backup criado com sucesso.":"Falha ao copiar (disco/espaco).");
                }
            }else{
                if(!MZ5_Filesize(backup))
                    snprintf(status,sizeof(status),"Nao existe backup para restaurar.");
                else if(MZ5_Confirm("Restaurar save?","O save atual sera substituido. Continue?")){
                    MZ5_Dir();
                    if(size&&!MZ5_Copy(path,pre))
                        snprintf(status,sizeof(status),"Nao foi possivel guardar o save atual.");
                    else snprintf(status,sizeof(status),"%s",MZ5_Copy(backup,path)?
                        "Backup restaurado.":"Falha na restauracao. Confira o backup.");
                }
            }
        }
    }
}
static void MZ5_Storage(void)
{
    int focus=0;
    for(;;){
        int d;const char *name[2]={"SD","USB"};
        MZ5_Frame(MZ_T("ARMAZENAMENTO","STORAGE","ALMACENAMIENTO"));
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,35,87,"Gerenciador de armazenamento");
        for(d=0;d<2;d++){
            char path[12];DIR dir;FRESULT state;
            DWORD free_clusters=0;FATFS *fs=NULL;
            WCHAR root[5];
            u64 free_mib=0;
            snprintf(path,sizeof(path),"%s:/",d?"usb":"sd");
            root[0]=d?'u':'s';root[1]=d?'s':'d';
            root[2]=d?'b':':';root[3]=d?':':0;root[4]=0;
            state=f_opendir_char(&dir,path);
            if(state==FR_OK)f_closedir(&dir);
            if(state==FR_OK&&f_getfree(root,&free_clusters,&fs)==FR_OK && fs)
                free_mib=((u64)free_clusters*(u64)fs->csize*512u)/(1024u*1024u);
            GRRLIB_Rectangle(35,152+d*106,570,87,
                focus==d?0x4B415EFF:MZ_PANEL,true);
            PrintFormat(DEFAULT_SIZE,MZ_TEXT,55,165+d*106,"%s",name[d]);
            PrintFormat(13,MZ_MUTED,55,194+d*106,"%s  |  %llu MiB livres",
                state==FR_OK?"Montado":"Nao acessivel",free_mib);
        }
        MZ5_RenderFooter("A Atualizar biblioteca / Selecionar   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0)||FPAD_Up(0))focus^=1;
        if(FPAD_OK(0)){
            u32 old=ncfg->Config;
            if(focus==0)ncfg->Config&=~NIN_CFG_USB;
            else ncfg->Config|=NIN_CFG_USB;
            UseSD=(focus==0);
            if(old!=ncfg->Config)MZ_RootCheck();
            MZ5_Reload();
            mz5_refresh=true;
            break;
        }
    }
}
static void MZ5_Diagnostics(void)
{
    for(;;){
        char cfg_path[160];
        FIL f;bool present=false;
        MZ5_Frame("DIAGNOSTICO USB / HID");
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,34,90,"Controles e dispositivos");
        GRRLIB_Rectangle(30,130,578,257,MZ_PANEL,true);
        PrintFormat(14,MZ_TEXT,45,146,"Ultimo HID VID: %04lX   PID: %04lX",
            (unsigned long)MaizoHID_VID,(unsigned long)MaizoHID_PID);
        PrintFormat(13,MZ_MUTED,45,185,"Config HID: %s (%lu bytes)",
           MaizoHID_ConfigStatus==1?"Encontrada":
           MaizoHID_ConfigStatus==2?"Nao encontrada":
           MaizoHID_ConfigStatus==3?"Muito grande":"Ainda nao consultada",
           (unsigned long)MaizoHID_ConfigBytes);
        snprintf(cfg_path,sizeof(cfg_path),"%s:/controllers/%04lX_%04lX.ini",
            GetRootDevice(),(unsigned long)MaizoHID_VID,
            (unsigned long)MaizoHID_PID);
        if(f_open_char(&f,cfg_path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
            present=true;f_close(&f);
        }
        PrintFormat(12,MZ_MUTED,45,219,"INI do dispositivo: %s",
            present?"Presente":"Nao localizado neste armazenamento");
        PrintFormat(12,MZ_MUTED,45,258,
            "Botoes HID/GC detectados (hex): %04lX",
            (unsigned long)FPAD_MaizoRawButtons());
        PrintFormat(12,MZ_MUTED,45,302,
            "Obs: controles nao reconhecidos exigem suporte no driver.");
        PrintFormat(12,MZ_ACCENT,45,348,"Ligue e aperte botoes para testar.");
        MZ5_RenderFooter("B Voltar   |   Diagnostico apenas leitura");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
}

static const char *MZ5_KeyName(u32 key)
{
    switch(key){
        case 0: return "Padrao";
        case PAD_BUTTON_A: return "Botao A";
        case PAD_BUTTON_B: return "Botao B";
        case PAD_BUTTON_X: return "Botao X";
        case PAD_BUTTON_Y: return "Botao Y";
        case PAD_BUTTON_UP: return "Seta cima";
        case PAD_BUTTON_DOWN: return "Seta baixo";
        case PAD_BUTTON_LEFT: return "Seta esquerda";
        case PAD_BUTTON_RIGHT: return "Seta direita";
        case PAD_BUTTON_START: return "START";
        default: return "Outro botao";
    }
}
static void MZ5_Keymapper(void)
{
    static const char *labels[]={"Cima","Baixo","Esquerda","Direita",
        "Confirmar (A)","Voltar (B)","Detalhes (X)","Menu (Y)"};
    int focus=0,i,armed=0,release=0;char status[90]="";
    MZ5_MapperRead();
    for(;;){
        MZ5_Frame("KEYMAPPER VISUAL / CONTROLES");
        PrintFormat(13,MZ_MUTED,30,83,"1. Escolha acao  2. Pressione botao");
        PrintFormat(12,MZ_ACCENT,458,83,"Perfil %d/3",mz5_map_profile+1);
        for(i=0;i<8;i++){
            int y=117+i*34;
            GRRLIB_Rectangle(30,y,581,32,focus==i?0x4A3D5EFF:MZ_PANEL,true);
            PrintFormat(13,MZ_TEXT,46,y+7,"%s",labels[i]);
            PrintFormat(12,MZ_ACCENT,447,y+8,"%s",
               MZ5_KeyName(FPAD_MaizoGetMap(i)));
        }
        PrintFormat(12,MZ_MUTED,30,393,
            "START permanece padrao. Resgate: START+L+R.");
        PrintFormat(12,MZ_ACCENT,30,414,"%.73s",status);
        MZ5_RenderFooter(armed?"PRESSIONE UM BOTAO FISICO":
            "A Mapear   X Padrao   Y Perfil   B Sair");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(armed){
            u32 raw=FPAD_MaizoRawButtons();
            if(!release){if(!raw)release=1;continue;}
            if(raw){
                u32 button=raw & (0u-raw);
                /* Keep all actions independently configurable; Start is fixed. */
                if(button && button<=0x8000u){
                    FPAD_MaizoSetMap(focus,button);
                    MZ5_MapperWrite();
                    snprintf(status,sizeof(status),"%s: configurado!",
                        labels[focus]);
                }
                armed=0;release=0;
            }
            continue;
        }
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))focus=(focus+7)%8;
        if(FPAD_Down(0))focus=(focus+1)%8;
        if(FPAD_Y(0)){
            mz5_map_profile=(mz5_map_profile+1)%3;
            FPAD_MaizoResetMaps();
            mz5_mapper_loaded=0;
            MZ5_MapperRead();
            snprintf(status,sizeof(status),"Perfil %d ativo",mz5_map_profile+1);
        }
        if(FPAD_X(0)){
            if(MZ5_Confirm("Restaurar mapeamento?","Voltar aos botoes padrao do controle?")){
                FPAD_MaizoResetMaps();MZ5_MapperWrite();
            }
        }
        if(FPAD_OK(0)){armed=1;release=0;}
    }
}
static bool MZ5_MetadataDownload(void)
{
    const char *url="https://www.gametdb.com/wiitdb.txt?LANG=PT";
    u8 *data=NULL;unsigned int code=0,len=0;char path[192];
    FIL f;UINT wr=0;bool ok=false;
    if(net_init()<0)return false;
    ssl_init();
    if(http_request(url,MZ5_MAX_METADATA)&&
       http_get_result(&code,&data,&len)&&code==200&&data&&
       len>30&&len<MZ5_MAX_METADATA &&
       (memcmp(data,"TITLES",6)==0||data[0]=='#')){
        MZ5_Dir();MZ5_Path(path,sizeof(path),"wiitdb.txt");
        if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
            if(f_write(&f,data,len,&wr)==FR_OK && wr==len)ok=true;
            f_close(&f);
        }
    }
    if(data)free(data);
    net_deinit();
    return ok;
}
static void MZ5_Search(void)
{
    static const char keys[]="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    int focus=0;
    for(;;){
        int i;
        MZ5_Frame("PESQUISAR JOGOS");
        PrintFormat(DEFAULT_SIZE,MZ_TEXT,29,86,"Digite parte do nome");
        GRRLIB_Rectangle(27,127,584,48,0x32323FFF,true);
        PrintFormat(DEFAULT_SIZE,MZ_ACCENT,42,141,"%s_",mz5_query);
        for(i=0;i<36;i++){
            int x=52+(i%9)*60,y=192+(i/9)*50;
            GRRLIB_Rectangle(x-3,y-3,47,39,i==focus?0x705989FF:MZ_PANEL,true);
            PrintFormat(DEFAULT_SIZE,MZ_TEXT,x+11,y+7,"%c",keys[i]);
        }
        MZ5_RenderFooter("A Digitar  X Apagar  Y Limpar  B Aplicar  START Sair");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Y(0))mz5_query[0]=0;
        if(FPAD_X(0)){int n=strlen(mz5_query);if(n)mz5_query[n-1]=0;}
        if(FPAD_Up(0))focus=(focus+27)%36;
        if(FPAD_Down(0))focus=(focus+9)%36;
        if(FPAD_Left(0))focus=(focus+35)%36;
        if(FPAD_Right(0))focus=(focus+1)%36;
        if(FPAD_OK(0)){
            size_t n=strlen(mz5_query);
            if(n<sizeof(mz5_query)-1){mz5_query[n]=keys[focus];mz5_query[n+1]=0;}
        }
    }
    MZ_ReleaseTextures();
}

static void MZ5_CollectionToggle(const gameinfo *g,int k)
{
    char id[7],file[48];int i,j;
    if(k<0||k>=3||!MZ_Id(g,id))return;
    for(i=0;i<mz5_collection_n[k];i++){
        if(!strcmp(mz5_collection[k][i],id)){
            for(j=i;j<mz5_collection_n[k]-1;j++)
                memcpy(mz5_collection[k][j],mz5_collection[k][j+1],7);
            mz5_collection_n[k]--;
            snprintf(file,sizeof(file),"collection%d.txt",k+1);
            MZ5_ListWrite(file,mz5_collection[k],mz5_collection_n[k]);
            return;
        }
    }
    if(mz5_collection_n[k]<MZ5_MAX_FAVORITES)
        memcpy(mz5_collection[k][mz5_collection_n[k]++],id,7);
    snprintf(file,sizeof(file),"collection%d.txt",k+1);
    MZ5_ListWrite(file,mz5_collection[k],mz5_collection_n[k]);
}
static void MZ5_CollectionMenu(const gameinfo *g)
{
    const char *actions[]={
        "Ver Colecao 1","Ver Colecao 2","Ver Colecao 3",
        "Adicionar/remover da Colecao 1",
        "Adicionar/remover da Colecao 2",
        "Adicionar/remover da Colecao 3",
        "Exibir todos os jogos","Voltar"};
    int focus=0,i;
    for(;;){
        MZ5_Frame("COLECOES DE JOGOS");
        PrintFormat(13,MZ_MUTED,32,80,"Organize os jogos em ate 3 colecoes personalizadas");
        for(i=0;i<8;i++){
            int y=112+i*39;
            GRRLIB_Rectangle(29,y,585,36,focus==i?0x50415FFF:MZ_PANEL,true);
            PrintFormat(12,MZ_TEXT,42,y+10,"%.43s",actions[i]);
        }
        MZ5_RenderFooter("A Escolher   B Voltar   D-PAD Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0))focus=(focus+1)%8;
        if(FPAD_Up(0))focus=(focus+7)%8;
        if(FPAD_OK(0)){
            if(focus<3){mz5_filter=3+focus;MZ_ReleaseTextures();break;}
            if(focus<6 && g)MZ5_CollectionToggle(g,focus-3);
            if(focus==6){mz5_filter=0;MZ_ReleaseTextures();break;}
            if(focus==7)break;
        }
    }
}
static void MZ5_QuickMenu(const gameinfo *gi,int count,int selected)
{
    static const char *items[]={"Pesquisar jogos","Todos os jogos",
        "Favoritos","Recentes","Adicionar/remover favorito","Gerenciador de capas",
        "Baixar metadados (titulos)","Saves do jogo","USB / SD e atualizar",
        "Diagnostico USB / HID","Keymapper intuitivo","Modo CRT",
        "Modo seguro","Interface / Idiomas","Colecoes","Voltar"};
    int focus=0,i;
    MZ5_Init();
    for(;;){
        MZ5_Frame("MENU MAIZON / OPCOES");
        PrintFormat(12,MZ_MUTED,35,77,"Gerenciamento completo - Nintendont original");
        for(i=0;i<16;i++){
            int column=i>=8?1:0;
            int row=i%8,y=108+row*40,x=column?324:28;
            GRRLIB_Rectangle(x,y,286,37,focus==i?0x50415FFF:MZ_PANEL,true);
            PrintFormat(12,MZ_TEXT,x+8,y+11,"%.33s",items[i]);
        }
        MZ5_RenderFooter("A Selecionar   B Voltar   D-PAD Navegar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))focus=(focus+15)%16;
        if(FPAD_Down(0))focus=(focus+1)%16;
        if(FPAD_Left(0)||FPAD_Right(0))focus=(focus+8)%15;
        if(!FPAD_OK(0))continue;
        if(focus==0){MZ5_Search();break;}
        if(focus>=1&&focus<=3) {
            mz5_filter=focus==1?0:focus-1;MZ_ReleaseTextures();break;
        }
        if(focus==4 && selected>=0 && selected<count)
            MZ5_Favorite(&gi[selected]);
        if(focus==5)MZ_CoverMenu(gi,count);
        if(focus==6){
            MZ5_ScreenMessage("BAIXAR METADADOS",
                "Consultando GameTDB (titulos em portugues)...");
            GRRLIB_Render();ClearScreen();
            if(!MZ5_MetadataDownload())
                MZ5_Confirm("Download falhou","Verifique a rede. Dados anteriores mantidos.");
            else MZ5_Confirm("Metadados salvos","Titulos GameTDB armazenados localmente.");
        }
        if(focus==7 && selected>=0 && selected<count)MZ5_SavesMenu(&gi[selected]);
        if(focus==8){MZ5_Storage();break;}
        if(focus==9)MZ5_Diagnostics();
        if(focus==10)MZ5_Keymapper();
        if(focus==11){mz5_crt=!mz5_crt;MZ5_SaveDisplay();}
        if(focus==12) {
            mz5_safe=!mz5_safe;
            if(mz5_safe){mz_cover_enabled=0;MZ_SavePref();MZ_ReleaseTextures();}
            MZ5_SaveDisplay();
        }
        if(focus==13){MZ_OptionsUi(gi,count);}
        if(focus==14)MZ5_CollectionMenu(
            selected>=0&&selected<count?&gi[selected]:NULL);
        if(focus==15)break;
    }
}
/* Restore the selected original device view after switching SD/USB.
 * Caller owns the on-stack game list and must free existing entries. */
static void MZ5_ResetDeviceState(void)
{
    mz5_loaded=0;mz5_mapper_loaded=0;MZ_ReleaseTextures();
    if(mz5_banner){GRRLIB_FreeTexture(mz5_banner);mz5_banner=NULL;}
    if(mz5_detail_cover){GRRLIB_FreeTexture(mz5_detail_cover);mz5_detail_cover=NULL;}
}
#endif /* MAIZO_V05_IMPL */
