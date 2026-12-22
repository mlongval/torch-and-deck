; Torch and deck. Copyright (C) 2026 Michael Longval. SPDX-License-Identifier: GPL-3.0-only
; Torch and deck: screen, raster split, LZ, input, REU
; VIC bank 3: screen $C000, bitmap $E000 (RAM under the KERNAL,
; only ever written), font copy in RAM.
        .export _hwinit, _putch, _unlz, _joy, _reudo, _fontcopy, _uiirq
        .export _cartread, _split, _cx, _cy, _ink, _font, _rowlo, _rowhi
        .export _hot, _play, _music, _flame, _glow, _ramp, _hotend, _bg
        .import _buf, pairs, gothic
        .import popa, popax
        .importzp ptr1, ptr2, ptr3, tmp1, tmp2, tmp3
        .macpack longbranch
SCREEN = $C000
_font = $0400                   ; the KERNAL's text screen, not used here
        .bss
_split: .res 1                  ; 0 all hires, 1 card band, 2 big picture
_cx:    .res 1
_cy:    .res 1
_ink:   .res 1
phase:  .res 1
_music: .res 1
_bg:    .res 1                  ; background colour of the text screens
_hotend: .res 2
_flame: .res 1                  ; torches burn
_glow:  .res 1                  ; row + 1 of a big title that shimmers, or 0
_ramp:  .res 1                  ; its colours: 0, 8 or 16
endlo:  .res 1
endhi:  .res 1
offlo:  .res 1
offhi:  .res 1
speed:  .res 1
tick:   .res 1
beat:   .res 1
sixth:  .res 1
fire:   .res 1
tmpx:   .res 1
vlo:    .res 3
vhi:    .res 3
slo:    .res 3
shi:    .res 3
left:   .res 3
dur:    .res 3
ctrl:   .res 3
        .rodata
_rowlo: .repeat 25, i
        .byte <($E000 + i*320)
        .endrepeat
_rowhi: .repeat 25, i
        .byte >($E000 + i*320)
        .endrepeat
scrlo:  .repeat 25, i
        .byte <(SCREEN + i*40)
        .endrepeat
scrhi:  .repeat 25, i
        .byte >(SCREEN + i*40)
        .endrepeat
; switch lines (the line whose right border hides the change) and modes
on:     .byte 74, 74, 49
off:    .byte 146, 146, 218
mode:   .byte $08, $18, $18
        .code
; font: lower-case set, codes 0-95, then our own from $60
_fontcopy:
        sei
        lda $01
        pha
        lda #$33
        sta $01
        ldx #0
@1:     lda $D800,x
        sta _font,x
        lda $D900,x
        sta _font+$100,x
        lda $DA00,x
        sta _font+$200,x
        inx
        bne @1
        ldx #7
@2:     lda $D000+$41*8,x       ; spade club diamond heart
        sta _font+$300,x
        lda $D000+$58*8,x
        sta _font+$308,x
        lda $D000+$5A*8,x
        sta _font+$310,x
        lda $D000+$53*8,x
        sta _font+$318,x
        lda full,x
        sta _font+$320,x
        lda empty,x
        sta _font+$328,x
        lda line,x
        sta _font+$330,x
        dex
        bpl @2
        lda #$34                ; the dungeon letters over the C64's;
        sta $01                 ; they lie under the I/O
        ldx #0
@3:     lda gothic,x
        sta _font+8,x
        lda gothic+$D0,x
        sta _font+$208,x
        inx
        cpx #$D0
        bne @3
        pla
        sta $01
        cli
        rts
full:   .byte 0,$7E,$7E,$7E,$7E,$7E,$7E,0
empty:  .byte 0,$7E,$42,$42,$42,$42,$7E,0
line:   .byte 0,0,0,$FF,0,0,0,0

