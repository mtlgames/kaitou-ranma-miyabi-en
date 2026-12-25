; Variable-width one-byte text for SLPS_018.25 (docs/re/engine.md). Built by build.py:
;   armips asm/text.asm -erroronwarning -strequ IN ... -strequ OUT ... -strequ WIDTHS ... -strequ CODES ...
; build.py checks the dump's SHA-1 first, so the bytes under each hook are known.

.psx
.open IN, OUT, 0x8000F800

; $gp-relative variables ($gp = 0x8009BED8)
CURSOR_X   equ 0xCAC   ; 8009CB84
STRINGS_N  equ 0xD86   ; 8009CC5E  how many strings the current message has
HIRES      equ 0xC14   ; 8009CAEC  1 in the 640-pixel mode
REVEAL     equ 0xE3A   ; 8009CD12  letters of the message shown so far
STRINGS    equ 0x8009FAE0  ; their addresses
GLYPH_BUF  equ 0x8009FAF0  ; 16 rows of 16 pixels, 4 bpp
CODE_TABLE equ 0x80083C20  ; codes that have a glyph at 0x800F0000
upload_done equ 0x80018E58 ; the glyph upload's epilogue

; ---- Glyph upload: same job as the original, without its unrolled bit tests. The freed space holds the hooks. ----
.org 0x80018BAC
.area 0x80018DAC-0x80018BAC, 0
	addiu	sp,sp,-0x28
	move	a3,a1
	sw	s1,0x1C(sp)
	move	s1,a2
	sw	ra,0x20(sp)
	beqz	a0,upload_done
	sw	s0,0x18(sp)
	li	v1,GLYPH_BUF
	li	a2,15
@@row:
	lhu	a1,(a0)
	addiu	a0,a0,2
	sll	t0,a1,8
	srl	a1,a1,8
	or	t0,t0,a1		; leftmost pixel in bit 15
	li	t1,16
	move	v0,zero
@@pixel:
	srl	v0,v0,4
	andi	t2,t0,0x8000
	beqz	t2,@@clear
	sll	t0,t0,1
	ori	v0,v0,0xF000
@@clear:
	addiu	t1,t1,-1
	andi	t2,t1,3
	bnez	t2,@@pixel
	nop
	sh	v0,(v1)
	addiu	v1,v1,2
	bnez	t1,@@pixel
	move	v0,zero
	addiu	a2,a2,-1
	bnez	a2,@@row
	nop
	j	0x80018DAC		; the original's own tail: pick the cell, LoadImage, clear the buffer
	nop

; In the draw loop, after a glyph (or a space): move the cursor by the letter's own width.
; 0x38(sp) = the character (stored at 0x80019178), s4 = size factor, s3 = letters left to show.
advance:
	lhu	t0,0x38(sp)
	li	v1,16
	sltiu	v0,t0,0x80
	beqz	v0,@@wide
	li	v0,letter_px
	addu	v0,v0,t0
	lbu	v1,(v0)
	b	@@scale
	nop
@@wide:
	srl	t0,t0,3
	li	v0,0x8180 >> 3		; the speaker tag's brackets
	bne	t0,v0,@@scale
	nop
	li	v1,6
@@scale:
	sll	v0,s4,16
	sra	v0,v0,16
	mult	v1,v0
	lh	t1,HIRES(gp)
	lhu	v0,CURSOR_X(gp)
	mflo	v1
	sllv	v1,v1,t1
	addu	v0,v0,v1
	sh	v0,CURSOR_X(gp)
	j	0x80019204
	addiu	s3,s3,-1

.align 4
letter_px:			; not "widths": armips replaces equ names in any case
	.incbin WIDTHS
.endarea

.org 0x80019178
	sh	v1,0x38(sp)		; was andi v1,v1,0xFFFF on a value that already fits
.org 0x800191DC
.area 0x80019204-0x800191DC, 0
	j	advance
	nop
.endarea

; ---- Glyph cache: two banks of 128 and 127 cells (were 192 and 63), so either one holds the whole alphabet. ----
.org 0x80018A3C
	li	a1,0x80
.org 0x80018A54
	li	a2,0x80
.org 0x80019470
	li	a1,0x80
.org 0x800196C0
	li	a1,0x80
.org 0x800196D4
	li	a2,0x80

