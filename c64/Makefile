# Torch and deck, C64.   make        program and disks -> dist/
#                        make art    redo the pictures (needs PY with pillow+numpy)
#                        make test   rules against the web game, then the emulator
export CC65 ?= $(HOME)/opt/cc65/bin
export C1541 ?= $(HOME)/opt/vicii-kawari/bin/c1541
CL65 = $(CC65)/cl65
VERSION = 1.0.1
PY ?= python3
SRC = src/main.c src/engine.c src/hw.s src/art.s build/tables.c build/cold.s
CFG = src/torch.cfg
all: dist/torchdeck.d81
build/tables.c build/cold.s &: build/gothic.bin ../art/torch-c64.bin tools/tables.py ../index.html ../art/cards.js
	python3 tools/tables.py
build/torchdeck.prg: $(SRC) src/engine.h build/art.bin build/music.inc build/gothic.bin $(CFG) tools/finish.py
	$(CL65) -t c64 -Os -Cl -C $(CFG) -Isrc -Ibuild --asm-include-dir . -m build/map.txt -Ln build/labels.txt -Wl -D,__STACKSIZE__=0x300 -o build/main.prg $(SRC)
	python3 tools/checkmap.py
	python3 tools/finish.py
build/gothic.bin: tools/font.py
	python3 tools/font.py
build/music.inc: ../tools/music.py
	python3 ../tools/music.py
dist/torchdeck.d81: build/torchdeck.prg build/big.bin ../art/banner-c64.bin tools/media.py tools/cart.py src/cart.s
	python3 tools/media.py
	python3 tools/cart.py
art:
	mkdir -p build && python3 tools/font.py
	$(PY) tools/convart.py && $(PY) tools/pack.py
test: all
	gcc -Wall -O1 -Isrc -Ibuild -o build/hosttest test/hosttest.c src/engine.c build/tables.c
	node test/weblog.js 7 build/web.log && build/hosttest < build/web.log
	python3 test/emutest.py
package: all
	python3 tools/package.py $(VERSION)
.PHONY: all art test package
