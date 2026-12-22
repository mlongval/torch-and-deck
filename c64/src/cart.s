; Torch and deck. Copyright (C) 2026 Michael Longval. SPDX-License-Identifier: GPL-3.0-only
; Magic Desk cartridge, bank 0: start up, copy the program from the
; following banks to $0801 and run it.  Built by tools/cart.py.
        .setcpu "6502"
        .segment "CODE"
        .org $8000
        .word cold, cold
        .byte $C3,$C2,$CD,$38,$30       ; CBM80
cold:   sei
        ldx #$FF
        txs
        cld
        stx $D016
        jsr $FDA3                       ; as the KERNAL's own reset
        jsr $FD50
        jsr $FD15
        jsr $FF5B
        sei
        ldx #0
@1:     lda copier,x
        sta $0340,x
        inx
        cpx #copyend-$0340
        bne @1
        jmp $0340
copier:                                 ; runs in the cassette buffer: the last
        .org $0340                      ; bank is copied past $C000
        lda #0
        sta $FB
        lda #<$0801
        sta $FD
        lda #>$0801
        sta $FE
        ldx #1                          ; bank
@bank:  stx $DE00
        lda #$80
        sta $FC
        ldy #0
@byte:  lda ($FB),y                     ; writes go to the RAM below the ROM
        sta ($FD),y
        iny
        bne @byte
        inc $FE
        lda $FE
        cmp #$D0                ; never into the I/O
        beq @flags
        inc $FC
        lda $FC
        cmp #$A0
        bne @byte
        inx
        cpx #1+PRGBANKS
        bne @bank
@flags: ldx #3
@flag:  lda magic,x                     ; tells the program that it is a cartridge
        sta $02A7,x
        dex
        bpl @flag
        lda #$80
        sta $DE00                       ; cartridge out of the way
        cli
        jmp $080D
magic:  .byte "TD19"
copyend:
        .assert copyend <= $0400, error, "copier too long"
