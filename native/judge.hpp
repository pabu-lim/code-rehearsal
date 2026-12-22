// 채점용 하네스. 채점기가 만든 main이 사용자 코드(solution.cpp) 뒤에 붙어 이 파일을 include한다.
// 표준 입력: 인자 배열 JSON (예: [["S.#.", "...E"], 3])
// fd 3: {"ok":true,"result":<JSON>,"ns":<solution 실행 시간 ns>} 또는 {"ok":false,"error":"..."}
//
// 메모리: JSON을 트리로 만들지 않고 필요한 C++ 타입으로 바로 읽는다. 원문은 solution 호출 전에 해제한다.
// (메모리 사용량은 프로세스 전체의 최대 RSS로 재므로, 하네스가 쓰는 메모리를 최소로 줄인다)
#pragma once
#include <cerrno>
#include <chrono>
#include <climits>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unistd.h>
#include <vector>

namespace crj {

[[noreturn]] inline void fail(const std::string &msg);

struct Input {
  std::string t;
  size_t i = 0;

  void ws() {
    while (i < t.size() && (t[i] == ' ' || t[i] == '\n' || t[i] == '\r' || t[i] == '\t')) i++;
  }
  bool peek(char c) {
    ws();
    return i < t.size() && t[i] == c;
  }
  void expect(char c, const char *msg) {
    if (!peek(c)) fail(msg);
    i++;
  }
  std::string number_token(const char *msg) {
    ws();
    size_t st = i;
    while (i < t.size() && std::strchr("+-0123456789.eE", t[i]) != nullptr) i++;
    if (st == i) fail(msg);
    return t.substr(st, i - st);
  }
  static void put_utf8(std::string &o, unsigned cp) {
    if (cp < 0x80) o += (char)cp;
    else if (cp < 0x800) { o += (char)(0xC0 | (cp >> 6)); o += (char)(0x80 | (cp & 0x3F)); }
    else if (cp < 0x10000) { o += (char)(0xE0 | (cp >> 12)); o += (char)(0x80 | ((cp >> 6) & 0x3F)); o += (char)(0x80 | (cp & 0x3F)); }
    else { o += (char)(0xF0 | (cp >> 18)); o += (char)(0x80 | ((cp >> 12) & 0x3F)); o += (char)(0x80 | ((cp >> 6) & 0x3F)); o += (char)(0x80 | (cp & 0x3F)); }
  }
  unsigned hex4() {
    if (i + 4 > t.size()) fail("잘못된 \\u 이스케이프");
    unsigned v = (unsigned)std::strtoul(t.substr(i, 4).c_str(), nullptr, 16);
    i += 4;
    return v;
  }
  std::string string_token() {
    expect('"', "문자열이 필요합니다");
    std::string s;
    while (i < t.size() && t[i] != '"') {
      if (t[i] == '\\') {
        i++;
        if (i >= t.size()) break;
        char e = t[i++];
        switch (e) {
          case 'n': s += '\n'; break;
          case 't': s += '\t'; break;
          case 'r': s += '\r'; break;
          case 'b': s += '\b'; break;
          case 'f': s += '\f'; break;
          case 'u': {
            unsigned cp = hex4();
            if (cp >= 0xD800 && cp < 0xDC00 && t.compare(i, 2, "\\u") == 0) { i += 2; cp = 0x10000 + ((cp - 0xD800) << 10) + (hex4() - 0xDC00); }
            put_utf8(s, cp);
            break;
          }
          default: s += e;
        }
      } else {
        s += t[i++];
      }
    }
    if (i >= t.size()) fail("문자열이 닫히지 않았습니다");
    i++;
    return s;
  }
  bool bool_token() {
    ws();
    if (t.compare(i, 4, "true") == 0) { i += 4; return true; }
    if (t.compare(i, 5, "false") == 0) { i += 5; return false; }
    fail("true/false가 필요합니다");
  }
};

inline bool is_int_literal(const std::string &s) {
  size_t k = (s[0] == '-') ? 1 : 0;
  if (k >= s.size()) return false;
  for (; k < s.size(); k++) if (s[k] < '0' || s[k] > '9') return false;
  return true;
}

// ---------- JSON -> C++ (타입별로 바로 읽기) ----------
template <class T> struct Read;

template <> struct Read<long long> {
  static long long get(Input &in) {
    std::string s = in.number_token("정수가 필요합니다");
    if (!is_int_literal(s)) fail("정수가 필요합니다: " + s);
    errno = 0;
    long long v = std::strtoll(s.c_str(), nullptr, 10);
    if (errno == ERANGE) fail("long long 범위를 벗어났습니다: " + s);
    return v;
  }
};
template <> struct Read<int> {
  static int get(Input &in) {
    size_t at = in.i;
    long long v = Read<long long>::get(in);
    if (v < INT_MIN || v > INT_MAX) fail("int 범위를 벗어났습니다: " + in.t.substr(at, in.i - at));
    return (int)v;
  }
};
template <> struct Read<double> {
  static double get(Input &in) { return std::strtod(in.number_token("숫자가 필요합니다").c_str(), nullptr); }
};
template <> struct Read<bool> {
  static bool get(Input &in) { return in.bool_token(); }
};
template <> struct Read<std::string> {
  static std::string get(Input &in) { return in.string_token(); }
};
template <class T> struct Read<std::vector<T>> {
  static std::vector<T> get(Input &in) {
    in.expect('[', "배열이 필요합니다");
    std::vector<T> v;
    if (in.peek(']')) { in.i++; return v; }
    for (;;) {
      v.push_back(Read<T>::get(in));
      if (in.peek(',')) { in.i++; continue; }
      in.expect(']', "배열의 닫는 괄호 ]가 필요합니다");
      return v;
    }
  }
};

inline Input read_input() {
  Input in;
  char buf[65536];
  size_t r;
  while ((r = std::fread(buf, 1, sizeof buf, stdin)) > 0) in.t.append(buf, r);
  in.expect('[', "입력은 인자 배열이어야 합니다");
  return in;
}
/** i번째 인자를 읽은 뒤 호출. 마지막 인자면 배열 끝까지 확인 */
inline void after_arg(Input &in, size_t idx, size_t n) {
  if (idx + 1 < n) {
    if (!in.peek(',')) fail("인자 개수가 맞지 않습니다: 필요 " + std::to_string(n) + "개");
    in.i++;
  } else {
    if (in.peek(',')) fail("인자가 너무 많습니다: 필요 " + std::to_string(n) + "개");
    in.expect(']', "인자 배열의 닫는 괄호 ]가 필요합니다");
    in.ws();
    if (in.i != in.t.size()) fail("입력 JSON 뒤에 남은 문자가 있습니다");
  }
}
/** 입력 원문 메모리 해제 (solution 호출 전) */
inline void release(Input &in) { std::string().swap(in.t); }

// ---------- C++ -> JSON ----------
inline void out(std::string &o, long long v) { o += std::to_string(v); }
inline void out(std::string &o, int v) { o += std::to_string(v); }
inline void out(std::string &o, bool v) { o += v ? "true" : "false"; }
inline void out(std::string &o, double v) {
  if (std::isnan(v) || std::isinf(v)) { o += "null"; return; }
  char buf[64];
  for (int p = 15; p <= 17; p++) {
    std::snprintf(buf, sizeof buf, "%.*g", p, v);
    if (std::strtod(buf, nullptr) == v) break;
  }
  o += buf;
}
inline void out(std::string &o, const std::string &s) {
  o += '"';
  for (unsigned char c : s) {
    switch (c) {
      case '"': o += "\\\""; break;
      case '\\': o += "\\\\"; break;
      case '\n': o += "\\n"; break;
      case '\t': o += "\\t"; break;
      case '\r': o += "\\r"; break;
      default:
        if (c < 0x20) { char b[8]; std::snprintf(b, sizeof b, "\\u%04x", c); o += b; }
        else o += (char)c;
    }
  }
  o += '"';
}
template <class T> inline void out(std::string &o, const std::vector<T> &v) {
  o += '[';
  for (size_t k = 0; k < v.size(); k++) {
    if (k) o += ',';
    out(o, (const T &)v[k]);
  }
  o += ']';
}
// vector<bool>의 참조 프록시 대응
inline void out(std::string &o, const std::vector<bool> &v) {
  o += '[';
  for (size_t k = 0; k < v.size(); k++) { if (k) o += ','; o += v[k] ? "true" : "false"; }
  o += ']';
}

inline void write_all(int fd, const std::string &s) {
  size_t off = 0;
  while (off < s.size()) {
    ssize_t w = ::write(fd, s.data() + off, s.size() - off);
    if (w <= 0) return;
    off += (size_t)w;
  }
}

[[noreturn]] inline void fail(const std::string &msg) {
  std::string o = "{\"ok\":false,\"error\":";
  out(o, msg);
  o += "}\n";
  write_all(3, o);
  std::_Exit(97);
}

template <class R> inline void report(const R &r, long long ns) {
  std::string o = "{\"ok\":true,\"ns\":" + std::to_string(ns) + ",\"result\":";
  out(o, r);
  o += "}\n";
  write_all(3, o);
}

}  // namespace crj