_hwinit:
        sei
        lda #1
        sta $CC                 ; no KERNAL cursor
        lda #$80
        sta $0291               ; no case switch
        lda #0
        sta $9D                 ; no KERNAL messages
        sta $D020
        sta $D015
        sta phase
        lda #1
        sta $D021
        lda $DD02
        ora #3
        sta $DD02
        lda $DD00
        and #$FC
        sta $DD00
        lda #$08
        sta $D018
        lda #$2B                ; screen off until wipe has cleared it
        sta $D011
        lda #$08
        sta $D016
        lda #$7F
        sta $DC0D
        lda $DC0D
        lda #<_uiirq
        sta $0314
        lda #>_uiirq
        sta $0315
        lda #$C1                ; RESTORE does nothing (an RTI in the KERNAL)
        sta $0318
        lda #$FE
        sta $0319
        lda #48
        sta $D012
        lda #1
        sta $D01A
        sta $D019
        cli
        rts

_uiirq: lda $D019
        sta $D019
        lsr
        bcs @ras
        jmp $EA31
@ras:   ldy _split
        lda phase
        bne @off
@w1:    lda $D012
        cmp on,y
        bcc @w1
        ldx #9
@d1:    dex
        bne @d1
        lda mode,y
        sta $D016
        inc phase
        lda off,y
        sec
        sbc #1
        sta $D012
        jmp $EA81
@off:
@w2:    lda $D012
        cmp off,y
        bcc @w2
        ldx #9
@d2:    dex
        bne @d2
        lda #$08
        sta $D016
        lda #0
        sta phase
        lda on,y
        sec
        sbc #1
        sta $D012
        jsr frame
        jmp $EA31

; void __fastcall__ putch(char c)  at cx,cy in ink; moves cx
_putch: cmp #$20
        bcs @a
        ora #$60                ; 0-6: our own signs
        bne @go
@a:     cmp #$40
        bcc @go
        cmp #$60
        bcs @b
        sbc #$3F                ; $40-$5F -> 0-31 (carry clear)
        jmp @go
@b:     sec
        sbc #$80                ; $C0-$DF -> 64-95
@go:    ldx _cx
        cpx #40
        bcs @out
        sta ptr1
        lda #0
        sta ptr1+1
        asl ptr1
        asl ptr1
        rol ptr1+1
        asl ptr1
        rol ptr1+1
        clc
        lda ptr1
        adc #<_font
        sta ptr1
        lda ptr1+1
        adc #>_font
        sta ptr1+1
        ldy _cy
        lda #0
        sta tmp1
        txa
        asl
        asl
        asl
        rol tmp1
        clc
        adc _rowlo,y
        sta ptr2
        lda tmp1
        adc _rowhi,y
        sta ptr2+1
        lda scrlo,y
        sta tmp2
        lda scrhi,y
        sta tmp3
        ldy #7
@c:     lda (ptr1),y
        sta (ptr2),y
        dey
        bpl @c
        lda tmp2
        sta ptr2
        lda tmp3
        sta ptr2+1
        ldy _cx
        lda _ink                ; black behind the letters: the chosen background
        and #$0F
        bne @i
        lda _bg
@i:     ora _ink
        sta (ptr2),y
        inc _cx
@out:   rts

; void __fastcall__ unlz(const u8 *src, u8 *dst)   810 bytes; tools/pack.py
_unlz:  sta ptr2
        stx ptr2+1
        clc
        adc #<810
        sta endlo
        txa
        adc #>810
        sta endhi
        jsr popax
        sta ptr1
        stx ptr1+1
        lda #$80
        sta tmp1                ; bits, with a 1 behind the last
        lda #0
        sta offlo
        sta offhi
@next:  lda ptr2
        cmp endlo
        lda ptr2+1
        sbc endhi
        bcs @done
        jsr bit1
        bcs @match
        jsr gamma
@lit:   jsr byte1
        sta (ptr2),y
        inc ptr2
        bne @l1
        inc ptr2+1
@l1:    dec tmp2
        bne @lit
        beq @next
@match: jsr bit1
        bcc @same
        jsr gamma
        dec tmp2
        lda tmp2
        sta offhi
        jsr byte1
        sta offlo
@same:  jsr gamma
        inc tmp2
        lda ptr2
        clc                     ; one more off
        sbc offlo
        sta ptr3
        lda ptr2+1
        sbc offhi
        sta ptr3+1
        ldy #0
@copy:  lda (ptr3),y
        sta (ptr2),y
        iny
        cpy tmp2
        bne @copy
        tya
        clc
        adc ptr2
        sta ptr2
        bcc @next
        inc ptr2+1
        bcs @next
@done:  rts
gamma:  lda #1
        sta tmp2
@g:     jsr bit1
        bcc bitx
        jsr bit1
        rol tmp2
        bcc @g                  ; always: values stay under 256
bit1:   asl tmp1
        bne bitx
        jsr byte1
        sec
        rol
        sta tmp1
bitx:   rts
byte1:  ldy #0
        lda (ptr1),y
        inc ptr1
        bne :+
        inc ptr1+1
:       rts

; u8 *__fastcall__ hot(const u8 *text)   text under the I/O -> _buf; _hotend =
; behind it.  Codes $60-$BF are letter pairs.  One byte at a time, so
; that the raster split is never kept waiting.
_hot:   sta ptr1
        stx ptr1+1
        ldy #0
        sty tmp1                ; place in _buf
@h:     jsr cold1
        inc ptr1
        bne @h1
        inc ptr1+1
@h1:    jsr expand
        cmp #0                  ; the 0 ends it
        bne @h
        lda ptr1
        sta _hotend
        lda ptr1+1
        sta _hotend+1
        lda #<_buf
        ldx #>_buf
        rts
expand: cmp #$60
        bcc put
        cmp #$C0
        bcs put
        sbc #$5F                ; carry clear: - $60
        asl
        adc #<pairs
        sta ptr2
        lda #>pairs
        adc #0
        sta ptr2+1
        ldy #1
        jsr cold2               ; the second one waits
        pha
        ldy #0
        jsr cold2
        jsr expand
        pla
        jmp expand
put:    ldx tmp1
        sta _buf,x
        inc tmp1
        ldy #0
        rts
cold1:  sei
        lda #$34
        sta $01
        lda (ptr1),y
        jmp cold3
cold2:  sei
        lda #$34
        sta $01
        lda (ptr2),y
cold3:  ldx #$36
        stx $01
        cli
        rts

; before main: the last 4K of the file, loaded at $C000, goes under the I/O
        .segment "ONCE"
        .constructor coldstart, 30
coldstart:
        php
        sei
        lda $01
        pha
        lda #$34
        sta $01
        ldy #0
        ldx #16
@p:     lda $C000,y
@q:     sta $D000,y
        iny
        bne @p
        inc @p+2
        inc @q+2
        dex
        bne @p
        pla
        sta $01
        plp
        rts
        .code

; ---- music, torches, shimmering title: once a frame, from the raster IRQ ----
; void __fastcall__ play(u8 tune)   0 = silence, 1 intro, 2 died, 3 won
_play:  sei
        sta _music
        ldx #$18
        lda #0
@z:     sta $D400,x
        dex
        bpl @z
        ldy _music
        beq @off
        lda #15
        sta $D418
        lda tempo-1,y
        sta speed
        lda #1
        sta tick
        tya
        asl
        adc _music
        tax
        dex                     ; the tune's third voice
        ldy #2
@v:     lda strlo,x
        sta vlo,y
        sta slo,y
        lda strhi,x
        sta vhi,y
        sta shi,y
        lda wave,x
        sta ctrl,y
        lda #1
        sta left,y
        sty tmpx
        lda regs,y
        tay
        lda adtab,x
        sta $D405,y
        lda srtab,x
        sta $D406,y
        lda #8
        sta $D403,y
        ldy tmpx
        dex
        dey
        bpl @v
@off:   cli
        rts
regs:   .byte 0, 7, 14
wave:   .byte $40,$10,$20, $40,$10,$10, $40,$40,$20
adtab:  .byte $0A,$08,$0A, $2B,$0A,$0A, $08,$07,$09
srtab:  .byte $9A,$08,$68, $8B,$38,$8A, $A8,$07,$58
        .include "build/music.inc"

frame:  inc beat
        lda _flame
        beq @nof
        lda beat
        and #7
        bne @nof
        ldx fire                ; six frames; the right torch is three behind
        inx
        cpx #6
        bcc @f1
        ldx #0
@f1:    stx fire
        txa
        asl
        ora #$40                ; sprite block of $D000
        sta $C3F8
        ora #1
        sta $C3F9
        txa
        cmp #3
        bcc @f2
        sbc #6                  ; carry set: +3 in all
