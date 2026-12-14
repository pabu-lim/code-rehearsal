// runbox: 제출 코드를 격리 실행하는 작은 실행기.
//
// 사용법:
//   runbox --mode run|compile --time-ms N --mem-mb N [--stack-mb N] [--fsize-mb N]
//          --cwd DIR -- PROGRAM [ARGS...]
//
// 표준 입출력(fd 0,1,2)과 결과 fd 3은 호출한 쪽(채점 서버)이 미리 열어서 넘겨 준다.
// runbox 자신은 어떤 파일도 열지 않는다(setuid root로 설치돼도 파일을 만들 수 없게).
// 실행 보고서는 fd 4에 JSON 한 줄로 쓴다.
//
// 격리:
//   - root(setuid 포함)로 실행되면 전용 사용자(cr-sandbox, 없으면 nobody)로 바꿔서 실행
//   - 네트워크 네임스페이스 분리(가능할 때) + seccomp로 소켓 생성 차단
//   - run 모드: 파일 쓰기/생성/삭제, fork(스레드 제외), 다른 프로세스에 신호 보내기 차단
//   - CPU 시간, 메모리(AS), 스택, 파일 크기(=출력 크기), 열 수 있는 파일 수 제한
//   - 실제 경과 시간이 넘으면 프로세스 그룹 전체를 SIGKILL
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <poll.h>
#include <pwd.h>
#include <sched.h>
#include <seccomp.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef CLONE_THREAD
#define CLONE_THREAD 0x00010000
#endif

#define REPORT_FD 4

static void die(const char *msg) {
  dprintf(REPORT_FD, "{\"status\":\"error\",\"message\":\"%s: %s\"}\n", msg, strerror(errno));
  _exit(120);
}

static double now_ms(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

static void set_limit(int res, rlim_t v) {
  struct rlimit rl = {v, v};
  if (setrlimit(res, &rl) != 0) die("setrlimit");
}

#define DENY(ctx, call) seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(call), 0)

static void install_seccomp(int run_mode) {
  scmp_filter_ctx ctx = seccomp_init(SCMP_ACT_ALLOW);
  if (!ctx) die("seccomp_init");

  // 공통: 네트워크, 디버깅, 커널 조작 차단
  DENY(ctx, socket);
  DENY(ctx, socketpair);
  DENY(ctx, connect);
  DENY(ctx, bind);
  DENY(ctx, listen);
  DENY(ctx, accept);
  DENY(ctx, accept4);
  DENY(ctx, ptrace);
  DENY(ctx, process_vm_readv);
  DENY(ctx, process_vm_writev);
  DENY(ctx, mount);
  DENY(ctx, umount2);
  DENY(ctx, chroot);
  DENY(ctx, pivot_root);
  DENY(ctx, unshare);
  DENY(ctx, setns);
  DENY(ctx, bpf);
  DENY(ctx, perf_event_open);
  DENY(ctx, keyctl);
  DENY(ctx, add_key);
  DENY(ctx, request_key);
  DENY(ctx, userfaultfd);
  DENY(ctx, io_uring_setup);  // io_uring은 seccomp를 우회할 수 있으므로 차단
  DENY(ctx, io_uring_enter);
  DENY(ctx, io_uring_register);
  DENY(ctx, kexec_load);
  DENY(ctx, init_module);
  DENY(ctx, finit_module);
  DENY(ctx, delete_module);
  DENY(ctx, reboot);
  DENY(ctx, swapon);
  DENY(ctx, swapoff);
  DENY(ctx, acct);

  if (run_mode) {
    pid_t me = getpid();
    // 파일 쓰기·생성 차단 (읽기 전용 open만 허용). 넘겨받은 fd 0~3은 그대로 사용 가능.
    int wflags[] = {O_WRONLY, O_RDWR, O_CREAT, O_TRUNC, O_APPEND};
    for (unsigned i = 0; i < sizeof wflags / sizeof *wflags; i++) {
      seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EACCES), SCMP_SYS(open), 1,
                       SCMP_A1(SCMP_CMP_MASKED_EQ, wflags[i], wflags[i]));
      seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EACCES), SCMP_SYS(openat), 1,
                       SCMP_A2(SCMP_CMP_MASKED_EQ, wflags[i], wflags[i]));
    }
    seccomp_rule_add(ctx, SCMP_ACT_ERRNO(ENOSYS), SCMP_SYS(openat2), 0);
    DENY(ctx, creat);
    DENY(ctx, unlink);
    DENY(ctx, unlinkat);
    DENY(ctx, rename);
    DENY(ctx, renameat);
    DENY(ctx, renameat2);
    DENY(ctx, mkdir);
    DENY(ctx, mkdirat);
    DENY(ctx, rmdir);
    DENY(ctx, link);
    DENY(ctx, linkat);
    DENY(ctx, symlink);
    DENY(ctx, symlinkat);
    DENY(ctx, chmod);
    DENY(ctx, fchmod);
    DENY(ctx, fchmodat);
    DENY(ctx, chown);
    DENY(ctx, fchown);
    DENY(ctx, lchown);
    DENY(ctx, fchownat);
    DENY(ctx, truncate);
    DENY(ctx, mknod);
    DENY(ctx, mknodat);
    // 새 프로세스 금지(스레드는 허용)
    DENY(ctx, fork);
    DENY(ctx, vfork);
    seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(clone), 1,
                     SCMP_A0(SCMP_CMP_MASKED_EQ, CLONE_THREAD, 0));
    seccomp_rule_add(ctx, SCMP_ACT_ERRNO(ENOSYS), SCMP_SYS(clone3), 0);  // glibc가 clone으로 대체
    // 자기 자신에게만 신호 허용 (abort() 등은 정상 동작)
    seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(kill), 1, SCMP_A0(SCMP_CMP_NE, (scmp_datum_t)me));
    seccomp_rule_add(ctx, SCMP_ACT_ERRNO(EPERM), SCMP_SYS(tgkill), 1, SCMP_A0(SCMP_CMP_NE, (scmp_datum_t)me));
    DENY(ctx, tkill);
  }

  if (seccomp_load(ctx) != 0) die("seccomp_load");
  seccomp_release(ctx);
}

