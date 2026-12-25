; MG.FAR entry 3 (album): it has a text renderer of its own for the picture titles, one 16x16 block per Shift-JIS
; character, and turns one-byte text into spaces. Draw the title proportionally with the font of asm/text.asm instead.

.psx
.open IN, OUT, 0x80120000

CODE_TABLE equ 0x80083C20	; asm/text.asm: the codes that have a glyph, 0 ends them
FONT       equ 0x800F0000	; their bitmaps, 15 rows of 16 bits (leftmost pixel = bit 15 of a big-endian row)
LoadImage  equ 0x80063584
DrawSync   equ 0x800632D8
MAX_BLOCKS equ 11		; longest Japanese title: what the pixel buffer held before

; a0, a1 = VRAM position; a2 = string. Returns the width in 16 px blocks; the callers centre that many blocks in the
; title bar, so the text is centred inside its blocks.
; s0 blocks, t9 pixel buffer, t8 bytes per row, t7 width in pixels, t1 pen
.org 0x80124470
.area 0x80124708-0x80124470, 0
title_px:
	.incbin PIXELS
title:
	addiu	sp,sp,-0x30
	sw	ra,0x28(sp)
	sw	s0,0x24(sp)
	sh	a0,0x18(sp)
	sh	a1,0x1A(sp)
	lui	v0,0x8012
	lw	t9,0x4F18(v0)
	move	t0,a2
	move	t1,zero
	li	t2,title_px
@@measure:
	lbu	v0,(t0)
	addiu	t0,t0,1
	beqz	v0,@@measured
	andi	v0,v0,0x7F
	addu	v0,v0,t2
	lbu	v1,(v0)
	b	@@measure
	addu	t1,t1,v1
@@measured:
	addiu	s0,t1,15
	srl	s0,s0,4
	beqz	s0,@@return
	sltiu	v0,s0,MAX_BLOCKS+1
	bnez	v0,@@fits
	sll	t7,s0,4
	li	s0,MAX_BLOCKS
	li	t7,MAX_BLOCKS*16
	move	t1,t7
@@fits:
	subu	t1,t7,t1
	srl	t1,t1,1
	sll	t8,s0,3
	sll	v0,s0,7
	addu	v0,v0,t9
	move	v1,t9
@@clear:
	sw	zero,(v1)
	addiu	v1,v1,4
	bne	v1,v0,@@clear
	nop
@@letter:
	lbu	a0,(a2)
	addiu	a2,a2,1
	beqz	a0,@@upload
	li	v1,CODE_TABLE
	li	t2,FONT
@@find:
	lhu	v0,(v1)
	addiu	v1,v1,2
	beqz	v0,@@advance
	nop
	bne	v0,a0,@@find
	addiu	t2,t2,30
	addiu	t2,t2,-30
	li	t3,15
	move	t4,t9
@@row:
	lbu	v0,(t2)
	lbu	v1,1(t2)
	addiu	t2,t2,2
	sll	v0,v0,8
	or	t5,v0,v1
	move	t6,t1
@@pixel:
	andi	v0,t5,0x8000
	beqz	v0,@@next
	sll	t5,t5,1
	sltu	v0,t6,t7
	beqz	v0,@@next
	srl	v0,t6,1
	addu	v0,v0,t4
	lbu	a3,(v0)
	andi	v1,t6,1
	sll	v1,v1,2
	li	a1,1			; the text colour; an even pixel is the low nibble
	sllv	a1,a1,v1
	or	a3,a3,a1
	sb	a3,(v0)
@@next:
	andi	t5,t5,0xFFFF
	bnez	t5,@@pixel
	addiu	t6,t6,1
	addiu	t3,t3,-1
	bnez	t3,@@row
	addu	t4,t4,t8
@@advance:
	andi	a0,a0,0x7F
	li	v0,title_px
	addu	v0,v0,a0
	lbu	v1,(v0)
	b	@@letter
	addu	t1,t1,v1
@@upload:
	sll	v0,s0,2
	sh	v0,0x1C(sp)
	li	v0,16
	sh	v0,0x1E(sp)
	addiu	a0,sp,0x18
	jal	LoadImage
	move	a1,t9
	jal	DrawSync		; the next title reuses the buffer
	move	a0,zero
@@return:
	move	v0,s0
	lw	ra,0x28(sp)
	lw	s0,0x24(sp)
	jr	ra
	addiu	sp,sp,0x30
.endarea

.org 0x80121D6C
	jal	title

.close
