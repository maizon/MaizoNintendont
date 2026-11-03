/* Maizo v1.0 "Aurora": launcher visual redesign (UI only).
 *
 * Flat, minimal, console-dashboard look (Switch / Aurora style):
 *  - no heavy frames; soft shadows, rounded surfaces, one accent colour
 *  - Home: big title, chips, bottom carousel with a glowing focused cover
 *  - Library: text rail (filters / tools) + clean cover grid + scroll bar
 *  - every sub-menu inherits the look through MZ6_Panel / MZ6_Pill
 *
 * Same GX/GRRLIB primitives as before (filled rectangles with alpha).
 * No new textures, no per-frame animation loop, no kernel/HID changes.
 * Section markers are consumed by tools/integrate_v10_aurora.py.
 */

/*@@EARLY@@*/
#define MZ10_INK   0xF4F6FBFFu
#define MZ10_SOFT  0xC4CAD8FFu
#define MZ10_DIM   0x8B93A7FFu
#define MZ10_SURF  0x1A1F2EFFu
#define MZ10_LINE  0x2D3447FFu

static u32 MZ10_Alpha(u32 c,u32 a)
{
    return (c&0xFFFFFF00u)|(a&0xFFu);
}
static u32 MZ10_Mix(u32 a,u32 b,int pct)
{
    int ar=(int)((a>>24)&255u),ag=(int)((a>>16)&255u),ab=(int)((a>>8)&255u);
    int br=(int)((b>>24)&255u),bg=(int)((b>>16)&255u),bb=(int)((b>>8)&255u);
    if(pct<0)pct=0;
    if(pct>100)pct=100;
    return RGBA(ar+(br-ar)*pct/100,ag+(bg-ag)*pct/100,
                ab+(bb-ab)*pct/100,255);
}
/* Rounded rectangle (radius ~3px) from five non-overlapping rectangles,
 * so translucent colours blend exactly once. */
static void MZ10_Round(int x,int y,int w,int h,u32 c)
{
    if(w<8||h<8){
        GRRLIB_Rectangle(x,y,w,h,c,true);
        return;
    }
    GRRLIB_Rectangle(x+3,y,w-6,h,c,true);
    GRRLIB_Rectangle(x+1,y+1,2,h-2,c,true);
    GRRLIB_Rectangle(x+w-3,y+1,2,h-2,c,true);
    GRRLIB_Rectangle(x,y+3,1,h-6,c,true);
    GRRLIB_Rectangle(x+w-1,y+3,1,h-6,c,true);
}
static void MZ10_VGrad(int x,int y,int w,int h,u32 a,u32 b,int steps)
{
    int i;
    for(i=0;i<steps;i++){
        int y0=y+h*i/steps,y1=y+h*(i+1)/steps;
        GRRLIB_Rectangle(x,y0,w,y1-y0+1,
            MZ10_Mix(a,b,steps>1?i*100/(steps-1):0),true);
    }
}
static void MZ6_Panel(int x,int y,int w,int h,bool selected)
{
    u32 ac=MZ8_AccentColor();
    MZ10_Round(x,y+3,w,h,0x00000048u);
    MZ10_Round(x-1,y-1,w+2,h+2,selected?ac:MZ10_LINE);
    MZ10_Round(x,y,w,h,selected?MZ10_Mix(MZ10_SURF,ac,20):MZ10_SURF);
}
static void MZ6_Pill(int x,int y,int w,int h,const char *label,bool selected)
{
    MZ6_Panel(x,y,w,h,selected);
    PrintFormat(12,selected?MZ10_INK:MZ10_SOFT,
        x+12,y+((h-13)/2),"%.23s",label);
}

/*@@LATE@@*/
static void MZ8_LoadPadProfile(void);

