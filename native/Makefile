CC ?= cc
CFLAGS ?= -O2 -Wall -Wextra

build/runbox: runbox.c compat.h
	mkdir -p build
	$(CC) $(CFLAGS) -include compat.h -o $@ $< -lseccomp

clean:
	rm -rf build

.PHONY: clean
