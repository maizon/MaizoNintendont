/* Maizo v0.9: UI-only transitions and direct screenshot preview.
 * No new texture caches, no GameCube runtime/kernel/IOS changes.
 * The same Wii GX/GRRLIB surface is used, capped to 8 render frames.
 */
#ifndef MAIZO_VISUAL_V09
#define MAIZO_VISUAL_V09
#define MZ9_FADE_FRAMES 8

static int mz9_visible_page=-1;
static int mz9_view_fade=0;
static int mz9_home_art_kind=2;

/* All overlay arithmetic is bounded. No frame buffer allocated. */
static unsigned int MZ9_FadeAlpha(int remaining)
{
    if(remaining<=0)return 0;
    if(remaining>MZ9_FADE_FRAMES)remaining=MZ9_FADE_FRAMES;
    return (unsigned int)(remaining*160/MZ9_FADE_FRAMES);
}
static int MZ9_ViewAnimating(void)
{
    return mz9_view_fade>0;
}
static void MZ9_DrawViewFade(int page)
{
    if(mz9_visible_page<0){
        mz9_visible_page=page;
        return; /* Do not animate first launch or restored session. */
    }
    if(mz9_visible_page!=page){
        mz9_visible_page=page;
        mz9_view_fade=MZ9_FADE_FRAMES;
    }
    if(mz9_view_fade>0){
        u32 color=RGBA(18,20,24,MZ9_FadeAlpha(mz9_view_fade));
        GRRLIB_Rectangle(0,63,640,379,color,true);
        mz9_view_fade--;
    }
}
/* Used only inside the already redrawing options/details menus. */
static void MZ9_DrawMenuFade(int *frames)
{
    if(!frames || *frames<=0)return;
    GRRLIB_Rectangle(0,63,640,379,
        RGBA(18,20,24,MZ9_FadeAlpha(*frames)),true);
    (*frames)--;
}
/* Screenshot is read once per modal, decoded through the existing bounded
 * PNG loader and freed before returning. No network calls in the input loop.
 */
static void MZ9_ScreenshotQuickView(const gameinfo *g)
{
    GRRLIB_texImg *tex=MZ8_LoadGalleryArt(g,4); /* screenshots/<ID>.png */
    for(;;){
        MZ5_Frame("GAMEPLAY / PRE-VISUALIZACAO");
        MZ6_Panel(31,85,578,327,false);
        if(tex&&tex->w&&tex->h){
            float sx=552.0f/tex->w,sy=292.0f/tex->h;
            float scale=(sx<sy)?sx:sy;
            float tw=tex->w*scale,th=tex->h*scale;
            GRRLIB_DrawImg(320-tw/2,249-th/2,tex,0,
                scale,scale,0xFFFFFFFF);
        }else{
            PrintFormat(13,MZ_MUTED,99,223,
                "Sem screenshot local: /screenshots/<GAMEID>.png");
        }
        MZ5_RenderFooter("A / B / START Voltar   PNG local, sem download");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_OK(0)||FPAD_Cancel(0)||FPAD_Start(0))break;
    }
    if(tex)GRRLIB_FreeTexture(tex);
}
#endif /* MAIZO_VISUAL_V09 */