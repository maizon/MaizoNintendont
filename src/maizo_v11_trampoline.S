/* Relocatable self-overwrite-safe PPC DOL copier.
 * Called only AFTER the loader filesystem/video have been shut down.
 * r3: MZ11_CopyTable at 0x93320000, destination sections never overlap
 * the 0x93300000-0x94000000 scratch region.
 */
.section .text
.balign 32
.global MZ11_PpcTrampolineStart
.global MZ11_PpcTrampolineEnd
.type MZ11_PpcTrampolineStart, @function
MZ11_PpcTrampolineStart:
    mr      31,3
    lwz     30,0(31)       /* entry */
    lwz     29,4(31)       /* argv struct pointer */
    lwz     28,8(31)       /* sizeof __argv */
    addi    31,31,16
.Lsegloop:
    lwz     4,0(31)
    cmpwi   4,0
    beq     .Largv
    lwz     5,4(31)
    lwz     6,8(31)
    mr      7,4
    mr      8,6
.Lcopy:
    cmpwi   8,0
    beq     .Lflush
    lbz     9,0(5)
    stb     9,0(7)
    addi    5,5,1
    addi    7,7,1
    addi    8,8,-1
    b       .Lcopy
.Lflush:
    rlwinm  10,4,0,0,26
    add     11,4,6
    addi    11,11,31
    rlwinm  11,11,0,0,26
.Lcache:
    cmplw   10,11
    bge     .Lnext
    dcbf    0,10
    sync
    icbi    0,10
    addi    10,10,32
    b       .Lcache
.Lnext:
    addi    31,31,16
    b       .Lsegloop
.Largv:
    addi    4,30,8
    mr      5,29
    mr      8,28
    mr      6,8
.Largcopy:
    cmpwi   8,0
    beq     .Largflush
    lbz     9,0(5)
    stb     9,0(4)
    addi    4,4,1
    addi    5,5,1
    addi    8,8,-1
    b       .Largcopy
.Largflush:
    addi    4,30,8
    rlwinm  10,4,0,0,26
    add     11,4,6
    addi    11,11,31
    rlwinm  11,11,0,0,26
.Largcache:
    cmplw   10,11
    bge     .Ljump
    dcbf    0,10
    sync
    icbi    0,10
    addi    10,10,32
    b       .Largcache
.Ljump:
    sync
    isync
    mtctr   30
    bctr
MZ11_PpcTrampolineEnd:
