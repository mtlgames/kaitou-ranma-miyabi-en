; MG.FAR entry 2 (kenjutsu): before its help screen it loads the glyphs of 13 rows of 36 bytes, a copy of the
; Japanese help text. Replace them with rows that list every English letter (insert.preload_rows).

.psx
.open IN, OUT, 0x80120000

.org 0x80126154
.area 13*36, 0
	.incbin ROWS
.endarea

.close
