# EMC 벤치

**2026-12-14 · v2.2 · 설계 검토 중**　제작·발주·통전 보류

전원선과 이더넷 케이블의 잡음을 재고, 프로브로 원인을 찾고, 콤 발생기와 코일 지그로 측정 경로를 확인하는 사내 사전시험 벤치다.

## 먼저 볼 두 문서

| 문서 | 확인할 내용 |
|---|---|
| [EMC_Spec.html](doc/EMC_Spec.html) · [GitHub에서 바로 읽기](spec/spec.md) | 사용자가 정한 요구사항, 잠정 목표, 검증 범위 |
| [EMC_Map.html](doc/EMC_Map.html) | 단자 위치, 이전·다음 단계, 수동 설정과 표시, 보호 경로, LISN 변경 위치와 ISN 비교 |

두 HTML을 같은 폴더에 내려받아 브라우저에서 연다. 인터넷 없이도 동작한다. 사용 절차에서 **목표와 계산값**을 누른다. LISN에서는 5·50 µH 계산과 바뀐 부품의 실제 위치를, ISN에서는 2쌍·4쌍과 초크 모델별 결과를 볼 수 있다.

## 01 LISN M2.2a 검토안

[초도 검토와 제작사 확인 치수](sim/lisn_m22/FINAL_REVIEW.md) · [조립 구분표](sim/lisn_m22/out/assembly_groups.csv) · 발주·제작·통전 보류

[회로도와 기판](hw/lisn/lisn_m22/) · [조정 위치와 VNA 파일 분석](doc/LISN_M22.html) · [수치와 한계](sim/lisn_m22/README.md)

실측 후 손으로 조정할 자리를 추가한 설계다. 전원 단자 위치는 M2.2a 그림을 기준으로 본다. 아래 사용자 명세와 EMC_Map은 M2.1 기준을 유지한다.

## 지금 검토하는 설계

| 항목 | 자료와 상태 |
|---|---|
| 01 LISN | [M2.1 회로와 기판](hw/lisn/lisn_m21/) · [수동 설정](spec/boards/01_LISN.md) · [상용기 비교](sim/lisn_m21/README.md) · 50 µH 위상 계산 개선, 실물 검증 전 |
| 02 ISN | [M9 회로와 기판](hw/isn/isn_t8_m9/) · [비교 기준](spec/boards/02_ISN.md) · 수동 선택, 비PoE, 상용기 잠정 목표 미달 |
| 비교 실험 | [M1·M9와 두 후보](sim/isn_80/README.md) · [주파수 응답](sim/isn_80/out/curves.csv) · [상대편 차단](sim/isn_80/out/isolation.csv) |
| 프로브와 16 프리앰프 | [USB-C 및 웹 설정](spec/boards/16_Preamp.md) · [기준 선로](spec/boards/17_ProbeCal.md) |
| 18 콤 발생기 | [기준 신호와 기동 조건](spec/boards/18_Comb.md) |
| 09 코일 검사 지그 | [인덕턴스와 첫 자기공진 확인](spec/boards/09_CoilJig.md) |

LISN M2.1은 50 µH의 최대 위상 오차가 기본 132조건에서 12.85°에서 9.78°로 줄었다. 5 µH의 고주파 차단, 전압을 걸었을 때의 필터 용량과 보호 경로를 거친 약한 신호의 측정 한계는 실물 확인이 필요하다.

4쌍 M9은 30 MHz 위상이 −12.45°로 들어오지만 상대편 잡음 차단량은 19.01 dB다. 잠정 목표는 55 dB 이상이다. 새 코어를 가정한 계산은 실물 검증 전이다. 측정 경로의 보정으로 실제 부하나 차단량은 바뀌지 않는다.

[보드별 문서](spec/boards/) · [설계와 검증](design/design.md) · [독립 검토 요청문](design/ISN_Handoff.md) · [LISN 목표](design/LISN_Target.json) · [ISN 목표](design/ISN_Target.json) · [문서 모음](doc/index.html)

## 기록과 작업 기준

- 사용자 요구사항은 화면용 명세 한 곳에서 관리한다. 사용자에게 알리고 합의한 사항만 변경한다. `spec/spec.md`는 같은 명세의 텍스트판이다. 잠정 조건의 상태를 유지한다.
- [현재 상태](ai/STATE.md)와 [작업 기준](ai/TASKS.md)을 확인한다. 제품 설계와 확인 방법은 `spec/boards/`에서 관리한다. 기존 파일의 의미를 바꿀 때는 관련 화면과 판정 방법을 함께 확인한다.
- `hw/manual_m1`부터 `hw/manual_m3`까지는 초기 수동화 자료다. 01 LISN은 M2.1에서 M2의 수동 선택 기구를 유지한다. M2의 02 손잡이와 덮개가 M9에 맞는지는 따로 확인해야 한다. `hw/isn/isn_t8_m4`~`isn_t8_m9`는 각 리비전 자료다.
- 공통 제어기, 16핀 제어 리본, 구형 판넬과 기존 발주 기록은 당시 설계에만 해당한다. 기존 회로, BOM과 도면은 이력 확인용으로 보존한다. 새 설계의 승인 근거로 사용하지 않는다.
- `temp/`는 임시 작업용이다. `ai/ref/`는 비공개 읽기 전용이며 Git에 올리지 않는다. 제조사 모델은 [안내](sim/isn_m9/README.md)에 따라 확보한다.

## 문서 확인

Python 3.10 이상과 `lxml`을 사용한다. 문서 확인은 계산표와 파일의 일관성을 검사한다. 회로 재계산 절차는 [LISN M2.1](sim/lisn_m21/README.md)과 [ISN 80 MHz 비교](sim/isn_80/README.md)에 있다.

```sh
python tools/sync_bench_docs.py --check
python tools/sync_bench_docs.py --zip temp/EMC_ISN_Handoff.zip
```

화면용 명세나 원본 계산표가 바뀌면 `python tools/sync_bench_docs.py`로 파생 문서를 갱신한다. 새 목표나 모델을 채택할 때는 검사 조건과 근거도 함께 검토한다.
