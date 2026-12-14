# 01 LISN M2.2a 시제품 발주 검토

> 이 문서의 견적과 측정 경로는 고정 감쇠망이 있는 M2.2a 기준이다. 감쇠망을 뺀 [M2.3 후보와 보호 위치 비교](M23/README.md)는 별도 검토 자료이며 기존 견적에 포함되지 않는다.

**가견적 요청용이다. 발주와 통전은 승인 전이다.** 초도 기판 주문 전에는 소켓 홀과 잭의 조립 치수를 확인하고, 위탁 실장 전에 부품 공급과 선별 방법을 확정한다. 60 V 운전과 실제 VNA 연결은 시제품 검증 후 따로 결정한다.

[회로도](LISN_M22a/lisn_main.kicad_sch) · [기판](LISN_M22a/lisn_main.kicad_pcb) · [118곳 조립 구분](LISN_M22a/assembly.csv) · [SMT 32품번 근거](smt_sources.csv) · [별도 조립품 수량](hand_parts.csv)

## 주문 전에 업체와 확인할 사항

| 확인 대상 | 제조·조립 조건 |
|---|---|
| JP1·JP2 | [H3185-05](https://www.harwin.com/products/H3185-05) 소켓 4개는 납땜식이다. [제조사 선택표](https://cdn.harwin.com/pdfs/Harwin_PC_PCB_Sockets.pdf)에 맞춰 **도금 후 내경 2.19~2.29 mm**의 가공·검사 가능 여부를 확인한다. Ø1.60 mm 비도금 보관 홀 4곳은 비워 둔다. |
| J1·J3와 J5 | 206 × 188 mm, 2층, 공칭 1.6 mm. [Pomona 1581](https://us.warwickts.com/_data/site/261/product/966/Pomona1581.pdf)의 패널 하한은 1.60 mm, [Cinch 도면](https://www.cinch.com/media/drawings/products/rf-microwave/connectors/dr-ccs-john-142-0701-851.pdf)의 접지 다리 간격은 1.727 ±0.076 mm다. 두께 편차가 양쪽에 영향을 준다. 완성 두께 범위와 바나나 잭용 내부 가공 4곳의 공차를 회신받는다. 양쪽이 평평한 구멍의 설계 폭은 8.89 mm, 원호 지름은 9.525 mm다. 적합 여부가 불분명하면 동일 공정 시편에 끼워 본다. |
| R2 | [Bourns CRM2512](https://www.bourns.com/data/global/pdfs/CRM.pdf) 계열의 2 kΩ, ±1%, 2 W 범위는 확인했다. **CRM2512-FX-2001ELF 단품 공급은 미확정**이다. 공급 불가 시 [Yageo AC2512FK-7W2KL](https://www.digikey.com/en/products/detail/yageo/AC2512FK-7W2KL/16991996)을 전압·펄스 정격과 패드 대조 후 검토한다. 이번 BOM에는 대체하지 않았다. |
| C10·C11 | 기본 견적은 100 nF C0G 개별 공차 ±5%다. CM·DM 진단용으로 두 값 차이가 평균의 1% 이내인 쌍과 R35·R37, R36·R38의 쌍별 선별 비용을 별도 요청한다. 두 자리 모두 위탁 실장 71곳에 포함했다. 선별이 불가능하면 실장 전 알려 달라고 요청한다. 후장착으로 바꿀 경우 해당 좌표와 페이스트를 함께 제외한다. |
| L1~L6, T1·T2 | [SER2918H-153KL](https://www.coilcraft.com/getmedia/a2805f49-c9b8-42c0-9939-b2d75eed7288/ser2900.pdf#page=2)은 높이 최대 17.78 mm인 트레이 부품이다. 픽업 위치와 장비 높이를 확인하고 기계 고정용 3번 패드를 납땜한다. [TT1-6-KK81+](https://www.minicircuits.com/pdfs/TT1-6-KK81.pdf)의 [KK81 외형 표식](https://www.minicircuits.com/WebStore/dashboardPdf?model=T4-1-KK81#page=4)은 **6번**이다. 기판 위에서 J5를 아래로 보면 두 부품 모두 왼쪽 아래다. |

홀 중심 좌표는 기판 왼쪽 위 기준, 오른쪽과 아래쪽이 양수다. 단위는 mm다.

| 소켓 | X 두 곳 | 도금 홀 Y | 보관 홀 Y |
|---|---|---:|---:|
| JP1 | 86.15, 91.23 | 39.00 | 46.62 |
| JP2 | 86.15, 91.23 | 93.00 | 100.62 |

## 누락하기 쉬운 부품

SMT 71곳, 별도 장착 25곳, 비워 둘 7곳, 기구·동박 15곳이다. [별도 조립품 표](hand_parts.csv)는 한 장 기준 총수량이다. 조립 구분표의 HAND와 중복 합산하지 않는다.

- **L7~L10은 완성 시 반드시 장착한다.** KiCad에서는 자동 실장 제외용으로 DNP 처리했다. 수제 공심 코일 4개의 2.5 µH ±10%와 첫 자기공진 120 MHz 이상을 개별 검증한다. 패드 간 변위는 26.65 × 18.70 mm, 홀은 Ø1.8 mm다. 고정과 리드 배치는 실물에서 확인한다.
- F1 퓨즈 1개 외에 [01110501Z 클립](https://www.littelfuse.com/assetdocs/littelfuse-fuse-clip-111-datasheet?assetguid=b1ca8750-5406-48d2-b921-b86728e90adf) 2개가 필요하다. J1·J3은 적·흑 2세트와 절연선 4가닥을 쓴다. 잭 뒷단과 중심에서 위쪽 9 mm에 있는 같은 극성 패드를 각각 연결한다.
- [D3086-98 링크](https://www.harwin.com/products/D3086-98) 2개, [회색](https://www.harwin.com/products/M7565-05)·[빨강](https://www.harwin.com/products/M7566-05) RF 점퍼 각 2개와 표시용 점퍼 4개를 별도 준비한다. JP4만 가운데 핀을 빼고 조립한다. [손잡이와 덮개 STEP 5종](Mechanical/)은 기구 검토용이다. 표시용 점퍼 색상은 예시다.
- 초도 공란은 C6·C12~C15·R39·R40이다. 납이나 0 Ω 저항으로 연결하면 해당 선이 접지에 연결된다. NT1은 기판 동박으로 구현했다.

## 시제품에서 검증할 사항

1. 전원과 표시 전원을 모두 분리하고 방전 상태에서 체결, 간섭, 접점 연동, 극성, 접지와 코일을 확인한다. 원본 M2와 비교해 손잡이·덮개 고정점은 같다. J1·J2만 왼쪽 5 mm 이동했다. L5 위 손잡이 여유, 출력물 뒤틀림과 보조 표시의 오동작 가능성은 남아 있다.
2. +·− 개별 선을 우선 확인한다. CM·DM은 [선별과 조정 검토](README.md) 순서대로 본다. 고정 5.6 pF를 모든 기판에 넣지 않는다.
3. 24 V 초도 검증에서 실제 부하 전류를 기록하고 DUT의 입력 용량·부하 변화와 허용 과도 전압을 확인한다. 0.32 A는 [계산 예시](README.md)의 시작 전류다. 독립 정격 50 Ω 부하에서 J5와 05A M4.1 출력의 정상 신호 및 피크를 각각 검증한다. 60 V·2.5 A는 별도 설계 목표다. 전원 제어기와 보호 부품의 정격, 발열, 급격한 부하 변화와 실제 계측기 허용치 확인 전에는 이 조건으로 확대하지 않는다.

## 도면 대조 결과

KiCad 10.0.8에서 ERC·DRC 오류, 미배선, 회로도 불일치 각각 0건이다. 기판·BOM 118곳과 위탁 실장 71곳, 앞면 페이스트 171개가 일치했다. 뒷면 페이스트는 없다. J5 접지 패드는 중심에서 좌우 3.43~4.81 mm, 기판 가장자리에서 0.25~4.71 mm다. 양면 실크를 합친 SVG에서 탭 아래 실크가 없고 가장 가까운 비아 동박은 가장자리에서 5.43 mm 떨어져 있다. 실크와 패드는 유지했다.

이 폴더에서 `python -B check_assembly.py`로 명세표와 기판을 대조한다. 실크까지 검사하려면 KiCad 10의 `kicad-cli pcb export svg --mode-single --exclude-drawing-sheet --page-size-mode 2 -l F.Silkscreen,B.Silkscreen -o silk.svg LISN_M22a/lisn_main.kicad_pcb` 실행 후 `python -B check_assembly.py --silk silk.svg`를 쓴다.
