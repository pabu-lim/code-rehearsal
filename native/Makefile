CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra

build/runbox: runbox.c
	mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< -lseccomp

clean:
	rm -rf build

.PHONY: clean
