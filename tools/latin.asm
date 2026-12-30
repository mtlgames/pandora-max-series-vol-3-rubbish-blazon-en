.psx
.open "main.bin", 0x80010000
; 20h is a space. The largest command length in this game is 5.
.org 0x80017b80
    addiu at,t0,-0x1f
.org 0x80017cf8
    addu s1,s1,t6
.org 0x80017d50
    addu s1,s1,t6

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