static int lookup_sandbox_user(uid_t *uid, gid_t *gid) {
  struct passwd *pw = getpwnam("cr-sandbox");
  if (!pw) pw = getpwnam("nobody");
  if (!pw) return -1;
  *uid = pw->pw_uid;
  *gid = pw->pw_gid;
  return 0;
}

static void usage(void) {
  dprintf(REPORT_FD, "{\"status\":\"error\",\"message\":\"usage: runbox --mode run|compile --time-ms N --mem-mb N --cwd DIR -- PROG ...\"}\n");
  _exit(121);
}

int main(int argc, char **argv) {
  // 보고서 fd가 없으면 stderr로
  if (fcntl(REPORT_FD, F_GETFD) == -1) dup2(2, REPORT_FD);
  fcntl(REPORT_FD, F_SETFD, FD_CLOEXEC);

  int run_mode = -1;
  long time_ms = 0, mem_mb = 0, stack_mb = 8, fsize_mb = 16, nproc = 64;
  const char *cwd = NULL;
  int i = 1;
  for (; i < argc; i++) {
    if (!strcmp(argv[i], "--")) { i++; break; }
    if (i + 1 >= argc) usage();
    if (!strcmp(argv[i], "--mode")) run_mode = !strcmp(argv[++i], "run") ? 1 : !strcmp(argv[i], "compile") ? 0 : -1;
    else if (!strcmp(argv[i], "--time-ms")) time_ms = atol(argv[++i]);
    else if (!strcmp(argv[i], "--mem-mb")) mem_mb = atol(argv[++i]);
    else if (!strcmp(argv[i], "--stack-mb")) stack_mb = atol(argv[++i]);
    else if (!strcmp(argv[i], "--fsize-mb")) fsize_mb = atol(argv[++i]);
    else if (!strcmp(argv[i], "--nproc")) nproc = atol(argv[++i]);
    else if (!strcmp(argv[i], "--cwd")) cwd = argv[++i];
    else usage();
  }
  if (run_mode < 0 || time_ms <= 0 || mem_mb <= 0 || !cwd || i >= argc) usage();
  char **prog = &argv[i];

  int privileged = geteuid() == 0;
  uid_t sb_uid = 0;
  gid_t sb_gid = 0;
  if (privileged && lookup_sandbox_user(&sb_uid, &sb_gid) != 0) die("no sandbox user");

  // 보고서 작성 후 부모가 root로 남지 않도록, 부모도 나중에 sandbox 사용자로 내려간다.
  double start = now_ms();
  pid_t pid = fork();
  if (pid < 0) die("fork");

  if (pid == 0) {
    setpgid(0, 0);
    // fd 0~3 이외는 닫기
    for (int fd = 4; fd < 1024; fd++) close(fd);
    int netns = 0;
    if (privileged) netns = unshare(CLONE_NEWNET) == 0;
    (void)netns;
    if (privileged) {
      if (setgroups(0, NULL) != 0) _exit(122);
      if (setgid(sb_gid) != 0) _exit(122);
      if (setuid(sb_uid) != 0) _exit(122);
    } else {
      // setuid 비트 없이 실행된 경우: 현재 사용자 그대로(seccomp + 자원 제한만 적용)
      if (setgid(getgid()) != 0 || setuid(getuid()) != 0) _exit(122);
    }
    if (chdir(cwd) != 0) _exit(123);
    rlim_t mb = 1024 * 1024;
    set_limit(RLIMIT_CPU, (time_ms + 999) / 1000 + 1);
    set_limit(RLIMIT_AS, (rlim_t)mem_mb * mb);
    set_limit(RLIMIT_STACK, (rlim_t)stack_mb * mb);
    set_limit(RLIMIT_FSIZE, (rlim_t)fsize_mb * mb);
    set_limit(RLIMIT_CORE, 0);
    set_limit(RLIMIT_NOFILE, 64);
    if (privileged) set_limit(RLIMIT_NPROC, (rlim_t)nproc);
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0) _exit(124);
    install_seccomp(run_mode);
    execv(prog[0], prog);
    _exit(127);
  }

  setpgid(pid, pid);
  int status = 0;
  struct rusage ru;
  memset(&ru, 0, sizeof ru);
  int timed_out = 0;

  int pidfd = (int)syscall(SYS_pidfd_open, pid, 0);
  for (;;) {
    double left = time_ms - (now_ms() - start);
    if (left <= 0) { timed_out = 1; break; }
    if (pidfd >= 0) {
      struct pollfd p = {pidfd, POLLIN, 0};
      int r = poll(&p, 1, (int)(left + 1));
      if (r < 0 && errno == EINTR) continue;
      if (r == 0) continue;  // 남은 시간 다시 계산
      pid_t w = wait4(pid, &status, WNOHANG, &ru);
      if (w == pid) break;
    } else {
      pid_t w = wait4(pid, &status, WNOHANG, &ru);
      if (w == pid) break;
      struct timespec ts = {0, 1000000};
      nanosleep(&ts, NULL);
    }
  }
  double wall = now_ms() - start;

  if (timed_out) {
    kill(-pid, SIGKILL);
    kill(pid, SIGKILL);
    wait4(pid, &status, 0, &ru);
  }
  // 남은 프로세스 정리: sandbox 사용자의 모든 프로세스를 종료
  if (privileged) {
    pid_t k = fork();
    if (k == 0) {
      if (setuid(sb_uid) == 0) kill(-1, SIGKILL);
      _exit(0);
    }
    if (k > 0) waitpid(k, NULL, 0);
  } else {
    kill(-pid, SIGKILL);
  }

  double cpu = ru.ru_utime.tv_sec * 1000.0 + ru.ru_utime.tv_usec / 1000.0 +
               ru.ru_stime.tv_sec * 1000.0 + ru.ru_stime.tv_usec / 1000.0;
  const char *st;
  int code = 0, sig = 0;
  if (timed_out) st = "timeout";
  else if (WIFSIGNALED(status)) { st = "signaled"; sig = WTERMSIG(status); }
  else { st = "exited"; code = WEXITSTATUS(status); }

  dprintf(REPORT_FD,
          "{\"status\":\"%s\",\"code\":%d,\"signal\":%d,\"wallMs\":%.3f,\"cpuMs\":%.3f,"
          "\"maxRssKb\":%ld,\"sandboxUser\":%s}\n",
          st, code, sig, wall, cpu, ru.ru_maxrss, privileged ? "true" : "false");
  return 0;
}
