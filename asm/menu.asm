; Menu words drawn as pictures, for SLPS_018.25 (docs/re/graphics.md, "Menu sprites"). Included by asm/text.asm.
; The sprite table is GRAPH.FAR entry 4 at 0x800E0000: 8 halfwords per word, w, h, 1, page, u, v, palette row, 0.
; tools/gfx.py crops every English word to its ink and packs the lost margins into the third halfword, which nothing
; read: bits 8-15 = pixels to move right (signed), bits 4-7 = pixels to move down (the original's 1 gives 0, 0).

SPRITES     equ 0x800E0000
draw_sprite equ 0x80023F5C	; id, palette row, x, y, w, h (both ignored), brightness, order
MONTHS      equ 460		; first new record: January..December, then Week 1..4
WEEKS       equ MONTHS+12

; ---- draw_sprite, from the corner positions to the texture corners. s0 = record, s1 = packet, s2, s3 = x, y,
; s4, s6 = w, h ----
.org 0x80024074
.area 0x80024174-0x80024074, 0
	lh	t0,4(s0)
	nop
	sra	t1,t0,8
	addu	s2,s2,t1
	srl	t0,t0,4
	andi	t0,t0,15
	addu	s3,s3,t0
	addu	v0,s2,s4
	sh	v0,0x20(s1)
	sh	v0,0x10(s1)
	sh	s2,0x18(s1)
	sh	s2,8(s1)
	addu	v0,s3,s6
	sh	s3,0x12(s1)
	sh	s3,0xA(s1)
	sh	v0,0x22(s1)
	sh	v0,0x1A(s1)
	lbu	v0,8(s0)
	nop
	sb	v0,0x1C(s1)
	sb	v0,0xC(s1)
	addu	v0,v0,s4		; the right edge, one less when it is past 255
	sltiu	v1,v0,0x100
	addiu	v0,v0,-1
	addu	v0,v0,v1
	sb	v0,0x24(s1)
	sb	v0,0x14(s1)
	lbu	v0,0xA(s0)
	nop
	sb	v0,0x15(s1)
	sb	v0,0xD(s1)
	addu	v0,v0,s6
	sltiu	v1,v0,0x100
	addiu	v0,v0,-1
	addu	v0,v0,v1
	sb	v0,0x25(s1)
	sb	v0,0x1D(s1)
.endarea

; ---- The date: "January Week 1", centred in the 80 px the original's five kanji tiles took. ----
; a0 = record (month at 2, week at 4), a1 = x, a2 = y, a3 = order, 0x10(sp) = show the week
.org 0x8001DA68
.area 0x8001DCE8-0x8001DA68, 0
	lhu	t0,0x10(sp)
	addiu	sp,sp,-0x40
	sw	ra,0x34(sp)
	sw	s4,0x30(sp)
	sw	s3,0x2C(sp)
	sw	s2,0x28(sp)
	sw	s1,0x24(sp)
	sw	s0,0x20(sp)
	lhu	s0,2(a0)
	lhu	s1,4(a0)
	sltiu	v0,s0,12
	beqz	v0,@@return
	move	s2,a2
	move	s3,a3
	li	t1,SPRITES
	addiu	s0,s0,MONTHS
	sltiu	v0,s1,4
	beqz	v0,@@no_week
	move	t2,zero
	beqz	t0,@@no_week
	addiu	s1,s1,WEEKS
	sll	v0,s1,4
	addu	v0,v0,t1
	lhu	t2,(v0)
	b	@@place
	addiu	t2,t2,5			; the space
@@no_week:
	move	s1,zero
@@place:
	sll	v0,s0,4
	addu	v0,v0,t1
	lhu	t3,(v0)
	li	v0,80
	subu	v0,v0,t3
	subu	v0,v0,t2
	sra	v0,v0,1
	addu	a2,a1,v0
	addu	s4,a2,t3
	addiu	s4,s4,5
	move	a0,s0
	move	a1,zero
	move	a3,s2
	li	v0,0x80
	sw	v0,0x18(sp)
	jal	draw_sprite
	sw	s3,0x1C(sp)
	beqz	s1,@@return
	move	a0,s1
	move	a1,zero
	move	a2,s4
	move	a3,s2
	li	v0,0x80
	sw	v0,0x18(sp)
	jal	draw_sprite
	sw	s3,0x1C(sp)
@@return:
	lw	ra,0x34(sp)
	lw	s4,0x30(sp)
	lw	s3,0x2C(sp)
	lw	s2,0x28(sp)
	lw	s1,0x24(sp)
	lw	s0,0x20(sp)
	jr	ra
	addiu	sp,sp,0x40
.endarea

; ---- Big numerals: 10 is "1" "0" instead of one tile, 11-19 start with "1", digits 10 px apart (were 16). ----
.org 0x8001A754
	slti	v0,a0,10
.org 0x8001A774
	ori	v1,v1,0x0F70		; the tile "1" (was the ten)
.org 0x8001A7E0
	addiu	v0,v0,10
.org 0x80023874
	addiu	v0,t0,0x1C		; the pair centred in its cell

; ---- Town, member panel: words of up to 22 px that start 2 px early, then the number (the kanji took 16). ----
.org 0x80037DD0
	addiu	a0,s3,0x14
.org 0x80037E2C
	addiu	a0,s3,0x14

; ---- Member list: the last two column heads 2 and 4 px closer, so "Respect" stays inside the panel. ----
.org 0x8001F130
	addiu	s5,s5,0x22