@f2:    adc #3
        asl
        ora #$40
        sta $C3FC
        ora #1
        sta $C3FD
@nof:   ldy _glow               ; row + 1 of a big title
        beq @nog
        lda beat
        and #3
        bne @nog
        lda scrlo-1,y
        sta $FB
        lda scrhi-1,y
        sta $FC
        lda beat
        lsr
        lsr
        sta tmpx
        ldy #39
@g:     tya
        lsr
        clc
        adc tmpx
        and #7
        ora _ramp
        tax
        lda ramps,x
        ora _bg
        sta ($FB),y
        tax
        tya
        clc
        adc #40
        tay
        txa
        sta ($FB),y
        tya
        sec
        sbc #41
        tay
        bpl @g
@nog:   lda _music
        beq @ret
        lda $02A6               ; NTSC: rest every sixth frame
        bne @pal
        dec sixth
        bne @pal
        lda #6
        sta sixth
@ret:   rts
@pal:   lda beat                ; the lead's pulse width breathes
        bpl @up
        eor #$FF
@up:    pha
        asl
        asl
        asl
        asl
        sta $D402
        pla
        lsr
        lsr
        lsr
        lsr
        adc #4
        sta $D403
        ldx #2
        dec tick
        beq @beat
        lda tick
        cmp #2
        bne @ret
@gate:  lda left,x              ; let go just before the next note
        cmp #1
        bne @g2
        ldy regs,x
        lda ctrl,x
        sta $D404,y
@g2:    dex
        bpl @gate
        rts
@beat:  lda speed
        sta tick
@v:     dec left,x
        bne @v9
        lda vlo,x
        sta $FB
        lda vhi,x
        sta $FC
        ldy #0
@rd:    lda ($FB),y
        bpl @note
        cmp #$FF
        beq @loop
        and #$7F
        sta dur,x
        iny
        bne @rd
@loop:  lda slo,x
        sta $FB
        lda shi,x
        sta $FC
        ldy #0
        beq @rd
@note:  pha
        iny
        tya
        clc
        adc $FB
        sta vlo,x
        lda $FC
        adc #0
        sta vhi,x
        lda dur,x
        sta left,x
        pla
        beq @v9                 ; rest: the gate is already off
        sec
        sbc #1
        ldy #5                  ; octaves to come down from the sixth
@oct:   cmp #12
        bcc @o1
        sbc #12
        dey
        bpl @oct
@o1:    sty tmpx
        tay
        lda frqlo,y
        sta $FB
        lda frqhi,y
        ldy tmpx
        beq @o3
@o2:    lsr
        ror $FB
        dey
        bne @o2
@o3:    ldy regs,x
        sta $D401,y
        lda $FB
        sta $D400,y
        lda ctrl,x
        ora #1
        sta $D404,y
@v9:    dex
        bmi @end
        jmp @v
@end:   rts
ramps:  .byte $A0,$80,$70,$70,$10,$70,$70,$80    ; torch light
        .byte $B0,$C0,$F0,$F0,$10,$F0,$F0,$C0    ; moonlight on stone
        .byte $70,$10,$D0,$30,$E0,$30,$10,$70    ; a feast

; u8 joy(void)  port 2: 1 up 2 down 4 left 8 right 16 fire
_joy:   lda $DC00
        eor #$FF
        and #$1F
        ldx #0
        rts

; void __fastcall__ cartread(u8 bank, u16 offset, u8 *dst, u8 n)
; Magic Desk bank at $8000 -> dst.  This code, the C stack and dst
; must be outside $8000-$9FFF; BASIC's ROM shows meanwhile.
_cartread:
        sta tmp1
        jsr popax
        sta ptr2
        stx ptr2+1
        jsr popax
        sta ptr1
        txa
        ora #$80
        sta ptr1+1
        jsr popa
        php
        sei
        sta $DE00
        lda #$37
        sta $01
        ldy #0
@1:     lda (ptr1),y
        sta (ptr2),y
        iny
        cpy tmp1
        bne @1
        lda #$36
        sta $01
        lda #$80
        sta $DE00
        plp
        rts

; void __fastcall__ reudo(u8 cmd)  registers are already set
_reudo: php
        sei
        sta $DF01
        plp
        rts
