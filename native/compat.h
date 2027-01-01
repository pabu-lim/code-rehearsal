// 오래된 리눅스(Ubuntu 20.04 등)의 헤더에 없는 시스템 콜 번호. Makefile이 runbox.c보다 먼저 넣는다.
// 번호는 x86_64·arm64에서 같다. 실행되는 커널(WSL)은 더 새것일 수 있으므로, 이름이 없다고 차단 규칙을 빼면 안 된다.
// (runbox.c에 넣으면 이미 설치한 PC에도 '격리 실행기 다시 설치' 안내가 뜨므로 따로 둔다.)
#define _GNU_SOURCE
#include <seccomp.h>
#include <sys/syscall.h>

#ifndef __NR_pidfd_open
#define __NR_pidfd_open 434
#endif
#ifndef SYS_pidfd_open
#define SYS_pidfd_open __NR_pidfd_open
#endif
#ifndef __SNR_io_uring_setup
#define __SNR_io_uring_setup 425
#endif
#ifndef __SNR_io_uring_enter
#define __SNR_io_uring_enter 426
#endif
#ifndef __SNR_io_uring_register
#define __SNR_io_uring_register 427
#endif
#ifndef __SNR_clone3
#define __SNR_clone3 435
#endif
#ifndef __SNR_openat2
#define __SNR_openat2 437
#endif
