// 채점용 하네스. 채점기가 만든 main.cpp가 사용자 코드(solution.cpp) 다음에 include한다.
// 표준 입력: 인자 배열 JSON (예: [["S.#.", "...E"], 3])
// fd 3: {"ok":true,"result":<JSON>,"ns":<solution 실행 시간 ns>} 또는 {"ok":false,"error":"..."}
#pragma once
#include <cerrno>
#include <chrono>
#include <climits>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <type_traits>
#include <unistd.h>
#include <vector>

namespace crj {

struct Json {
  enum Kind { Null, Bool, Num, Str, Arr } kind = Null;
  bool b = false;
  std::string s;  // Num: 원래 숫자 표기, Str: 문자열 값
  std::vector<Json> a;
};

[[noreturn]] inline void fail(const std::string &msg);

struct Parser {
  const std::string &t;
  size_t i = 0;
  explicit Parser(const std::string &text) : t(text) {}
  void ws() { while (i < t.size() && (t[i] == ' ' || t[i] == '\n' || t[i] == '\r' || t[i] == '\t')) i++; }
  bool lit(const char *w) {
    size_t n = std::strlen(w);
    if (t.compare(i, n, w) == 0) { i += n; return true; }
    return false;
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
  Json value() {
    ws();
    if (i >= t.size()) fail("입력 JSON이 끝났습니다");
    Json j;
    char c = t[i];
    if (c == '[') {
      j.kind = Json::Arr;
      i++;
      ws();
      if (i < t.size() && t[i] == ']') { i++; return j; }
      for (;;) {
        j.a.push_back(value());
        ws();
        if (i < t.size() && t[i] == ',') { i++; continue; }
        if (i < t.size() && t[i] == ']') { i++; return j; }
        fail("배열 형식 오류");
      }
    }
    if (c == '"') {
      j.kind = Json::Str;
      i++;
      while (i < t.size() && t[i] != '"') {
        if (t[i] == '\\') {
          i++;
          if (i >= t.size()) break;
          char e = t[i++];
          switch (e) {
            case 'n': j.s += '\n'; break;
            case 't': j.s += '\t'; break;
            case 'r': j.s += '\r'; break;
            case 'b': j.s += '\b'; break;
            case 'f': j.s += '\f'; break;
            case 'u': {
              unsigned cp = hex4();
              if (cp >= 0xD800 && cp < 0xDC00 && lit("\\u")) cp = 0x10000 + ((cp - 0xD800) << 10) + (hex4() - 0xDC00);
              put_utf8(j.s, cp);
              break;
            }
            default: j.s += e;
          }
        } else {
          j.s += t[i++];
        }
      }
      if (i >= t.size()) fail("문자열이 닫히지 않았습니다");
      i++;
      return j;
    }
    if (lit("true")) { j.kind = Json::Bool; j.b = true; return j; }
    if (lit("false")) { j.kind = Json::Bool; j.b = false; return j; }
    if (lit("null")) return j;
    size_t st = i;
    while (i < t.size() && (std::strchr("+-0123456789.eE", t[i]) != nullptr)) i++;
    if (st == i) fail(std::string("알 수 없는 문자: ") + c);
    j.kind = Json::Num;
    j.s = t.substr(st, i - st);
    return j;
  }
};

// ---------- JSON -> C++ ----------
template <class T> struct From;

inline bool is_int_literal(const std::string &s) {
  size_t k = (s[0] == '-') ? 1 : 0;
  if (k >= s.size()) return false;
  for (; k < s.size(); k++) if (s[k] < '0' || s[k] > '9') return false;
  return true;
}

template <> struct From<long long> {
  static long long get(const Json &j) {
    if (j.kind != Json::Num || !is_int_literal(j.s)) fail("정수가 필요합니다: " + j.s);
    errno = 0;
    long long v = std::strtoll(j.s.c_str(), nullptr, 10);
    if (errno == ERANGE) fail("long long 범위를 벗어났습니다: " + j.s);
    return v;
  }
};
template <> struct From<int> {
  static int get(const Json &j) {
    long long v = From<long long>::get(j);
    if (v < INT_MIN || v > INT_MAX) fail("int 범위를 벗어났습니다: " + j.s);
    return (int)v;
  }
};
template <> struct From<double> {
  static double get(const Json &j) {
    if (j.kind != Json::Num) fail("실수가 필요합니다");
    return std::strtod(j.s.c_str(), nullptr);
  }
};
template <> struct From<bool> {
  static bool get(const Json &j) {
    if (j.kind != Json::Bool) fail("true/false가 필요합니다");
    return j.b;
  }
};
template <> struct From<std::string> {
  static std::string get(const Json &j) {
    if (j.kind != Json::Str) fail("문자열이 필요합니다");
    return j.s;
  }
};
template <class T> struct From<std::vector<T>> {
  static std::vector<T> get(const Json &j) {
    if (j.kind != Json::Arr) fail("배열이 필요합니다");
    std::vector<T> v;
    v.reserve(j.a.size());
    for (const Json &e : j.a) v.push_back(From<T>::get(e));
    return v;
  }
};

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

inline std::vector<Json> read_args(size_t n) {
  std::string text;
  char buf[65536];
  size_t r;
  while ((r = std::fread(buf, 1, sizeof buf, stdin)) > 0) text.append(buf, r);
  Parser p(text);
  Json root = p.value();
  if (root.kind != Json::Arr) fail("입력은 인자 배열이어야 합니다");
  if (root.a.size() != n) fail("인자 개수가 맞지 않습니다: 필요 " + std::to_string(n) + "개, 입력 " + std::to_string(root.a.size()) + "개");
  return root.a;
}

template <class R> inline void report(const R &r, long long ns) {
  std::string o = "{\"ok\":true,\"ns\":" + std::to_string(ns) + ",\"result\":";
  out(o, r);
  o += "}\n";
  write_all(3, o);
}

}  // namespace crj