; ---- Letters up to the next pause (&nnn): the original stepped two bytes per character. ----
; a1 = letters shown now, a2 = pause counter; returns the letter count to show.
.org 0x80019A80
.area 0x80019B68-0x80019A80, 0
	lh	v0,STRINGS_N(gp)
	move	a3,zero
	blez	v0,@@return
	sll	a1,a1,16
	sra	a1,a1,16
	li	v1,STRINGS-4
	sll	v0,v0,2
	addu	v0,v0,v1
	lw	v1,(v0)
	nop
@@loop:
	lbu	a0,(v1)
	li	v0,0x23			; '#'
	beqz	a0,@@end
	nop
	beq	a0,v0,@@code
	li	v0,0x2F			; '/'
	beq	a0,v0,@@code
	li	v0,0x3C			; '<'
	beq	a0,v0,@@code
	li	v0,0x26			; '&'
	bne	a0,v0,@@letter
	slt	v0,a3,a1
	beqz	v0,@@pause
	addiu	v1,v1,4
	b	@@loop
	addiu	a3,a3,1
@@letter:
	sltiu	v0,a0,0x80
	bnez	v0,@@one
	addiu	v1,v1,1
	addiu	v1,v1,1
@@one:
	b	@@loop
	addiu	a3,a3,1
@@code:
	b	@@loop
	addiu	v1,v1,2
@@pause:
	sh	zero,(a2)
@@end:
	slt	v0,a3,a1
	beqz	v0,@@return
	nop
	move	a3,a1
@@return:
	sll	v0,a3,16
	jr	ra
	sra	v0,v0,16
.endarea

; ---- Text speed: English has about twice the letters, so show two per step. ----
.org 0x80019D34
	move	v1,v0			; strlen, not strlen / 2
.org 0x80019D7C
	addiu	v0,v0,2
.org 0x8002CB68
	addiu	v0,v0,2

; ---- Labels: callers cap them at 2 to 12 characters (their Japanese length). Draw the whole string. ----
.org 0x80019934
	lui	a0,0xFF

; ---- News ticker (name + message, 160 px clip rectangle): it stepped through the string in 16 px cells. ----
; Draw the whole string at its scroll offset; it ends after strlen * 7 / 16 cells instead of strlen / 2.
.org 0x80023C94
	nop
.org 0x80023CBC
	nop
.org 0x80025F30
	sll	v1,v0,3
	subu	v1,v1,v0
	sra	v1,v1,4

; ---- A message starts with its speaker tag already shown: count the tag's letters. ----
; s1 = the instruction, its text at s1 + 2.
.org 0x8002CC7C
.area 0x8002CCFC-0x8002CC7C, 0
	addiu	s0,s1,2
	lbu	v1,(s0)
	li	v0,0x23			; '#'
	bne	v1,v0,@@tag
	move	a1,zero
	addiu	s0,s0,2
@@tag:
	lhu	v1,(s0)
	li	v0,0x8381		; Shift-JIS full-width '<'
	bne	v1,v0,@@done
	li	a0,40			; give up after 40 letters
@@loop:
	lbu	v1,(s0)
	lbu	v0,1(s0)
	sltiu	t0,v1,0x80
	bnez	t0,@@next
	addiu	s0,s0,1
	addiu	s0,s0,1
@@next:
	addiu	a1,a1,1
	sll	v1,v1,8
	or	v1,v1,v0
	li	v0,0x8184		; full-width '>'
	beq	v1,v0,@@done
	addiu	a0,a0,-1
	bnez	a0,@@loop
	nop
@@done:
	sh	a1,REVEAL(gp)
.endarea

; ---- Codes with a glyph of their own in GRAPH.FAR entry 5 (the kana made room for the English letters). ----
.org CODE_TABLE
.area 0x80083DBC-CODE_TABLE, 0
	.incbin CODES
.endarea

; ---- Two-column item bag (two identical copies): shift left into the margin, widen gap and highlight bar (76 px names). ----
.org 0x800382BC
	lui	t0,0x4C			; col 0 x = 76 (was 88)
	lui	t0,0xA0			; col 1 x = 160 (was 168; 8 px gap after 76 px, clears scroll arrow)
.org 0x800383E0
	lui	t0,0x4C
	lui	t0,0xA0
.org 0x8003841C
	addiu	a2,zero,0x4E		; highlight width = 78 (was 64)
.org 0x8003E240
	lui	t0,0x4C
	lui	t0,0xA0
.org 0x8003E364
	lui	t0,0x4C
	lui	t0,0xA0
.org 0x8003E3A0
	addiu	a2,zero,0x4E

.include "asm/menu.asm"

.close
