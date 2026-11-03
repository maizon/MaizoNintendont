/* Maizo v0.8 original geometric button prompts, PNGs built by CairoSVG. */
#ifndef MAIZO_PAD_PROMPTS_V08
#define MAIZO_PAD_PROMPTS_V08
static GRRLIB_texImg *mz8_prompt_textures[5][4];
static int MZ8_PromptIcon(int x,int y,int action)
{
    static const u8 *const png[5][4]={
    {pad_gc_0_png,pad_gc_1_png,pad_gc_2_png,pad_gc_3_png},
    {pad_ps_0_png,pad_ps_1_png,pad_ps_2_png,pad_ps_3_png},
    {pad_xbox_0_png,pad_xbox_1_png,pad_xbox_2_png,pad_xbox_3_png},
    {pad_switch_0_png,pad_switch_1_png,pad_switch_2_png,pad_switch_3_png},
    {pad_generic_0_png,pad_generic_1_png,pad_generic_2_png,pad_generic_3_png}
    };
    int profile=mz7_pad;
    GRRLIB_texImg *t;
    if(profile<0||profile>4 || action<0||action>=4)return 0;
    if(!mz8_prompt_textures[profile][action])
        mz8_prompt_textures[profile][action]=
            GRRLIB_LoadTexturePNG(png[profile][action]);
    t=mz8_prompt_textures[profile][action];
    if(!t||!t->w||!t->h)return 0;
    GRRLIB_DrawImg(x+2,y-2,t,0,
        28.0f/t->w,28.0f/t->h,0xFFFFFFFF);
    return 1;
}
#endif
