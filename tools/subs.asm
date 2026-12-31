; English subtitles over RBOP.STR, DKG.STR and RISUTORA.STR (docs/re/graphics.md, D9).
; Code sits in vacated item-text space inside SLPS_026.37; tools/subs.py assembles it with
; CODE = its address and packs the three LZ-compressed cue bitmaps into the unused dummy
; overlays OVERLAY.GRP/{MSTATUS,MAGIC,OPTION}.BIN.
; All three movies are 320x240 24bpp: MDEC hands over 20 columns of 16x240 pixels a frame
; (48 bytes a row), and Blend draws the active cue into each column before LoadImage.
.psx
.create "subs.bin", CODE

PLAY        equ 0x80018F38    ; play_str(a0 filename, a1 skippable)
LOAD_MALLOC equ 0x8001AC30    ; load_file_malloc(a0 path) -> v0
MALLOC      equ 0x8001954C    ; malloc(a0 size) -> v0
FREE        equ 0x80019808    ; free(a0 ptr)
UNLZ        equ 0x8001E2A8    ; pandora_lz_decompress(a0 src, a1 dst)
VLC         equ 0x8006942C    ; DecDCTvlc
DEC_IN      equ 0x80068ED0    ; DecDCTin
LOADIMAGE   equ 0x8004D104    ; LoadImage(a0 rect, a1 column)
PLAYER      equ 0x800871B8    ; player state (+0x14 VLC bufs, +0x36 fill idx)

Start:                        ; replaces jal PLAY at 0x80013428 (DKG/RISUTORA) and 0x80013CD8 (rbop)
    addiu sp, sp, -40
    sw    ra, 16(sp)
    sw    s0, 20(sp)
    sw    s1, 24(sp)
    sw    s2, 28(sp)
    sw    s3, 32(sp)
    move  s0, a0
    move  s1, a1
    move  s3, zero
    lbu   t0, 0(a0)
    ori   at, zero, 0x72      ; 'r' -> rbop.str
    beq   t0, at, PickRbop
    ori   at, zero, 0x44      ; 'D' -> DKG.str
    beq   t0, at, PickDkg
    ori   at, zero, 0x52      ; 'R' -> RISUTORA.str
    beq   t0, at, PickRisu
    nop
    j     DoPlay
    nop
PickRbop:
    la    a0, PathRbop
    j     LoadCues
    nop
PickDkg:
    la    a0, PathDkg
    j     LoadCues
    nop
PickRisu:
    la    a0, PathRisu
LoadCues:
    jal   LOAD_MALLOC
    nop
    beq   v0, zero, DoPlay
    move  s2, v0
    lw    a0, 0(s2)           ; uncompressed size at LZ header +0
    nop
    jal   MALLOC
    nop
    beq   v0, zero, FreeLz
    move  s3, v0
    move  a0, s2
    jal   UNLZ
    move  a1, s3
    la    t0, CuesPtr
    sw    s3, 0(t0)
FreeLz:
    jal   FREE
    move  a0, s2
DoPlay:
    move  a0, s0
    jal   PLAY
    move  a1, s1
    move  s0, v0
    la    t0, CuesPtr
    sw    zero, 0(t0)
    beq   s3, zero, Done
    nop
    jal   FREE
    move  a0, s3
Done:
    move  v0, s0
    lw    ra, 16(sp)
    lw    s0, 20(sp)
    lw    s1, 24(sp)
    lw    s2, 28(sp)
    lw    s3, 32(sp)
    jr    ra
    addiu sp, sp, 40

Frame:                        ; replaces jal VLC at 0x8001947C: StHEADER* at 0x14(sp), frameCount at +8 (1-based)
    lw    t0, 0x14(sp)
    lbu   t2, 0x36(fp)
    lw    t0, 8(t0)
    sll   t2, t2, 2
    la    t3, Frames
    addu  t3, t3, t2
    addiu t0, t0, -1
    j     VLC
    sw    t0, 0(t3)

Decode:                       ; replaces jal DecDCTin at 0x800191F4: t1 = fp + 4 * buffer being decoded
    subu  t0, t1, fp
    la    t2, Frames
    addu  t2, t2, t0
    lw    t0, 0(t2)
    la    t2, Now
    sw    t0, 0(t2)
    la    t2, Column
    j     DEC_IN
    sw    zero, 0(t2)

Blend:                        ; replaces jal LoadImage(a0 rect, a1 column) at 0x800193BC
    la    t1, CuesPtr
    lw    t1, 0(t1)
    la    t9, Column
    lw    t8, 0(t9)           ; column 0..19
    beq   t1, zero, Out
    addiu t0, t8, 1
    sw    t0, 0(t9)
    sltiu t0, t8, 20
    beq   t0, zero, Out
    la    t0, Now
    lw    t0, 0(t0)
    lw    t2, 0(t1)           ; cue count
    addiu t3, t1, 4           ; entries: u16 first, u16 last, u16 top, u16 rows, u32 offset
Find:
    beq   t2, zero, Out
    lhu   t4, 0(t3)
    lhu   t5, 2(t3)
    sltu  at, t0, t4
    bne   at, zero, Next
    sltu  at, t5, t0
    beq   at, zero, Found
    nop
Next:
    addiu t2, t2, -1
    j     Find
    addiu t3, t3, 12
Found:
    lhu   t4, 4(t3)           ; top row
    lhu   t5, 6(t3)           ; rows
    lw    t6, 8(t3)
    sll   t7, t8, 2           ; 16 pixels at 2 bits = 4 bytes a column
    addu  t6, t6, t1
    addu  t6, t6, t7          ; bitmap, 80 bytes a row
    sll   t7, t4, 5
    sll   t4, t4, 4
    addu  t7, t7, t4          ; top * 48
    addu  t7, t7, a1          ; destination row
Row:
    beq   t5, zero, Out
    lw    t0, 0(t6)           ; 16 pixels of 2 bits
    move  t1, t7
    beq   t0, zero, Skip
    li    t2, 16
Pixel:
    andi  t3, t0, 3
    beq   t3, zero, NextPixel
    sltiu at, t3, 2
    beq   at, zero, Solid
    li    t4, 0x10            ; 2: outline, near black
    lbu   t4, 0(t1)           ; 1: shadow, half the picture
    lbu   t8, 1(t1)
    lbu   t9, 2(t1)
    srl   t4, t4, 1
    srl   t8, t8, 1
    srl   t9, t9, 1
    sb    t4, 0(t1)
    sb    t8, 1(t1)
    j     NextPixel
    sb    t9, 2(t1)
Solid:
    sltiu at, t3, 3
    bne   at, zero, Put
    nop
    li    t4, 0xFF            ; 3: letter
Put:
    sb    t4, 0(t1)
    sb    t4, 1(t1)
    sb    t4, 2(t1)
NextPixel:
    srl   t0, t0, 2
    addiu t2, t2, -1
    bne   t2, zero, Pixel
    addiu t1, t1, 3
Skip:
    addiu t7, t7, 48
    addiu t5, t5, -1
    j     Row
    addiu t6, t6, 80
Out:
    j     LOADIMAGE
    nop

PathRbop:
    .asciiz "\\OVERLAY.GRP\\MSTATUS.BIN"
PathDkg:
    .asciiz "\\OVERLAY.GRP\\MAGIC.BIN"
PathRisu:
    .asciiz "\\OVERLAY.GRP\\OPTION.BIN"
.align 4
CuesPtr: .word 0
Now:     .word 0
Column:  .word 0
Frames:  .word 0, 0
.close
