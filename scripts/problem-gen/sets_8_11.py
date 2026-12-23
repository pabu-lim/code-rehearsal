# 8~11회 세트 파일 쓰기 (문제는 p_*.py로 먼저 만든다)
from common import write_set

write_set("mobility-8", "카카오모빌리티 대비 모의고사 8회", 140, ["driver-hours", "carpool-groups", "taxi-stands"])
write_set("mobility-9", "카카오모빌리티 대비 모의고사 9회", 140, ["same-route", "bus-timetable", "travel-pass"])
write_set("mobility-10", "카카오모빌리티 대비 모의고사 10회", 140, ["dispatch-priority", "shortest-ways", "car-type-segments"])
write_set("mobility-11", "카카오모빌리티 대비 모의고사 11회", 140, ["fuel-receipts", "charge-route", "charge-order"])
print("sets written")
