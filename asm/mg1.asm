; MG.FAR entry 1 (yabusame): its help screen copies every line to a slot of 0x24 bytes at 0x801C0000, room for 17
; Japanese characters. Widen the 11 slots to 0x40 bytes (63 letters). 0x801C0000 is a load buffer, far larger.

.psx
.open IN, OUT, 0x80120000

LINE_ROOM equ 0x40

.org 0x80123614
	li	a1,11*LINE_ROOM		; bytes to clear

; the ten copies: the pointer moves to the next slot
.org 0x80123648
	addiu	a0,a0,LINE_ROOM
.org 0x80123660
	addiu	a0,a0,LINE_ROOM
.org 0x80123678
	addiu	a0,a0,LINE_ROOM
.org 0x80123690
	addiu	a0,a0,LINE_ROOM
.org 0x801236A8
	addiu	a0,a0,LINE_ROOM
.org 0x801236C0
	addiu	a0,a0,LINE_ROOM
.org 0x801236D8
	addiu	a0,a0,LINE_ROOM
.org 0x801236F0
	addiu	a0,a0,LINE_ROOM
.org 0x80123708
	addiu	a0,a0,LINE_ROOM

; glyph preload, title, lines
.org 0x80123734
	addiu	v0,v0,LINE_ROOM
.org 0x801237F4
	addiu	v0,v0,LINE_ROOM
.org 0x80123868
	addiu	v0,v0,LINE_ROOM

.close
