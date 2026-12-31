.psx
.open "main.bin", 0x80010000
; 20h is a space. The largest command length in this game is 5.
.org 0x80017b80
    addiu at,t0,-0x1f
    bgtz  at,0x80017cac
.org 0x80017d50
    addu s1,s1,t6

; Auto word-wrap on ASCII spaces (0x20): if the following ASCII word (0x21..0x7F)
; overflows box width (0x74(s0)), eat the space and jump to the newline handler
; (0x80017E64). Replaces the unused {wrap:NN}/{pair} lookahead loop.
.org 0x80017cac
.area 0x98,0
    addiu at,t0,-0x20
    bnez  at,0x80017d44
    lhu   t1,0x50(s0)
    lhu   t2,0x40(s0)
    lbu   t0,1(s1)
    beq   t1,t2,0x80017d44
    addiu at,t0,-0x21
    bltz  at,0x80017d44
    sltiu at,t0,0x80
    beqz  at,0x80017d44
    move  s2,s1
    move  s3,t1
wrap_loop:
    lb    a0,0x61(s0)
    jal   0x80017f70
    nop
    beqz  v0,wrap_fits
    addu  s1,s1,t6
    lbu   t0,2(v0)
    lbu   t2,0x63(s0)
    lhu   t1,0x74(s0)
    addu  t0,s3,t0
    subu  at,t1,t0
    bltz  at,wrap_break
    addu  s3,t0,t2
    lbu   t0,0(s1)
    nop
    addiu at,t0,-0x21
    bltz  at,wrap_fits
    sltiu at,t0,0x80
    bnez  at,wrap_loop
    nop
wrap_fits:
    j     0x80017d44
    move  s1,s2
wrap_break:
    addiu s1,s2,1
    j     0x80017e64
    sw    s1,0x10(s0)
.endarea

; The only two callers are the lookahead and the normal draw loop.
; 16dc0 is a leaf using at, t0..t3, v0 and v1. Keep ra in t5.
.org 0x80017f70
.area 0x58,0
    lbu t0,0(s1)
    move t5,ra
    sltiu t6,t0,0x80
    bnez t6,lookup
    ori a1,t0,0x8000
    lbu t1,1(s1)
    sll a1,t0,8
    or a1,a1,t1
    addiu t6,zero,2
lookup:
    move t4,a0
retry:
    lui t1,0x8007
    sll a0,t4,2
    addu a0,a0,t1
    lw a0,-0x3fac(a0)
    jal 0x80016dc0
    move a2,t4
    beqz v0,retry
    addiu t4,t4,-1
    jr t5
    nop
.endarea
.close