static void MZ10_Background(void)
{
    u32 ac=MZ8_AccentColor();
    int i;
    if(mz8_theme==0)
        MZ10_VGrad(0,0,640,480,0x10131CFFu,0x1B2133FFu,16);
    else if(mz8_theme==1)
        MZ10_VGrad(0,0,640,480,0x0F1A26FFu,0x1A2C3FFFu,16);
    else
        MZ10_VGrad(0,0,640,480,0x050608FFu,0x0D0F15FFu,16);
    /* aurora: accent tint fading out from the top edge */
    for(i=0;i<8;i++)
        GRRLIB_Rectangle(0,i*32,640,32,MZ10_Alpha(ac,(u32)(26-i*3)),true);
}
static void MZ10_Header(const char *page)
{
    u32 ac=MZ8_AccentColor();
    MZ10_Round(20,12,30,30,ac);
    MZ10_Round(22,14,26,26,0x10131CFFu);
    MZ7_Icon(0,25,17,20);
    PrintFormat(18,MZ10_INK,62,9,"MAIZO");
    PrintFormat(11,MZ10_DIM,63,33,"%.26s",page?page:"");
    MZ10_Round(552,14,68,26,0xFFFFFF16u);
    PrintFormat(12,ac,UseSD?578:573,20,"%s",UseSD?"SD":"USB");
}
static void MZ5_RenderFooter(const char *hint)
{
    GRRLIB_Rectangle(0,442,640,38,0x090B11F0u,true);
    GRRLIB_Rectangle(0,442,640,1,0x2A3144FFu,true);
    if(hint&&*hint)PrintFormat(12,MZ10_SOFT,18,455,"%.93s",hint);
}
static void MZ7_FooterControls(void)
{
    int i;
    static const char *actions[]={"Jogar","Opcoes","Inic./Bib.","Config."};
    static const int buttons[]={0,2,3,1};
    MZ5_RenderFooter("");
    for(i=0;i<4;i++){
        int x=19+i*155;
        MZ7_ButtonBadge(x,448,buttons[i]);
        PrintFormat(12,MZ10_SOFT,x+39,455,"%s",actions[i]);
    }
}
static void MZ5_Frame(const char *page)
{
    MZ8_LoadVisual();
    MZ8_LoadPadProfile();
    MZ10_Background();
    MZ10_Header(page);
    GRRLIB_Rectangle(0,442,640,38,0x090B11F0u,true);
}
static void MZ5_Card(int x,int y,int w,int h,bool selected)
{
    MZ6_Panel(x,y,w,h,selected);
}

/* ---- cover tile -------------------------------------------------- */
typedef struct {
    GRRLIB_texImg *tex;
    bool on,fav,focused;
    const char *name;
} MZ10_Tile;

static void MZ10_Cover(const MZ10_Tile *t,int x,int y,int w,int h)
{
    u32 ac=MZ8_AccentColor();
    MZ10_Round(x+2,y+6,w,h,0x00000070u);
    if(t->focused){
        MZ10_Round(x-8,y-8,w+16,h+16,MZ10_Alpha(ac,0x1Cu));
        MZ10_Round(x-5,y-5,w+10,h+10,MZ10_Alpha(ac,0x44u));
        MZ10_Round(x-2,y-2,w+4,h+4,ac);
    }
    if(t->tex&&t->tex->w&&t->tex->h)
        GRRLIB_DrawImg(x,y,t->tex,0,(float)w/t->tex->w,
            (float)h/t->tex->h,0xFFFFFFFF);
    else MZ_DrawFallback(x,y,w,h);
    if(!t->focused)GRRLIB_Rectangle(x,y,w,h,0x0A0C1250u,true);
    if(t->fav){
        MZ10_Round(x+w-18,y+6,12,12,0x0A0C12C0u);
        GRRLIB_Rectangle(x+w-15,y+9,6,6,0xFF6B8AFFu,true);
    }
}

