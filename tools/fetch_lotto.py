#!/usr/bin/env python3
"""동행복권 회차별 당첨번호를 받아 lotto-data.json 으로 저장합니다.

사용법 (PC에서, 저장소 폴더 기준):
    python3 tools/fetch_lotto.py            # 이미 있는 파일에 새 회차만 추가
    python3 tools/fetch_lotto.py --from 1   # 1회부터 전부 다시 받기

lotto.html 과 같은 폴더에 lotto-data.json 이 있으면 페이지가 자동으로 읽습니다.
파이썬 기본 라이브러리만 사용합니다.
"""
import argparse
import json
import os
import sys
import time
import urllib.request

API = "https://www.dhlottery.co.kr/common.do?method=getLottoNumber&drwNo={}"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lotto-data.json")


def fetch(no):
    req = urllib.request.Request(API.format(no), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
    if data.get("returnValue") != "success":
        return None
    return {
        "d": data["drwNo"],
        "date": data["drwNoDate"],
        "n": sorted(data[f"drwtNo{i}"] for i in range(1, 7)),
        "b": data["bnusNo"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", type=int, help="이 회차부터 받기")
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    draws = {}
    if os.path.exists(args.out) and args.start is None:
        with open(args.out, encoding="utf-8") as f:
            draws = {x["d"]: x for x in json.load(f)}
    no = args.start or (max(draws) + 1 if draws else 1)

    added = 0
    while True:
        try:
            item = fetch(no)
        except Exception as e:  # 네트워크 오류, 사이트 형식 변경 등
            print(f"{no}회 요청 실패: {e}", file=sys.stderr)
            break
        if item is None:  # 아직 추첨 전인 회차
            break
        draws[item["d"]] = item
        added += 1
        if added % 50 == 0:
            print(f"{no}회까지 받음…")
        no += 1
        time.sleep(0.2)  # 서버에 부담 주지 않도록

    out = sorted(draws.values(), key=lambda x: -x["d"])
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    latest = out[0]["d"] if out else "-"
    print(f"새로 {added}개 추가, 총 {len(out)}개 회차 (최신 {latest}회) → {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()
