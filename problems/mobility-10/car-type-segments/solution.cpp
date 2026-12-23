#include <bits/stdc++.h>
using namespace std;

// 차종이 k가지 이하인 구간의 수 (투 포인터)
long long atMost(const vector<int>& cars, int k) {
    if (k <= 0) return 0;
    unordered_map<int, int> cnt;  // 차종 번호가 최대 10억이라 배열 대신 해시
    cnt.reserve(cars.size() * 2);
    long long total = 0;          // 구간 수는 int를 넘을 수 있다
    int distinct = 0, left = 0;
    for (int right = 0; right < (int)cars.size(); right++) {
        if (cnt[cars[right]]++ == 0) distinct++;
        while (distinct > k)
            if (--cnt[cars[left++]] == 0) distinct--;
        total += right - left + 1;
    }
    return total;
}

long long solution(vector<int> cars, int k) {
    return atMost(cars, k) - atMost(cars, k - 1);
}