/* ---- Home ---------------------------------------------------------- */
static void MZ10_HomeHero(const char *title,const char *id,int focus,int n)
{
    u32 ac=MZ8_AccentColor();
    if(n<1){
        PrintFormat(15,MZ10_SOFT,95,228,
            "Nenhum jogo encontrado. Verifique /games.");
        return;
    }
    PrintFormat(24,MZ10_INK,34,68,"%s",title);
    MZ10_Round(34,110,82,22,MZ10_Alpha(ac,0x3Cu));
    PrintFormat(11,ac,45,115,"GAMECUBE");
    MZ10_Round(124,110,68,22,0xFFFFFF18u);
    PrintFormat(11,MZ10_SOFT,135,115,"%.6s",id?id:"");
    PrintFormat(11,MZ10_DIM,204,115,"%d / %d",focus+1,n);
}
/* t[0..4] = two left, focused (t[2]), two right.  offset: slide tween px. */
static void MZ10_HomeCards(const MZ10_Tile t[5],int offset,int gap,int scale)
{
    static const int order[5]={0,4,1,3,2}; /* far first, focused last */
    int fw=132*scale/100,fh=184*scale/100;
    int sw=108*scale/100,sh=151*scale/100;
    int k;
    for(k=0;k<5;k++){
        int slot=order[k],i=slot-2,d=(i<0)?-i:i,cx,w,h,dist;
        if(!t[slot].on)continue;
        w=(i==0)?fw:sw;
        h=(i==0)?fh:sh;
        dist=(fw/2+sw/2+gap)+(d>1?(d-1)*(sw+gap):0);
        cx=320+(i==0?0:(i<0?-dist:dist))+offset;
        MZ10_Cover(&t[slot],cx-w/2,396-h,w,h);
    }
}
static int MZ10_HomeStep(int scale,int gap)
{
    return (132*scale/100)/2+(108*scale/100)/2+gap;
}
static int MZ10_HomeGap(int spacing)
{
    int g=(spacing-150)/3+8;
    return g<8?8:(g>23?23:g);
}

/* ---- Library ------------------------------------------------------- */
typedef struct {
    MZ10_Tile tile[8];
    int cols,n,focus,first,per;
    const char *heading;
    int nav_area,nav_item,filter;
} MZ10_Lib;

static void MZ10_LibraryScene(const MZ10_Lib *L)
{
    static const char *const labels[8]={
        "Todos","Favoritos","Recentes","Colecoes",
        "USB / SD","Capas","Saves","Opcoes"};
    u32 ac=MZ8_AccentColor();
    int k,w,h=146,pitch,x0,pages,thumb,maxch;
    for(k=0;k<8;k++){
        int y=96+k*40+(k>=4?14:0);
        bool cursor=(L->nav_area&&L->nav_item==k);
        bool active=(k==0&&L->filter==0)||(k==1&&L->filter==1)||
                    (k==2&&L->filter==2)||(k==3&&L->filter>=3);
        if(cursor)MZ10_Round(14,y-8,120,30,MZ10_Mix(MZ10_SURF,ac,28));
        if(active)GRRLIB_Rectangle(18,y-3,3,18,ac,true);
        PrintFormat(13,cursor?MZ10_INK:(active?ac:(k>=4?MZ10_DIM:MZ10_SOFT)),
            30,y,"%s",labels[k]);
    }
    GRRLIB_Rectangle(22,254,104,1,MZ10_LINE,true);
    PrintFormat(16,MZ10_INK,160,62,"%.24s",L->heading?L->heading:"");
    PrintFormat(12,MZ10_DIM,566,66,"%d/%d",L->n?L->focus+1:0,L->n);
    if(L->cols==3){w=116;pitch=152;x0=182;maxch=18;}
    else{w=104;pitch=116;x0=166;maxch=16;}
    for(k=0;k<L->per&&k<8;k++){
        const MZ10_Tile *t=&L->tile[k];
        int x=x0+(k%L->cols)*pitch,y=96+(k/L->cols)*166;
        if(!t->on)continue;
        MZ10_Cover(t,x,y,w,h);
        PrintFormat(11,t->focused?MZ10_INK:MZ10_DIM,x,y+h+5,"%.*s",
            maxch,t->name?t->name:"");
    }
    if(L->n<1)PrintFormat(15,MZ10_SOFT,190,230,
        "Nenhum jogo nesta categoria.");
    pages=(L->per>0)?(L->n+L->per-1)/L->per:1;
    if(pages>1){
        thumb=332/pages;
        if(thumb<24)thumb=24;
        GRRLIB_Rectangle(632,96,3,332,0xFFFFFF14u,true);
        GRRLIB_Rectangle(632,96+(L->first/L->per)*((332-thumb)/(pages-1)),
            3,thumb,ac,true);
    }
}

/* ---- modal message -------------------------------------------------- */
static void MZ5_ScreenMessage(const char *caption,const char *msg)
{
    MZ5_Frame(caption);
    MZ6_Panel(60,150,520,180,false);
    PrintFormat(18,MZ10_INK,86,178,"%.41s",caption);
    PrintFormat(13,MZ10_SOFT,86,226,"%.67s",msg?msg:"");
    MZ5_RenderFooter("A Confirmar   B Voltar");
}