; Latin keyboard support for OVERLAY.GRP/NAME.BIN (loaded at 0x801DE4B0).
; Edit buffers hold 8 two-byte cells (0x80 xx for ASCII, 0x81 0x40 for blank) so the native
; 12px/10px cursor and cell editing stay intact; load expands 1-byte ASCII into cells, and
; trim strips leading/trailing blanks and packs cells back to 1-byte ASCII for save data.
.psx
.open "name.bin", 0x801de4b0

; trim(a0=buf): strip leading/trailing 81 40, map interior 81 40 -> ' ', strip 0x80 lead bytes
.org 0x801deb40
.area 0x54, 0
    move  t0, a0
    move  t1, a0
    move  t8, a0
trim_loop:
    lbu   t2, 0(t0)
    lbu   t3, 1(t0)
    addiu t0, t0, 2
    beqz  t2, trim_end
    ori   at, zero, 0x80
    beq   t2, at, trim_asc
    ori   at, zero, 0x20
    beq   t1, a0, trim_loop
    nop
    sb    at, 0(t1)
    j     trim_loop
    addiu t1, t1, 1
trim_asc:
    sb    t3, 0(t1)
    addiu t1, t1, 1
    j     trim_loop
    move  t8, t1
trim_end:
    jr    ra
    sb    zero, 0(t8)
.endarea

; non_empty(a0=buf): after trim, empty iff first byte is 0 -> returns 1 (ok) or -1 (empty)
.org 0x801dee34
.area 0x38, 0
    lbu   t9, 0(a0)
    addiu v0, zero, -1
    beqz  t9, ne_done
    nop
    ori   v0, zero, 1
ne_done:
    jr    ra
    nop
.endarea

; load(a0=src, a1=dst): expand NUL-terminated 1-byte ASCII (<=8 chars) to 8 two-byte cells
.org 0x801df0f0
.area 0x58, 0
load:
    move  t0, a1
    ori   t1, zero, 8
    ori   t3, zero, 0x80
ld_loop:
    beqz  a0, ld_sp
    ori   at, zero, 0x4081
    lbu   t2, 0(a0)
    addiu a0, a0, 1
    beqz  t2, ld_end
    ori   at, zero, 0x20
    beq   t2, at, ld_sp
    ori   at, zero, 0x4081
    sb    t3, 0(t0)
    j     ld_next
    sb    t2, 1(t0)
ld_end:
    move  a0, zero
    ori   at, zero, 0x4081
ld_sp:
    sh    at, 0(t0)
ld_next:
    addiu t1, t1, -1
    bnez  t1, ld_loop
    addiu t0, t0, 2
    jr    ra
    sh    zero, 0(t0)
.endarea

; untrim(a0=buf): expand trimmed 1-byte ASCII back to 8 two-byte cells in place (after "No")
.org 0x801df148
.area 0x38, 0
    addiu sp, sp, -16
    move  t0, a0
    move  t1, sp
un_cp:
    lbu   t2, 0(t0)
    addiu t0, t0, 1
    sb    t2, 0(t1)
    bnez  t2, un_cp
    addiu t1, t1, 1
    move  a1, a0
    move  t8, ra
    jal   load
    move  a0, sp
    jr    t8
    addiu sp, sp, 16
.endarea

.close
